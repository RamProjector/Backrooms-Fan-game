#!/usr/bin/env python3
"""Validate the exported Aquila ceiling-pipework GLB and sidecar without Blender."""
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
        raise ValueError("GLB is too short to contain a header and JSON chunk")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    if magic != GLB_MAGIC or version != 2 or declared_length != len(data):
        raise ValueError("invalid GLB magic, version, or declared file length")
    json_length, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != JSON_CHUNK or json_length < 2 or 20 + json_length > len(data):
        raise ValueError("GLB does not begin with a valid JSON chunk")
    raw = data[20 : 20 + json_length].rstrip(b" \t\r\n\0")
    return json.loads(raw.decode("utf-8"))


def validate(glb_path: Path, collider_path: Path) -> dict:
    document = read_glb(glb_path)
    sidecar = json.loads(collider_path.read_text(encoding="utf-8"))
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    node_names = {node.get("name") for node in nodes}

    if "LeakAnchor_Aquila_01" not in node_names:
        raise ValueError("GLB is missing the named LeakAnchor_Aquila_01 node")
    # Blender's glTF exporter uses the underlying Mesh datablock name for
    # meshes[] and the Object name for nodes[]. The semantic Pipework_ prefix
    # therefore belongs to the node, not necessarily the mesh datablock.
    pipework_nodes = sorted(name for name in node_names if isinstance(name, str) and name.startswith("Pipework_"))
    if not pipework_nodes:
        raise ValueError("GLB is missing material-merged Pipework_ object nodes")
    if len(meshes) < 3:
        raise ValueError(f"expected at least 3 material-merged meshes, found {len(meshes)}")
    if len(materials) < 4:
        raise ValueError(f"expected at least 4 distinct PBR materials, found {len(materials)}")

    accessors = document.get("accessors", [])
    total_triangles = 0
    for mesh in meshes:
        for primitive in mesh.get("primitives", []):
            mode = primitive.get("mode", 4)
            if mode != 4:
                raise ValueError(f"non-triangle primitive found in {mesh.get('name')}")
            accessor_index = primitive.get("indices")
            if accessor_index is not None:
                count = accessors[accessor_index].get("count", 0)
            else:
                position_index = primitive.get("attributes", {}).get("POSITION")
                count = accessors[position_index].get("count", 0) if position_index is not None else 0
            if count % 3:
                raise ValueError(f"triangle index/vertex count is not divisible by 3 in {mesh.get('name')}")
            total_triangles += count // 3

    if total_triangles < 1200:
        raise ValueError(f"mesh detail is unexpectedly low: {total_triangles} triangles")

    for material in materials:
        pbr = material.get("pbrMetallicRoughness")
        if not isinstance(pbr, dict):
            raise ValueError(f"material lacks glTF metallic/roughness PBR: {material.get('name')}")
        roughness = pbr.get("roughnessFactor", 1.0)
        metallic = pbr.get("metallicFactor", 1.0)
        if not (0.0 <= roughness <= 1.0 and 0.0 <= metallic <= 1.0):
            raise ValueError(f"invalid PBR factors in {material.get('name')}")

    if sidecar.get("schemaVersion") != 1 or sidecar.get("coordinateSystem") != "glTF Y-up" or sidecar.get("units") != "meters":
        raise ValueError("collider sidecar must use schema 1, glTF Y-up and meters")
    colliders = sidecar.get("colliders")
    if not isinstance(colliders, list) or len(colliders) < 5:
        raise ValueError("collider sidecar must contain at least five static collider proxies")
    for collider in colliders:
        center = collider.get("center")
        extents = collider.get("halfExtents")
        if collider.get("shape") != "cuboid" or not isinstance(center, list) or len(center) != 3:
            raise ValueError(f"invalid collider center or shape: {collider.get('name')}")
        if not isinstance(extents, list) or len(extents) != 3 or any(not isinstance(x, (int, float)) or x <= 0 for x in extents):
            raise ValueError(f"invalid positive half-extents: {collider.get('name')}")
        if any(not isinstance(x, (int, float)) for x in center):
            raise ValueError(f"non-numeric collider center: {collider.get('name')}")

    anchors = sidecar.get("anchors", [])
    if not any(anchor.get("node") == "LeakAnchor_Aquila_01" and anchor.get("enabledByDefault") is False for anchor in anchors):
        raise ValueError("sidecar must include an inactive LeakAnchor_Aquila_01 entry")

    return {
        "glbBytes": glb_path.stat().st_size,
        "nodes": len(nodes),
        "meshes": len(meshes),
        "pipeworkNodes": pipework_nodes,
        "materials": len(materials),
        "triangles": total_triangles,
        "colliders": len(colliders),
        "leakAnchors": len(anchors),
        "pbrMaterials": [material.get("name", "unnamed") for material in materials],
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
