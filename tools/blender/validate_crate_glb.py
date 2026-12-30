"""Structural validator for the generated Level 1 crate GLB.

This validator uses only Python's standard library and can run in CI without
Blender. It checks the GLB container, scene graph, mesh attributes, materials,
embedded textures, mesh counts and body/lid contact plane.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from typing import Any


EXPECTED_MESHES = {
    "Crate_Body_Mesh",
    "Crate_Lid_Mesh",
}
EXPECTED_NODES = {
    "Level1_Featureless_Crate_Body",
    "Crate_Lid_Removable",
}
REQUIRED_ATTRIBUTES = {"POSITION", "NORMAL", "TEXCOORD_0"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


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
    chunk_types = []
    while offset < len(data):
        require(offset + 8 <= len(data), "Truncated GLB chunk header")
        chunk_length, chunk_type = struct.unpack_from("<I4s", data, offset)
        offset += 8
        end = offset + chunk_length
        require(end <= len(data), "GLB chunk extends beyond file length")
        chunk_types.append(chunk_type.decode("ascii", errors="replace"))
        payload = data[offset:end]
        if chunk_type == b"JSON":
            require(json_chunk is None, "GLB contains multiple JSON chunks")
            json_chunk = payload
        elif chunk_type == b"BIN\\x00":
            require(binary_chunk is None, "GLB contains multiple BIN chunks")
            binary_chunk = payload
        offset = end

    require(json_chunk is not None, "GLB has no JSON chunk")
    require(binary_chunk is not None, "GLB has no embedded BIN chunk")
    document = json.loads(json_chunk.decode("utf-8").rstrip(" \\t\\r\\n\\x00"))
    require(document.get("asset", {}).get("version") == "2.0", "glTF asset version is not 2.0")
    return document, binary_chunk


def accessor(document: dict[str, Any], index: int, expected_type: str | None = None):
    accessors = document.get("accessors", [])
    require(0 <= index < len(accessors), f"Invalid accessor index: {index}")
    value = accessors[index]
    if expected_type:
        require(value.get("type") == expected_type, f"Accessor {index} expected {expected_type}")
    require(value.get("count", 0) > 0, f"Accessor {index} has no elements")
    require(value.get("bufferView") is not None, f"Accessor {index} has no bufferView")
    require(0 <= value["bufferView"] < len(document.get("bufferViews", [])),
            f"Accessor {index} references an invalid bufferView")
    return value


def vector3_bounds(value: dict[str, Any], label: str):
    minimum = value.get("min")
    maximum = value.get("max")
    require(isinstance(minimum, list) and len(minimum) == 3, f"{label} has no POSITION min bounds")
    require(isinstance(maximum, list) and len(maximum) == 3, f"{label} has no POSITION max bounds")
    require(all(float(a) <= float(b) for a, b in zip(minimum, maximum)),
            f"{label} has invalid POSITION bounds")
    return [float(x) for x in minimum], [float(x) for x in maximum]


def validate(document: dict[str, Any], binary_chunk: bytes) -> dict[str, Any]:
    buffers = document.get("buffers", [])
    require(len(buffers) == 1, "Expected exactly one embedded glTF buffer")
    require(buffers[0].get("uri") is None, "GLB buffer unexpectedly references an external URI")
    require(0 < buffers[0].get("byteLength", 0) <= len(binary_chunk),
            "Embedded buffer byteLength is invalid")

    buffer_views = document.get("bufferViews", [])
    for index, view in enumerate(buffer_views):
        require(view.get("buffer") == 0, f"bufferView {index} references a non-embedded buffer")
        start = int(view.get("byteOffset", 0))
        length = int(view.get("byteLength", 0))
        require(length > 0 and start >= 0 and start + length <= len(binary_chunk),
                f"bufferView {index} is outside the embedded BIN chunk")

    meshes = document.get("meshes", [])
    nodes = document.get("nodes", [])
    require({mesh.get("name") for mesh in meshes} == EXPECTED_MESHES,
            f"Unexpected crate mesh names: {[mesh.get('name') for mesh in meshes]}")
    require({node.get("name") for node in nodes} == EXPECTED_NODES,
            f"Unexpected crate scene nodes: {[node.get('name') for node in nodes]}")
    require(len(meshes) == 2 and len(nodes) == 2, "Expected exactly body and removable-lid meshes/nodes")
    require(not document.get("cameras"), "Camera leaked into the exported crate GLB")
    require(not document.get("animations"), "Unexpected animation data in the static crate asset")

    node_by_name = {node["name"]: node for node in nodes}
    require(node_by_name["Level1_Featureless_Crate_Body"].get("mesh") == 0,
            "Body node does not reference the body mesh")
    require(node_by_name["Crate_Lid_Removable"].get("mesh") == 1,
            "Lid node does not reference the lid mesh")

    mesh_summaries = {}
    bounds_by_name = {}
    total_triangles = 0
    total_vertices = 0
    for mesh in meshes:
        primitives = mesh.get("primitives", [])
        require(len(primitives) == 1, f"{mesh['name']} must contain exactly one primitive")
        primitive = primitives[0]
        require(primitive.get("mode", 4) == 4, f"{mesh['name']} is not triangle-list geometry")
        attributes = primitive.get("attributes", {})
        require(REQUIRED_ATTRIBUTES.issubset(attributes),
                f"{mesh['name']} is missing POSITION/NORMAL/TEXCOORD_0")
        position = accessor(document, attributes["POSITION"], "VEC3")
        normal = accessor(document, attributes["NORMAL"], "VEC3")
        uv = accessor(document, attributes["TEXCOORD_0"], "VEC2")
        require(position["count"] == normal["count"] == uv["count"],
                f"{mesh['name']} attribute counts do not match")
        minimum, maximum = vector3_bounds(position, mesh["name"])

        indices = primitive.get("indices")
        require(indices is not None, f"{mesh['name']} has no indexed topology")
        index_accessor = accessor(document, indices, "SCALAR")
        index_count = int(index_accessor["count"])
        require(index_count >= 3 and index_count % 3 == 0,
                f"{mesh['name']} index count is not a valid triangle list")
        triangles = index_count // 3
        total_triangles += triangles
        total_vertices += int(position["count"])
        mesh_summaries[mesh["name"]] = {
            "vertices": int(position["count"]),
            "triangles": triangles,
            "bounds_min": minimum,
            "bounds_max": maximum,
        }
        bounds_by_name[mesh["name"]] = (minimum, maximum)

        material_index = primitive.get("material")
        require(material_index is not None and
                0 <= material_index < len(document.get("materials", [])),
                f"{mesh['name']} has no valid material")

    # With export_yup enabled, Blender's Z-up world is converted to glTF Y-up.
    # Check that the body's top and the lid's bottom still meet exactly after
    # node transforms, preventing a GLB-only transform regression.
    body_min, body_max = bounds_by_name["Crate_Body_Mesh"]
    lid_min, lid_max = bounds_by_name["Crate_Lid_Mesh"]
    lid_node = node_by_name["Crate_Lid_Removable"]
    translation = lid_node.get("translation", [0.0, 0.0, 0.0])
    require(len(translation) == 3, "Lid node translation is invalid")
    lid_world_min = [lid_min[i] + float(translation[i]) for i in range(3)]
    lid_world_max = [lid_max[i] + float(translation[i]) for i in range(3)]
    require(abs(body_min[1]) < 1e-4, "Body does not start at floor height in glTF Y-up coordinates")
    require(abs(body_max[1] - lid_world_min[1]) < 1e-4,
            "Exported lid does not contact the top of the crate body")
    require(abs(body_min[0] + body_max[0]) < 1e-4 and
            abs(body_min[2] + body_max[2]) < 1e-4,
            "Body is not centered about its floor origin")

    materials = document.get("materials", [])
    require(len(materials) == 1, f"Expected one shared wood material, got {len(materials)}")
    pbr = materials[0].get("pbrMetallicRoughness", {})
    require(pbr.get("baseColorTexture") is not None, "Wood base-color texture is missing")
    require(pbr.get("metallicRoughnessTexture") is not None, "Wood metallic/roughness texture is missing")
    require(materials[0].get("normalTexture") is not None, "Wood normal texture is missing")

    images = document.get("images", [])
    textures = document.get("textures", [])
    require(len(images) >= 3 and len(textures) >= 3,
            "Expected embedded wood albedo, normal and metallic/roughness textures")
    for index, image in enumerate(images):
        require(image.get("uri") is None, f"Image {index} is external instead of embedded")
        require(image.get("mimeType") in {"image/png", "image/jpeg"},
                f"Image {index} has an unsupported MIME type")
        view = image.get("bufferView")
        require(view is not None and 0 <= view < len(buffer_views),
                f"Image {index} has no valid embedded bufferView")
    base_texture_index = pbr["baseColorTexture"]["index"]
    require(0 <= base_texture_index < len(textures), "Base-color texture index is invalid")
    albedo_image_index = textures[base_texture_index].get("source")
    require(albedo_image_index is not None and 0 <= albedo_image_index < len(images),
            "Base-color texture has no valid embedded image")
    albedo = images[albedo_image_index]
    require(albedo.get("mimeType") == "image/png" and
            "albedo_tinted" in albedo.get("name", ""),
            "Expected the GLB-safe baked, tinted wood albedo PNG")

    return {
        "asset": "Level 1 featureless wooden crate",
        "mesh_count": len(meshes),
        "node_count": len(nodes),
        "vertex_count": total_vertices,
        "triangle_count": total_triangles,
        "meshes": mesh_summaries,
        "embedded_images": [
            {"name": image.get("name"), "mimeType": image.get("mimeType")}
            for image in images
        ],
        "body_top_y_m": body_max[1],
        "lid_bottom_y_m": lid_world_min[1],
        "lid_top_y_m": lid_world_max[1],
        "body_lid_contact_error_m": abs(body_max[1] - lid_world_min[1]),
        "glb_sha256": hashlib.sha256(GLB_PATH.read_bytes()).hexdigest(),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    document, binary_chunk = read_glb(args.input)
    global GLB_PATH
    GLB_PATH = args.input
    report = validate(document, binary_chunk)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
