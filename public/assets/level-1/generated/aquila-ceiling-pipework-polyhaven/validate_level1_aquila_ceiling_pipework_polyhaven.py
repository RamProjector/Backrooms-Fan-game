#!/usr/bin/env python3
"""Validate the Poly Haven-derived Aquila pipework GLB and Rapier sidecar."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

GLB_MAGIC = b"glTF"
JSON_CHUNK = 0x4E4F534A


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20:
        raise ValueError("GLB is too short")
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != GLB_MAGIC or version != 2 or length != len(data):
        raise ValueError("invalid GLB header, version or declared length")
    json_length, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != JSON_CHUNK or json_length < 2 or 20 + json_length > len(data):
        raise ValueError("invalid GLB JSON chunk")
    raw = data[20:20 + json_length].rstrip(b" \t\r\n\0")
    return json.loads(raw.decode("utf-8"))


def validate(glb_path: Path, collider_path: Path) -> dict:
    document = read_glb(glb_path)
    sidecar = json.loads(collider_path.read_text(encoding="utf-8"))
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    images = document.get("images", [])
    textures = document.get("textures", [])
    node_names = {node.get("name") for node in nodes}

    required_nodes = {
        "AquilaV2_MainRun_200cm",
        "AquilaV2_MainRun_Tee",
        "AquilaV2_TeeBranch_010cm",
        "AquilaV2_SecondaryRun_200cm",
        "LeakAnchor_Aquila_01",
    }
    missing = sorted(required_nodes - node_names)
    if missing:
        raise ValueError("missing required sourced assembly nodes: " + ", ".join(missing))

    node_by_name = {node.get("name"): node for node in nodes}
    main_node = node_by_name.get("AquilaV2_MainRun_200cm", {})
    tee_node = node_by_name.get("AquilaV2_MainRun_Tee", {})
    branch_node = node_by_name.get("AquilaV2_TeeBranch_010cm", {})
    main_translation = main_node.get("translation", [])
    tee_translation = tee_node.get("translation", [])
    branch_translation = branch_node.get("translation", [])
    if not all(len(value) == 3 for value in (main_translation, tee_translation, branch_translation)):
        raise ValueError("main pipe, T fitting and riser must expose glTF XYZ translations")
    if (
        abs(float(tee_translation[0]) - 0.4) > 1e-4
        or abs(float(tee_translation[2]) - float(main_translation[2])) > 1e-4
        or abs(float(tee_translation[1]) - (float(main_translation[1]) + 0.10)) > 1e-4
    ):
        raise ValueError("T fitting barrel must align with the main run using its measured +10 cm source offset")
    if any(abs(float(branch_translation[i]) - float(tee_translation[i])) > 1e-4 for i in range(3)):
        raise ValueError("vertical riser must start at the raised T-stem endpoint")
    tee_rotation = tee_node.get("rotation", [])
    if (
        len(tee_rotation) != 4
        or abs(abs(float(tee_rotation[0])) - 1.0) > 1e-3
        or abs(float(tee_rotation[1])) > 1e-3
        or abs(float(tee_rotation[2])) > 1e-3
        or abs(float(tee_rotation[3])) > 1e-3
    ):
        raise ValueError("T fitting must be flipped 180 degrees around its crossbar axis")
    branch_rotation = branch_node.get("rotation", [])
    if (
        len(branch_rotation) != 4
        or abs(float(branch_rotation[0])) > 1e-3
        or abs(float(branch_rotation[1])) > 1e-3
        or abs(abs(float(branch_rotation[2])) - 0.70710678) > 1e-3
        or abs(abs(float(branch_rotation[3])) - 0.70710678) > 1e-3
    ):
        raise ValueError("Tee riser must orient the sourced straight pipe vertically along glTF Y")
    assembly_nodes = sorted(
        name for name in node_names
        if isinstance(name, str) and name.startswith("AquilaV2_")
    )
    if any(isinstance(name, str) and name.startswith("PreviewOnly_") for name in node_names):
        raise ValueError("preview-only geometry must not be present in the runtime GLB")
    for node in nodes:
        mesh_index = node.get("mesh")
        if mesh_index is not None and (
            not isinstance(mesh_index, int) or mesh_index < 0 or mesh_index >= len(meshes)
        ):
            raise ValueError(f"node references an invalid mesh: {node.get('name')}")
    if len(assembly_nodes) < 10:
        raise ValueError(f"expected at least 10 AquilaV2 assembly nodes, found {len(assembly_nodes)}")
    if len(meshes) < 6:
        raise ValueError(f"expected at least 6 sourced/authoring meshes, found {len(meshes)}")
    if not materials:
        raise ValueError("GLB has no PBR materials")
    if len(images) < 3 or len(textures) < 3:
        raise ValueError(
            f"source PBR textures were not preserved: {len(images)} images, {len(textures)} textures"
        )

    accessors = document.get("accessors", [])
    triangles = 0
    for mesh in meshes:
        for primitive in mesh.get("primitives", []):
            if primitive.get("mode", 4) != 4:
                raise ValueError(f"non-triangle primitive in mesh {mesh.get('name')}")
            index = primitive.get("indices")
            position = primitive.get("attributes", {}).get("POSITION")
            accessor_index = index if index is not None else position
            if not isinstance(accessor_index, int) or accessor_index >= len(accessors):
                raise ValueError(f"missing or invalid triangle accessor in {mesh.get('name')}")
            count = accessors[accessor_index].get("count", 0)
            if count <= 0 or count % 3:
                raise ValueError(f"invalid triangle count in {mesh.get('name')}")
            triangles += count // 3
    if triangles < 1000:
        raise ValueError(f"unexpectedly low model detail: {triangles} triangles")

    ao_texture_count = 0
    for material in materials:
        pbr = material.get("pbrMetallicRoughness")
        if not isinstance(pbr, dict):
            raise ValueError(f"material lacks glTF PBR: {material.get('name')}")
        roughness = pbr.get("roughnessFactor", 1.0)
        metallic = pbr.get("metallicFactor", 1.0)
        if not (0 <= roughness <= 1 and 0 <= metallic <= 1):
            raise ValueError(f"invalid PBR factors: {material.get('name')}")

        # Poly Haven packs AO (R), roughness (G), and metallic (B) in one ARM
        # map. Require glTF to reference that exact texture for AO and MR;
        # otherwise the AO channel is silently lost in the runtime asset.
        ao = material.get("occlusionTexture")
        metallic_roughness = pbr.get("metallicRoughnessTexture")
        if not isinstance(ao, dict) or not isinstance(metallic_roughness, dict):
            raise ValueError(f"material is missing packed ARM AO or metallic-roughness texture: {material.get('name')}")
        ao_index = ao.get("index")
        mr_index = metallic_roughness.get("index")
        if (
            not isinstance(ao_index, int) or ao_index < 0 or ao_index >= len(textures)
            or not isinstance(mr_index, int) or mr_index < 0 or mr_index >= len(textures)
        ):
            raise ValueError(f"material references an invalid AO/MR texture: {material.get('name')}")
        if ao_index != mr_index:
            raise ValueError(f"AO must reuse the same packed ARM texture as roughness/metallic: {material.get('name')}")
        ao_strength = ao.get("strength", 1.0)
        if not isinstance(ao_strength, (int, float)) or not (0.0 <= ao_strength <= 1.0):
            raise ValueError(f"invalid AO strength: {material.get('name')}")
        ao_texture_count += 1

    if (
        sidecar.get("schemaVersion") != 1
        or sidecar.get("coordinateSystem") != "glTF Y-up"
        or sidecar.get("units") != "meters"
        or sidecar.get("bodyType") != "fixed"
    ):
        raise ValueError("sidecar must use schema 1, fixed body, glTF Y-up and meters")
    colliders = sidecar.get("colliders")
    if not isinstance(colliders, list) or len(colliders) != 8:
        raise ValueError("sidecar must contain exactly eight proxies: two pipe runs, the T riser and five support stations")
    collider_by_name = {collider.get("name"): collider for collider in colliders}
    secondary_run = collider_by_name.get("SecondaryRun", {})
    if (
        len(secondary_run.get("center", [])) != 3
        or len(secondary_run.get("halfExtents", [])) != 3
        or any(
            abs(float(actual) - expected) > 1e-4
            for actual, expected in zip(secondary_run["center"], (0.0, -0.105, -0.17))
        )
        or any(
            abs(float(actual) - expected) > 1e-4
            for actual, expected in zip(secondary_run["halfExtents"], (1.62, 0.032, 0.032))
        )
    ):
        raise ValueError("secondary run collider must span the complete 3.2 m lower pipe under every support station")
    for collider in colliders:
        center, extents = collider.get("center"), collider.get("halfExtents")
        if collider.get("shape") != "cuboid":
            raise ValueError(f"unsupported collider shape: {collider.get('name')}")
        if not isinstance(center, list) or len(center) != 3:
            raise ValueError(f"invalid collider center: {collider.get('name')}")
        if not isinstance(extents, list) or len(extents) != 3:
            raise ValueError(f"invalid collider extents: {collider.get('name')}")
        if any(not isinstance(v, (int, float)) for v in center):
            raise ValueError(f"non-numeric collider center: {collider.get('name')}")
        if any(not isinstance(v, (int, float)) or v <= 0 for v in extents):
            raise ValueError(f"non-positive collider half-extents: {collider.get('name')}")
        collider_name = str(collider.get("name", ""))
        if collider_name == "TeeBranch":
            expected = (0.03, 0.05, 0.03)
            if any(abs(float(actual) - target) > 1e-5 for actual, target in zip(extents, expected)):
                raise ValueError("tee branch collider extents must map the vertical riser into glTF Y-up axes")
        if collider_name.startswith("SupportStation_"):
            expected = (0.035, 0.13, 0.25)
            if any(abs(float(actual) - target) > 1e-5 for actual, target in zip(extents, expected)):
                raise ValueError(
                    f"support collider extents must be mapped into glTF X/Y/Z axes: {collider_name}"
                )
    if not any(collider.get("name") == "TeeBranch" for collider in colliders):
        raise ValueError("sidecar is missing the vertical T-branch collider")
    support_colliders = [
        collider for collider in colliders
        if str(collider.get("name", "")).startswith("SupportStation_")
    ]
    if len(support_colliders) != 5:
        raise ValueError(f"expected exactly five suspended support stations, found {len(support_colliders)}")
    tee_x = 0.4
    for collider in support_colliders:
        center_x = float(collider["center"][0])
        if abs(center_x - tee_x) < 0.12:
            raise ValueError(f"support station crowds the vertical T riser: {collider.get('name')}")

    anchors = sidecar.get("anchors", [])
    if not any(
        anchor.get("node") == "LeakAnchor_Aquila_01"
        and anchor.get("enabledByDefault") is False
        for anchor in anchors
    ):
        raise ValueError("sidecar must contain a disabled-by-default LeakAnchor_Aquila_01")

    return {
        "glbBytes": glb_path.stat().st_size,
        "nodes": len(nodes),
        "assemblyNodes": assembly_nodes,
        "meshes": len(meshes),
        "materials": len(materials),
        "images": len(images),
        "textures": len(textures),
        "occlusionTextures": ao_texture_count,
        "triangles": triangles,
        "colliders": len(colliders),
        "leakAnchors": len(anchors),
        "validation": "passed",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--colliders", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    report = validate(args.input, args.colliders)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
