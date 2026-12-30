"""Validate the scratch-authored Level 1 electrical-panel GLB and collider sidecar."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_glb(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    require(len(data) >= 20, "GLB is too short")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    require(magic == b"glTF", "Invalid GLB magic")
    require(version == 2, f"Expected glTF binary version 2, got {version}")
    require(declared_length == len(data), "GLB declared length does not match file size")

    offset = 12
    json_chunk = None
    binary_chunk = None
    while offset < len(data):
        require(offset + 8 <= len(data), "Truncated GLB chunk header")
        chunk_length, chunk_type = struct.unpack_from("<I4s", data, offset)
        offset += 8
        end = offset + chunk_length
        require(end <= len(data), "GLB chunk extends beyond file")
        chunk = data[offset:end]
        if chunk_type == b"JSON":
            require(json_chunk is None, "GLB contains duplicate JSON chunks")
            json_chunk = chunk
        elif chunk_type == b"BIN\\x00":
            require(binary_chunk is None, "GLB contains duplicate binary chunks")
            binary_chunk = chunk
        offset = end

    require(json_chunk is not None, "GLB has no JSON chunk")
    require(binary_chunk is not None, "GLB has no embedded binary chunk")
    document = json.loads(json_chunk.decode("utf-8").rstrip(" \\t\\r\\n\\x00"))
    require(document.get("asset", {}).get("version") == "2.0", "glTF asset version is not 2.0")
    buffers = document.get("buffers", [])
    require(len(buffers) == 1 and buffers[0].get("uri") is None,
            "Expected one embedded GLB buffer with no external URI")
    require(0 < buffers[0].get("byteLength", 0) <= len(binary_chunk),
            "GLB embedded buffer byteLength is invalid")
    return document


def validate_collider_vector(values, label, positive=False):
    require(isinstance(values, list) and len(values) == 3, f"{label} must be a 3-vector")
    parsed = [float(value) for value in values]
    require(all(math.isfinite(value) for value in parsed), f"{label} contains non-finite values")
    if positive:
        require(all(value > 0 for value in parsed), f"{label} must contain positive half-extents")
    return parsed


def validate_sidecar(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data.get("schema_version") == 1, "Unsupported electrical-panel collider schema")
    require(data.get("asset") == "level1_electrical_panel", "Collider sidecar has wrong asset ID")
    require(data.get("coordinate_system") == "glTF Y-up", "Collider sidecar must use glTF Y-up")
    require(data.get("units") == "meters", "Collider sidecar must use meters")
    require("ColliderDesc.cuboid(hx, hy, hz)" in data.get("rapier_dimensions", ""),
            "Collider sidecar must define Rapier cuboid half-extents")

    cabinet = data.get("cabinet", {})
    require(cabinet.get("node") == "Level1_Electrical_Panel_Cabinet",
            "Cabinet collider node name does not match")
    require(cabinet.get("origin") == "bottom_center_back",
            "Cabinet collider origin is not bottom_center_back")
    cabinet_colliders = cabinet.get("colliders", [])
    require(len(cabinet_colliders) == 1, "Expected one conservative cabinet collider")
    require(cabinet_colliders[0].get("shape") == "cuboid", "Cabinet collider must be a cuboid")
    cabinet_center = validate_collider_vector(cabinet_colliders[0].get("center_m"), "Cabinet center")
    cabinet_half = validate_collider_vector(
        cabinet_colliders[0].get("half_extents_m"), "Cabinet half-extents", positive=True
    )

    door = data.get("door", {})
    require(door.get("node") == "Level1_Electrical_Panel_Door",
            "Door collider node name does not match")
    require(door.get("origin") == "left_hinge_axis", "Door collider origin is not the hinge axis")
    door_colliders = door.get("colliders", [])
    require(len(door_colliders) == 1, "Expected one independently moving door collider")
    require(door_colliders[0].get("shape") == "cuboid", "Door collider must be a cuboid")
    door_center = validate_collider_vector(door_colliders[0].get("center_m"), "Door center")
    door_half = validate_collider_vector(
        door_colliders[0].get("half_extents_m"), "Door half-extents", positive=True
    )
    require(door_center[0] > 0, "Door collider center must be offset from its left hinge pivot")

    return {
        "sidecar_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "cabinet_collider_count": len(cabinet_colliders),
        "door_collider_count": len(door_colliders),
        "cabinet_center_m": cabinet_center,
        "cabinet_half_extents_m": cabinet_half,
        "door_center_local_m": door_center,
        "door_half_extents_m": door_half,
    }


def validate_glb(path: Path, sidecar_path: Path) -> dict[str, Any]:
    document = read_glb(path)
    meshes = document.get("meshes", [])
    nodes = document.get("nodes", [])
    expected_meshes = {"Electrical_Panel_Cabinet_Mesh", "Electrical_Panel_Door_Mesh"}
    expected_nodes = {"Level1_Electrical_Panel_Cabinet", "Level1_Electrical_Panel_Door"}
    require({mesh.get("name") for mesh in meshes} == expected_meshes,
            f"Unexpected electrical-panel meshes: {[m.get('name') for m in meshes]}")
    require({node.get("name") for node in nodes} == expected_nodes,
            f"Unexpected electrical-panel nodes: {[n.get('name') for n in nodes]}")
    require(len(meshes) == 2 and len(nodes) == 2, "Expected exactly two game meshes and nodes")
    require(not document.get("cameras"), "Studio camera leaked into the exported GLB")
    require(not document.get("animations"), "Unexpected baked animation in static panel GLB")

    node_map = {node["name"]: node for node in nodes}
    require(node_map["Level1_Electrical_Panel_Cabinet"].get("mesh") is not None,
            "Cabinet node does not reference a mesh")
    require(node_map["Level1_Electrical_Panel_Door"].get("mesh") is not None,
            "Door node does not reference a mesh")

    accessors = document.get("accessors", [])
    triangles = 0
    vertices = 0
    primitives = 0
    for mesh in meshes:
        mesh_primitives = mesh.get("primitives", [])
        require(len(mesh_primitives) >= 1, f"{mesh['name']} has no primitives")
        for primitive in mesh_primitives:
            primitives += 1
            require(primitive.get("mode", 4) == 4, "Panel primitive is not triangle-list geometry")
            attributes = primitive.get("attributes", {})
            for attribute in ("POSITION", "NORMAL", "TEXCOORD_0"):
                require(attribute in attributes, f"{mesh['name']} primitive lacks {attribute}")
            position = accessors[attributes["POSITION"]]
            normal = accessors[attributes["NORMAL"]]
            uv = accessors[attributes["TEXCOORD_0"]]
            require(position.get("type") == "VEC3" and normal.get("type") == "VEC3" and uv.get("type") == "VEC2",
                    f"{mesh['name']} has invalid vertex attribute types")
            require(position.get("count", 0) > 0 and position["count"] == normal.get("count") == uv.get("count"),
                    f"{mesh['name']} vertex attribute counts do not agree")
            vertices += int(position["count"])
            index_accessor = accessors[primitive.get("indices")]
            index_count = int(index_accessor.get("count", 0))
            require(index_count > 0 and index_count % 3 == 0,
                    f"{mesh['name']} has invalid triangle index count")
            triangles += index_count // 3
            material_index = primitive.get("material")
            require(material_index is not None and
                    0 <= material_index < len(document.get("materials", [])),
                    f"{mesh['name']} primitive has no valid PBR material")

    materials = document.get("materials", [])
    require(len(materials) >= 5, f"Expected multiple distinct industrial materials, got {len(materials)}")
    for material in materials:
        require(material.get("pbrMetallicRoughness") is not None,
                f"Material {material.get('name')} has no metallic-roughness PBR block")

    collider_report = validate_sidecar(sidecar_path)
    return {
        "asset": "Level 1 scratch-authored electrical-panel landmark",
        "mesh_count": len(meshes),
        "node_count": len(nodes),
        "primitive_count": primitives,
        "vertex_count": vertices,
        "triangle_count": triangles,
        "material_count": len(materials),
        "glb_bytes": path.stat().st_size,
        "glb_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "colliders": collider_report,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--colliders", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    report = validate_glb(args.input, args.colliders)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
