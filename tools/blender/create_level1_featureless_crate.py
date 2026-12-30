"""Build a restrained, physically coherent Level 1 wooden crate in Blender.

Run from the repository root:
  blender --background --python tools/blender/create_level1_featureless_crate.py

Optional environment variables:
  CRATE_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.glb
  CRATE_BLEND_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.blend
  CRATE_TEXTURE_DIR=public/assets/level-1/wooden_planks
  CRATE_WIDTH=0.60 CRATE_DEPTH=0.45 CRATE_HEIGHT=0.40

The Level 1 article calls these featureless wooden boxes. It does not define
dimensions, joinery, board count or lid mechanics. Those remain art-direction
choices. This model deliberately avoids decorative hardware and markings.

Requires Blender 4.2+ and its bundled glTF 2.0 exporter.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(os.environ.get(
    "CRATE_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate.glb",
))
BLEND_OUTPUT = Path(os.environ.get(
    "CRATE_BLEND_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate.blend",
))
TEXTURE_DIR = Path(os.environ.get(
    "CRATE_TEXTURE_DIR",
    ROOT / "public/assets/level-1/wooden_planks",
))
WIDTH = float(os.environ.get("CRATE_WIDTH", "0.60"))
DEPTH = float(os.environ.get("CRATE_DEPTH", "0.45"))
HEIGHT = float(os.environ.get("CRATE_HEIGHT", "0.40"))
BOARD = 0.018
BEVEL = 0.0012
LID_CLEARANCE = 0.0008


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def find_map(suffix: str) -> Path | None:
    matches = sorted(TEXTURE_DIR.glob(f"*_{suffix}_2k.jpg"))
    return matches[0] if matches else None


def load_image(path: Path | None, color_space: str):
    if path is None or not path.is_file():
        return None
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = color_space
    return image


def image_node(nodes, links, image, name):
    node = nodes.new("ShaderNodeTexImage")
    node.name = name
    node.label = name
    node.image = image
    node.interpolation = "Linear"
    return node


def make_wood_material():
    material = bpy.data.materials.new("Level1_Crate_Wood_PBR")
    material.diffuse_color = (0.27, 0.19, 0.12, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.78
    shader.inputs["Metallic"].default_value = 0.0

    color = load_image(find_map("diff"), "sRGB")
    arm = load_image(find_map("arm"), "Non-Color")
    normal = load_image(find_map("nor_gl"), "Non-Color")
    rough = load_image(find_map("rough"), "Non-Color")

    if color:
        node = image_node(nodes, links, color, "Wood_Color_2K")
        links.new(node.outputs["Color"], shader.inputs["Base Color"])

    if arm:
        node = image_node(nodes, links, arm, "Wood_ARM_2K")
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(node.outputs["Color"], separate.inputs["Color"])
        # Poly Haven ARM convention: R=AO, G=roughness, B=metallic.
        if not rough:
            links.new(separate.outputs["Green"], shader.inputs["Roughness"])
        links.new(separate.outputs["Blue"], shader.inputs["Metallic"])
        # AO is intentionally not multiplied into base color here. The glTF
        # exporter does not reliably preserve arbitrary AO shader networks.

    if rough:
        node = image_node(nodes, links, rough, "Wood_Roughness_2K")
        links.new(node.outputs["Color"], shader.inputs["Roughness"])

    if normal:
        node = image_node(nodes, links, normal, "Wood_Normal_OpenGL_2K")
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.space = "TANGENT"
        normal_node.inputs["Strength"].default_value = 0.45
        links.new(node.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    material["source_material"] = "Poly Haven Wooden Planks (CC0)"
    material["texture_directory"] = str(TEXTURE_DIR)
    material["authoring_note"] = (
        "Inspect physical grain scale and normal strength in the target level. "
        "The source texture is a material candidate, not a finished crate."
    )
    return material


def create_board(name, dimensions, location, material, collection):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)

    bevel = obj.modifiers.new("Subtle_edge_break", "BEVEL")
    bevel.width = min(BEVEL, min(dimensions) * 0.04)
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(30)

    weighted = obj.modifiers.new("Weighted_corner_normals", "WEIGHTED_NORMAL")
    weighted.keep_sharp = True
    weighted.weight = 30
    for polygon in obj.data.polygons:
        polygon.use_smooth = False

    # Cube projection preserves physical proportions and gives each face a
    # stable orientation. It is preferable here to unrelated smart islands.
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(
        cube_size=1.0,
        correct_aspect=True,
        clip_to_bounds=False,
        scale_to_bounds=False,
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)

    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def set_origin_at_world_point(obj, point):
    bpy.context.scene.cursor.location = point
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.select_set(False)


def build_crate():
    if WIDTH <= 4 * BOARD or DEPTH <= 4 * BOARD or HEIGHT <= 4 * BOARD:
        raise ValueError("Crate dimensions are too small for the selected board thickness.")

    clear_scene()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    collection = bpy.data.collections.new("Level1_Featureless_Crate")
    bpy.context.scene.collection.children.link(collection)
    material = make_wood_material()

    half_w = WIDTH / 2
    half_d = DEPTH / 2
    body_height = HEIGHT - BOARD
    wall_center_z = BOARD + body_height / 2
    inner_w = WIDTH - 2 * BOARD
    inner_d = DEPTH - 2 * BOARD
    body_parts = []

    # The base occupies z=[0, BOARD]. Side walls start at its top and terminate
    # at z=HEIGHT-BOARD. Front/back fit between the side walls; the side walls
    # fit between front/back. This avoids intersecting corner panels and gaps.
    body_parts.append(create_board(
        "Base_panel", (WIDTH, DEPTH, BOARD),
        (0, 0, BOARD / 2), material, collection,
    ))
    body_parts.append(create_board(
        "Front_wall", (inner_w, BOARD, body_height),
        (0, -half_d + BOARD / 2, wall_center_z), material, collection,
    ))
    body_parts.append(create_board(
        "Back_wall", (inner_w, BOARD, body_height),
        (0, half_d - BOARD / 2, wall_center_z), material, collection,
    ))
    body_parts.append(create_board(
        "Left_wall", (BOARD, inner_d, body_height),
        (-half_w + BOARD / 2, 0, wall_center_z), material, collection,
    ))
    body_parts.append(create_board(
        "Right_wall", (BOARD, inner_d, body_height),
        (half_w - BOARD / 2, 0, wall_center_z), material, collection,
    ))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in body_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = body_parts[0]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = "Level1_Featureless_Crate_Body"
    body.data.name = "Crate_Body_Mesh"
    set_origin_at_world_point(body, (0, 0, 0))
    body["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    body["canon_visual_constraint"] = "featureless wooden box"
    body["outer_dimensions_m"] = [WIDTH, DEPTH, body_height]
    body["construction_note"] = (
        "Plain butt-jointed panel layout is an art-direction choice; "
        "the source article provides no construction blueprint."
    )

    # The lid rests directly on the wall tops. A tiny perimeter clearance is
    # provided for a removable fit, rather than suspending it above the body.
    lid_width = WIDTH - 2 * LID_CLEARANCE
    lid_depth = DEPTH - 2 * LID_CLEARANCE
    lid_center_z = HEIGHT - BOARD / 2
    lid = create_board(
        "Crate_Lid_Removable",
        (lid_width, lid_depth, BOARD),
        (0, 0, lid_center_z),
        material,
        collection,
    )
    set_origin_at_world_point(lid, (0, 0, lid_center_z))
    lid["interaction_role"] = "independent removable lid; no hinge or hardware"
    lid["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    lid["outer_dimensions_m"] = [lid_width, lid_depth, BOARD]

    # Add a non-rendering metadata object for the intended simple collider
    # dimensions. Runtime should build its own Rapier collider from metadata.
    body["collision_shape"] = "compound-panels"
    body["collision_note"] = "Use separate bottom and four wall colliders; do not fill the crate interior with one solid box."
    lid["collision_shape"] = "box"
    lid["collision_dimensions_m"] = [lid_width, lid_depth, BOARD]

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    lid.select_set(True)
    bpy.context.view_layer.objects.active = body

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    BLEND_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_yup=True,
    )
    print(f"Saved Blender source: {BLEND_OUTPUT}")
    print(f"Exported game asset: {OUTPUT}")
    print(
        f"Closed dimensions (m): {lid_width:.4f} x "
        f"{lid_depth:.4f} x {HEIGHT:.4f}"
    )
    print(
        "Body and removable lid are separate. Runtime collision, "
        "opening animation and anomaly behavior are not included."
    )


if __name__ == "__main__":
    build_crate()
