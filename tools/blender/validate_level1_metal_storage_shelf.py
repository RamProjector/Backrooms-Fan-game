"""Validate a Blender-authored Level 1 retail-backroom shelving rack GLB.

Uses only Python's standard library. It verifies GLB structure, mesh/material
counts, dimensions, sidecar collider layout, pairwise collider separation and
collider coverage of the exported geometry.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Any


EXPECTED_UPRIGHTS = {
    "upright_front_left",
    "upright_front_right",
    "upright_rear_left",
    "upright_rear_right",
}
EXPECTED_DECKS = {
    "shelf_deck_1",
    "shelf_deck_2",
    "shelf_deck_3",
    "shelf_deck_4",
}
EXPECTED_LEVELS = (0.12, 0.64, 1.16, 1.68)
POST = 0.040
RACK_WIDTH = 1.40
RACK_DEPTH = 0.60
RACK_HEIGHT = 2.10
SHELF_THICKNESS = 0.012
INSIDE_WIDTH = RACK_WIDTH - 2 * POST - 0.004
INSIDE_DEPTH = RACK_DEPTH - 2 * POST - 0.004
EPSILON = 1e-5


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_glb(path: Path) -> tuple[dict[str, Any], bytes]:
    data = path.read_bytes()
    require(len(data) >= 20, "GLB is shorter than its header and JSON chunk header")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    require(magic == b"glTF", "Invalid GLB magic")
    require(version == 2, f"Expected GLB version 2, got {version}")
    require(declared_length == len(data), "GLB declared length does not match file size")

    offset = 12
    json_chunk = None
    binary_chunk = None
    while offset < len(data):
        require(offset + 8 <= len(data), "Truncated GLB chunk header")
        chunk_length, chunk_type = struct.unpack_from("<I4s", data, offset)
        offset += 8
        end = offset + chunk_length
        require(end <= len(data), "GLB chunk extends beyond file length")
        payload = data[offset:end]
        if chunk_type == b"JSON":
            require(json_chunk is None, "GLB contains multiple JSON chunks")
            json_chunk = payload
        elif chunk_type == b"BIN\x00":
            require(binary_chunk is None, "GLB contains multiple BIN chunks")
            binary_chunk = payload
        offset = end

    require(json_chunk is not None, "GLB has no JSON chunk")
    require(binary_chunk is not None, "GLB has no embedded BIN chunk")
    document = json.loads(json_chunk.decode("utf-8").rstrip(" \t\r\n\x00"))
    require(document.get("asset", {}).get("version") == "2.0", "glTF asset version is not 2.0")
    require(document.get("buffers"), "GLB has no buffer declaration")
    require(document["buffers"][0].get("uri") is None, "GLB buffer is not embedded")
    return document, binary_chunk


def vector3(value, label):
    require(isinstance(value, list) and len(value) == 3, f"{label} must contain three numbers")
    result = [float(item) for item in value]
    require(all(math.isfinite(item) for item in result), f"{label} contains non-finite values")
    return result


def mesh_bounds(document: dict[str, Any]):
    minimum = [float("inf")] * 3
    maximum = [float("-inf")] * 3
    vertex_count = 0
    triangle_count = 0
    primitive_count = 0

    accessors = document.get("accessors", [])
    for mesh_index, mesh in enumerate(document.get("meshes", [])):
        for primitive_index, primitive in enumerate(mesh.get("primitives", [])):
            primitive_count += 1
            require(primitive.get("mode", 4) == 4, "Shelf mesh contains non-triangle primitives")
            attributes = primitive.get("attributes", {})
            require("POSITION" in attributes, "Shelf primitive has no POSITION attribute")
            position_index = attributes["POSITION"]
            require(0 <= position_index < len(accessors), "Invalid POSITION accessor index")
            position = accessors[position_index]
            require(position.get("type") == "VEC3", "POSITION accessor is not VEC3")
            require(position.get("count", 0) > 0, "POSITION accessor is empty")
            vertex_count += int(position["count"])
            pos_min = vector3(position.get("min"), "POSITION minimum")
            pos_max = vector3(position.get("max"), "POSITION maximum")
            for axis in range(3):
                minimum[axis] = min(minimum[axis], pos_min[axis])
                maximum[axis] = max(maximum[axis], pos_max[axis])

            if "indices" in primitive:
                index = primitive["indices"]
                require(0 <= index < len(accessors), "Invalid index accessor")
                count = int(accessors[index].get("count", 0))
                require(count % 3 == 0, "Triangle index count is not divisible by three")
                triangle_count += count // 3
            else:
                require(position["count"] % 3 == 0, "Non-indexed vertex count is not divisible by three")
                triangle_count += int(position["count"]) // 3

    require(primitive_count >= 3, "Expected multiple material primitives for frame, pans and hardware")
    require(vertex_count >= 1000, "Shelf has unexpectedly little geometry")
    require(triangle_count >= 1000, "Shelf has unexpectedly little triangle detail")
    require(all(math.isfinite(item) for item in minimum + maximum), "No usable POSITION bounds were found")

    dimensions = [maximum[i] - minimum[i] for i in range(3)]
    expected = [RACK_WIDTH, RACK_HEIGHT, RACK_DEPTH]
    for axis, name in enumerate(("width", "height", "depth")):
        require(abs(dimensions[axis] - expected[axis]) <= 0.012,
                f"Shelf {name} dimension {dimensions[axis]:.5f} m differs from expected {expected[axis]:.3f} m")
    require(abs(minimum[0] + RACK_WIDTH / 2) <= 0.012 and abs(maximum[0] - RACK_WIDTH / 2) <= 0.012,
            "Shelf width is not centered on its bottom-center origin")
    require(abs(minimum[1]) <= 0.012 and abs(maximum[1] - RACK_HEIGHT) <= 0.012,
            "Shelf height does not start at the floor and end at the top")
    require(abs(minimum[2] + RACK_DEPTH / 2) <= 0.012 and abs(maximum[2] - RACK_DEPTH / 2) <= 0.012,
            "Shelf depth is not centered on its origin")

    return {
        "bounds_min": minimum,
        "bounds_max": maximum,
        "dimensions_m": dimensions,
        "vertex_count": vertex_count,
        "triangle_count": triangle_count,
        "primitive_count": primitive_count,
    }


def collider_bounds(collider):
    center = vector3(collider.get("center_m"), "Collider center")
    half = vector3(collider.get("half_extents_m"), "Collider half-extents")
    require(all(value > 0 for value in half), "Collider half-extents must be positive")
    return (
        [center[i] - half[i] for i in range(3)],
        [center[i] + half[i] for i in range(3)],
    )


def validate_sidecar(path: Path, glb_bounds):
    data = json.loads(path.read_text(encoding="utf-8"))
    require(data.get("schema_version") == 1, "Unsupported collider sidecar schema")
    require(data.get("asset") == "level1_metal_backroom_shelf", "Collider sidecar asset ID is invalid")
    require(data.get("coordinate_system") == "glTF Y-up", "Collider sidecar must use glTF Y-up")
    require(data.get("units") == "meters", "Collider sidecar units must be meters")
    require(data.get("body_type") == "static", "Shelf colliders must be static")
    require("ColliderDesc.cuboid(hx, hy, hz)" in data.get("rapier_dimensions", ""),
            "Rapier half-extents convention is not documented")

    colliders = data.get("colliders", [])
    names = {item.get("name") for item in colliders}
    require(names == EXPECTED_UPRIGHTS | EXPECTED_DECKS, "Shelf sidecar must contain four uprights and four decks")
    require(len(colliders) == 8, "Shelf sidecar must contain exactly eight cuboids")

    boxes = {}
    union_min = [float("inf")] * 3
    union_max = [float("-inf")] * 3
    for collider in colliders:
        require(collider.get("shape") == "cuboid", f"{collider.get('name')} is not a cuboid")
        low, high = collider_bounds(collider)
        boxes[collider["name"]] = (low, high)
        for axis in range(3):
            union_min[axis] = min(union_min[axis], low[axis])
            union_max[axis] = max(union_max[axis], high[axis])

    # Four independent upright envelopes.
    x_offset = RACK_WIDTH / 2 - POST / 2
    y_offset = RACK_DEPTH / 2 - POST / 2
    for name, x, z in (
        ("upright_front_left", -x_offset, y_offset),
        ("upright_front_right", x_offset, y_offset),
        ("upright_rear_left", -x_offset, -y_offset),
        ("upright_rear_right", x_offset, -y_offset),
    ):
        collider = next(item for item in colliders if item["name"] == name)
        center = vector3(collider["center_m"], f"{name} center")
        half = vector3(collider["half_extents_m"], f"{name} half-extents")
        require(all(abs(a - b) < EPSILON for a, b in zip(center, [x, RACK_HEIGHT / 2, z])),
                f"{name} center differs from the intended upright position")
        require(all(abs(a - b) < EPSILON for a, b in zip(half, [POST / 2, RACK_HEIGHT / 2, POST / 2])),
                f"{name} dimensions differ from the steel upright envelope")

    # Four thin decks fit between the posts, leaving a 2 mm collision clearance.
    expected_half = [INSIDE_WIDTH / 2, SHELF_THICKNESS / 2, INSIDE_DEPTH / 2]
    for tier, level in enumerate(EXPECTED_LEVELS, start=1):
        name = f"shelf_deck_{tier}"
        collider = next(item for item in colliders if item["name"] == name)
        center = vector3(collider["center_m"], f"{name} center")
        half = vector3(collider["half_extents_m"], f"{name} half-extents")
        require(all(abs(a - b) < EPSILON for a, b in zip(center, [0.0, level - SHELF_THICKNESS / 2, 0.0])),
                f"{name} center differs from the intended shelf tier")
        require(all(abs(a - b) < EPSILON for a, b in zip(half, expected_half)),
                f"{name} dimensions do not fit between the uprights")

    # Colliders may touch at boundaries but must not have positive-volume overlap.
    overlap_pairs = []
    for i, left in enumerate(colliders):
        low_a, high_a = boxes[left["name"]]
        for right in colliders[i + 1:]:
            low_b, high_b = boxes[right["name"]]
            overlap = [
                min(high_a[axis], high_b[axis]) - max(low_a[axis], low_b[axis])
                for axis in range(3)
            ]
            if all(value > EPSILON for value in overlap):
                overlap_pairs.append((left["name"], right["name"]))
    require(not overlap_pairs, f"Shelf compound colliders overlap: {overlap_pairs}")

    # Collider union must cover the GLB's complete physical envelope.
    mesh_min = glb_bounds["bounds_min"]
    mesh_max = glb_bounds["bounds_max"]
    for axis in range(3):
        require(abs(union_min[axis] - mesh_min[axis]) <= 0.012,
                f"Collider union minimum does not cover GLB axis {axis}")
        require(abs(union_max[axis] - mesh_max[axis]) <= 0.012,
                f"Collider union maximum does not cover GLB axis {axis}")

    return {
        "collider_count": len(colliders),
        "upright_collider_count": len(EXPECTED_UPRIGHTS),
        "deck_collider_count": len(EXPECTED_DECKS),
        "union_min_m": union_min,
        "union_max_m": union_max,
        "overlap_pair_count": len(overlap_pairs),
        "sidecar_sha256": sha256(path),
    }


def validate(input_path: Path, collider_path: Path, report_path: Path):
    document, binary = read_glb(input_path)
    require(len(document.get("meshes", [])) >= 1, "GLB contains no mesh")
    require(len(document.get("nodes", [])) >= 1, "GLB contains no node")
    require(len(document.get("materials", [])) >= 3, "Expected multiple authored steel PBR materials")

    # The generator resets all exported material-group origins to world zero.
    # Reject unexpected node transforms that would invalidate the sidecar.
    mesh_nodes = [node for node in document.get("nodes", []) if "mesh" in node]
    require(mesh_nodes, "GLB scene has no mesh nodes")
    for node in mesh_nodes:
        translation = node.get("translation", [0.0, 0.0, 0.0])
        rotation = node.get("rotation", [0.0, 0.0, 0.0, 1.0])
        scale = node.get("scale", [1.0, 1.0, 1.0])
        require(all(abs(float(a) - float(b)) <= EPSILON
                    for a, b in zip(translation, [0.0, 0.0, 0.0])),
                "Shelf mesh node translation is not at the sidecar origin")
        require(all(abs(float(a) - float(b)) <= EPSILON
                    for a, b in zip(rotation, [0.0, 0.0, 0.0, 1.0])),
                "Shelf mesh node rotation is not identity")
        require(all(abs(float(a) - float(b)) <= EPSILON
                    for a, b in zip(scale, [1.0, 1.0, 1.0])),
                "Shelf mesh node scale is not identity")

    bounds = mesh_bounds(document)
    sidecar = validate_sidecar(collider_path, bounds)
    report = {
        "asset": "Level 1 scratch-authored retail-backroom metal shelf",
        "blender_export_format": "glTF 2.0 binary",
        "mesh_count": len(document.get("meshes", [])),
        "node_count": len(document.get("nodes", [])),
        "material_count": len(document.get("materials", [])),
        "embedded_image_count": len(document.get("images", [])),
        "glb_bytes": input_path.stat().st_size,
        "glb_sha256": sha256(input_path),
        **bounds,
        "colliders": sidecar,
        "approval": "pending-in-engine-review",
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--colliders", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = validate(args.input, args.colliders, args.report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
