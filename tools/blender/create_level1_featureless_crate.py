"""Generate a plain, game-ready Level 1 wooden crate in Blender.

Run from the repository root:
  blender --background --python tools/blender/create_level1_featureless_crate.py

Optional environment variables:
  CRATE_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.glb
  CRATE_TEXTURE_DIR=public/assets/level-1/wooden_planks
  CRATE_WIDTH=0.60 CRATE_DEPTH=0.45 CRATE_HEIGHT=0.40

The Level 1 article describes featureless wooden boxes but does not define
dimensions or construction. Dimensions and board construction below are
explicitly proposed art-direction choices, not canon facts.

Requires Blender 4.2+ with the glTF 2.0 exporter.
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
TEXTURE_DIR = Path(os.environ.get(
    "CRATE_TEXTURE_DIR",
    ROOT / "public/assets/level-1/wooden_planks",
))
WIDTH = float(os.environ.get("CRATE_WIDTH", "0.60"))
DEPTH = float(os.environ.get("CRATE_DEPTH", "0.45"))
HEIGHT = float(os.environ.get("CRATE_HEIGHT", "0.40"))
BOARD = 0.018
GAP = 0.0015
BEVEL = 0.0018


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


def make_wood_material():
    material = bpy.data.materials.new("Level1_Crate_Wood_PBR")
    material.diffuse_color = (0.27, 0.19, 0.12, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.78

    color = load_image(find_map("diff"), "sRGB")
    rough = load_image(find_map("rough"), "Non-Color")
    normal = load_image(find_map("nor_gl"), "Non-Color")
    arm = load_image(find_map("arm"), "Non-Color")

    if color:
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "Wood_Color_2K"
        tex.image = color
        links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    if rough:
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "Wood_Roughness_2K"
        tex.image = rough
        links.new(tex.outputs["Color"], shader.inputs["Roughness"])
    if arm:
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "Wood_ARM_2K"
        tex.image = arm
        # ambientCG/Poly Haven ARM convention: R=AO, G=roughness, B=metallic.
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(tex.outputs["Color"], separate.inputs["Color"])
        if not rough:
            links.new(separate.outputs["Green"], shader.inputs["Roughness"])
        links.new(separate.outputs["Blue"], shader.inputs["Metallic"])
    if normal:
        tex = nodes.new("ShaderNodeTexImage")
        tex.name = "Wood_NormalGL_2K"
        tex.image = normal
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.inputs["Strength"].default_value = 0.55
        links.new(tex.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    material["source_material"] = "Poly Haven Wooden Planks (CC0)"
    material["texture_directory"] = str(TEXTURE_DIR)
    material["note"] = "Material candidate; inspect grain scale and tint in game."
    return material


def add_board(name: str, location, dimensions, material, collection):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    bevel = obj.modifiers.new("Small_real_edge_break", "BEVEL")
    bevel.width = min(BEVEL, min(dimensions) * 0.08)
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(30)
    normal_mod = obj.modifiers.new("Weighted_corner_normals", "WEIGHTED_NORMAL")
    normal_mod.keep_sharp = True
    normal_mod.weight = 35
    # Keep the board faces flat; weighted normals preserve clean edge shading.
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    # Smart UVs are applied to the actual board mesh, not left to exporter defaults.
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.015)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    for old_collection in list(obj.users_collection):
        old_collection.objects.unlink(obj)
    collection.objects.link(obj)
    return obj


def build_crate():
    if min(WIDTH, DEPTH, HEIGHT) <= BOARD * 4:
        raise ValueError("Crate dimensions are too small for the selected board thickness.")
    clear_scene()
    root = bpy.data.collections.new("Level1_Featureless_Crate")
    bpy.context.scene.collection.children.link(root)
    material = make_wood_material()

    half_w, half_d = WIDTH / 2, DEPTH / 2
    bottom_z = BOARD / 2
    wall_z = BOARD + (HEIGHT - BOARD) / 2
    inner_w = WIDTH - 2 * BOARD
    inner_d = DEPTH - 2 * BOARD
    objects = []

    # Plain base and four unadorned walls; no labels, handles, locks or metal trim.
    objects.append(add_board("Crate_Base", (0, 0, bottom_z),
                             (WIDTH, DEPTH, BOARD), material, root))
    objects.append(add_board("Crate_Front", (0, -half_d + BOARD / 2, wall_z),
                             (inner_w, BOARD, HEIGHT - BOARD), material, root))
    objects.append(add_board("Crate_Back", (0, half_d - BOARD / 2, wall_z),
                             (inner_w, BOARD, HEIGHT - BOARD), material, root))
    objects.append(add_board("Crate_Left", (-half_w + BOARD / 2, 0, wall_z),
                             (BOARD, inner_d, HEIGHT - BOARD), material, root))
    objects.append(add_board("Crate_Right", (half_w - BOARD / 2, 0, wall_z),
                             (BOARD, inner_d, HEIGHT - BOARD), material, root))

    # Removable plain lid is a separate object for later runtime interaction.
    lid = add_board("Crate_Lid_Removable",
                    (0, 0, HEIGHT + BOARD / 2 + GAP),
                    (WIDTH + 2 * GAP, DEPTH + 2 * GAP, BOARD),
                    material, root)
    lid["interaction_role"] = "separate removable lid; no hinge hardware modeled"
    objects.append(lid)

    # Join body boards only; keep the lid independently selectable.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects[:-1]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    body = bpy.context.object
    body.name = "Level1_Featureless_Crate_Body"
    body["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    body["canon_visual_constraint"] = "featureless wooden box"
    body["dimensions_m"] = [WIDTH, DEPTH, HEIGHT]
    body["construction_note"] = (
        "Board layout and dimensions are art-direction choices; "
        "the Wikidot does not specify a construction blueprint."
    )
    lid["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"

    # Put the origin at the bottom center for predictable floor placement.
    for obj in (body, lid):
        obj.location.z -= 0.0
        obj["units"] = "meters"
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    # Keep a neutral studio camera and lighting out of the exported game asset.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (body, lid):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = body
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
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
    print(f"Generated Level 1 crate: {OUTPUT}")
    print(f"Dimensions (m): {WIDTH:.3f} x {DEPTH:.3f} x {HEIGHT:.3f}")
    print(f"Wood texture directory: {TEXTURE_DIR}")
    print("Export includes body and separate lid; physics and anomaly behavior are not included.")


if __name__ == "__main__":
    build_crate()
