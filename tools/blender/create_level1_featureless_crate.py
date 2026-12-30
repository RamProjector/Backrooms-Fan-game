"""Create, validate and render a plain Level 1 wooden crate in Blender.

Run from the repository root:
  blender --background --python tools/blender/create_level1_featureless_crate.py

Optional environment variables:
  CRATE_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.glb
  CRATE_BLEND_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.blend
  CRATE_PREVIEW_OUTPUT=public/assets/level-1/generated/level1_featureless_crate_preview.png
  CRATE_TEXTURE_DIR=public/assets/level-1/plywood
  CRATE_WIDTH=0.60 CRATE_DEPTH=0.45 CRATE_HEIGHT=0.40

The Level 1 article describes featureless wooden boxes. It does not define
dimensions, board count, joinery or lid mechanics. Those are art-direction
choices. This model intentionally has no decorative hardware or markings.

Requires Blender 4.5 LTS or later and its bundled glTF 2.0 exporter.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(os.environ.get(
    "CRATE_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate.glb",
))
BLEND_OUTPUT = Path(os.environ.get(
    "CRATE_BLEND_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate.blend",
))
PREVIEW_OUTPUT = Path(os.environ.get(
    "CRATE_PREVIEW_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate_preview.png",
))
OPEN_PREVIEW_OUTPUT = Path(os.environ.get(
    "CRATE_OPEN_PREVIEW_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate_open_preview.png",
))
CONTEXT_PREVIEW_OUTPUT = Path(os.environ.get(
    "CRATE_CONTEXT_PREVIEW_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate_floor_context.png",
))
CONCRETE_TEXTURE_DIR = Path(os.environ.get(
    "CRATE_CONCRETE_TEXTURE_DIR",
    ROOT / "public/assets/level-1/concrete_floor_worn_001",
))
CONCRETE_WALL_TEXTURE_DIR = Path(os.environ.get(
    "CRATE_CONCRETE_WALL_TEXTURE_DIR",
    ROOT / "public/assets/level-1/concrete_wall_008",
))
COLLIDER_OUTPUT = Path(os.environ.get(
    "CRATE_COLLIDER_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_featureless_crate_colliders.json",
))
TEXTURE_DIR = Path(os.environ.get(
    "CRATE_TEXTURE_DIR",
    ROOT / "public/assets/level-1/plywood",
))
WIDTH = float(os.environ.get("CRATE_WIDTH", "0.60"))
DEPTH = float(os.environ.get("CRATE_DEPTH", "0.45"))
HEIGHT = float(os.environ.get("CRATE_HEIGHT", "0.40"))
BOARD = 0.012
FRAME_WIDTH = 0.024
BEVEL = 0.0008
LID_CLEARANCE = 0.0008
PANEL_UV_TILE_M = 0.50
EPSILON = 1e-5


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


def image_node(nodes, image, name):
    node = nodes.new("ShaderNodeTexImage")
    node.name = name
    node.label = name
    node.image = image
    node.interpolation = "Linear"
    return node


def make_wood_material():
    material = bpy.data.materials.new("Level1_Crate_Plywood_PBR")
    material.diffuse_color = (0.48, 0.34, 0.22, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.82
    shader.inputs["Metallic"].default_value = 0.0

    color = load_image(find_map("diff"), "sRGB")
    arm = load_image(find_map("arm"), "Non-Color")
    normal = load_image(find_map("nor_gl"), "Non-Color")
    rough = load_image(find_map("rough"), "Non-Color")
    missing = [
        name for name, image in (
            ("diffuse", color),
            ("ARM", arm),
            ("OpenGL normal", normal),
            ("roughness", rough),
        )
        if image is None
    ]
    if missing:
        raise FileNotFoundError(
            f"Required Poly Haven Plywood 2K maps are missing in {TEXTURE_DIR}: "
            + ", ".join(missing)
        )

    # Bake a subtle warm/aged correction into the source albedo. The main
    # plywood faces should remain light, continuous and low-sheen, not resemble
    # stacked dark planks or freshly varnished furniture.
    albedo_multiplier = np.array((0.72, 0.65, 0.53), dtype=np.float32)
    pixels = np.empty(len(color.pixels), dtype=np.float32)
    color.pixels.foreach_get(pixels)
    rgba = pixels.reshape((-1, 4))
    rgba[:, :3] *= albedo_multiplier
    np.clip(rgba[:, :3], 0.0, 1.0, out=rgba[:, :3])
    color.pixels.foreach_set(pixels)
    color.update()

    # A baked PNG is used because arbitrary shader color-correction nodes are
    # not guaranteed to survive the glTF export path.
    tinted_path = Path("/tmp/level1_crate_plywood_albedo_tinted.png")
    color.filepath_raw = str(tinted_path)
    color.file_format = "PNG"
    color.save()
    color.pack()
    tinted_path.unlink(missing_ok=True)
    node = image_node(nodes, color, "Plywood_Color_Tinted_For_glTF")
    links.new(node.outputs["Color"], shader.inputs["Base Color"])

    for image in (arm, normal, rough):
        image.pack()

    node = image_node(nodes, arm, "Plywood_ARM_2K")
    separate = nodes.new("ShaderNodeSeparateColor")
    separate.mode = "RGB"
    links.new(node.outputs["Color"], separate.inputs["Color"])
    # Poly Haven ARM convention: R=AO, G=roughness, B=metallic.
    links.new(separate.outputs["Blue"], shader.inputs["Metallic"])

    node = image_node(nodes, rough, "Plywood_Roughness_2K")
    links.new(node.outputs["Color"], shader.inputs["Roughness"])

    node = image_node(nodes, normal, "Plywood_Normal_OpenGL_2K")
    normal_node = nodes.new("ShaderNodeNormalMap")
    normal_node.space = "TANGENT"
    normal_node.inputs["Strength"].default_value = 0.18
    links.new(node.outputs["Color"], normal_node.inputs["Color"])
    links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    material["source_material"] = "Poly Haven Plywood (CC0)"
    material["texture_directory"] = str(TEXTURE_DIR)
    material["source_physical_dimensions_m"] = [0.5, 0.5]
    material["uv_tile_size_m"] = PANEL_UV_TILE_M
    material["albedo_multiplier_linear"] = [float(v) for v in albedo_multiplier]
    material["albedo_correction_baked_for_glTF"] = True
    material["authoring_note"] = (
        "Continuous plywood grain for broad faces. Verify physical UV scale, "
        "grain orientation and aged color in Level 1 lighting."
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

    # UVs are generated before modifiers are applied. Each panel keeps its own
    # orientation while cube projection uses physical dimensions.
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(
        cube_size=PANEL_UV_TILE_M,
        correct_aspect=True,
        clip_to_bounds=False,
        scale_to_bounds=False,
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    # Apply each panel's bevel before joining. Otherwise Blender's object-join
    # operation would retain only the active panel's modifier stack.
    for modifier in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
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


def world_bounds(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (
        tuple(min(p[i] for p in points) for i in range(3)),
        tuple(max(p[i] for p in points) for i in range(3)),
    )


def blender_box_to_gltf_collider(box):
    center = box["center"]
    size = box["size"]
    # Blender XYZ is Z-up. Exported glTF nodes are Y-up:
    # (x, y, z)_Blender -> (x, z, -y)_glTF.
    return {
        "shape": "cuboid",
        "center_m": [float(center[0]), float(center[2]), -float(center[1])],
        "half_extents_m": [
            float(size[0]) / 2,
            float(size[2]) / 2,
            float(size[1]) / 2,
        ],
    }


def validate_geometry(body, lid, wall_height, lid_width, lid_depth):
    body_min, body_max = world_bounds(body)
    lid_min, lid_max = world_bounds(lid)
    expected = {
        "body_min_z": 0.0,
        "body_max_z": HEIGHT - BOARD,
        "lid_min_z": HEIGHT - BOARD,
        "lid_max_z": HEIGHT,
    }
    actual = {
        "body_min_z": body_min[2],
        "body_max_z": body_max[2],
        "lid_min_z": lid_min[2],
        "lid_max_z": lid_max[2],
    }
    for key, expected_value in expected.items():
        if abs(actual[key] - expected_value) > EPSILON:
            raise RuntimeError(
                f"Crate geometry validation failed: {key}={actual[key]:.6f}, "
                f"expected {expected_value:.6f}"
            )
    if abs((body_max[0] - body_min[0]) - WIDTH) > EPSILON:
        raise RuntimeError("Crate body width does not match the configured width.")
    if abs((body_max[1] - body_min[1]) - DEPTH) > EPSILON:
        raise RuntimeError("Crate body depth does not match the configured depth.")
    if abs((lid_max[0] - lid_min[0]) - lid_width) > EPSILON:
        raise RuntimeError("Crate lid width is invalid.")
    if abs((lid_max[1] - lid_min[1]) - lid_depth) > EPSILON:
        raise RuntimeError("Crate lid depth is invalid.")
    if wall_height <= 0:
        raise RuntimeError("Crate wall height must be positive.")
    return actual


def make_concrete_floor_material():
    material = bpy.data.materials.new("Level1_Worn_Concrete_Floor_PBR")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.88
    shader.inputs["Metallic"].default_value = 0.0

    def surface_map(suffix, color_space, name):
        matches = sorted(CONCRETE_TEXTURE_DIR.glob(f"*_{suffix}_2k.jpg"))
        if not matches:
            return None
        image = bpy.data.images.load(str(matches[0]), check_existing=True)
        image.colorspace_settings.name = color_space
        image.pack()
        return image_node(nodes, image, name)

    color = surface_map("diff", "sRGB", "Concrete_Color_2K")
    rough = surface_map("rough", "Non-Color", "Concrete_Roughness_2K")
    arm = surface_map("arm", "Non-Color", "Concrete_ARM_2K")
    normal = surface_map("nor_gl", "Non-Color", "Concrete_Normal_OpenGL_2K")

    if color:
        links.new(color.outputs["Color"], shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (0.22, 0.22, 0.20, 1.0)
    if rough:
        links.new(rough.outputs["Color"], shader.inputs["Roughness"])
    elif arm:
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(arm.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Green"], shader.inputs["Roughness"])
    if normal:
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.space = "TANGENT"
        normal_node.inputs["Strength"].default_value = 0.45
        links.new(normal.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])
    if arm:
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(arm.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Blue"], shader.inputs["Metallic"])

    material["source_material"] = "Poly Haven Concrete Floor Worn 001 (CC0)"
    material["source_texture_directory"] = str(CONCRETE_TEXTURE_DIR)
    material["source_physical_dimensions_m"] = [3.0, 3.0]
    return material


def make_concrete_wall_material():
    material = bpy.data.materials.new("Level1_Discolored_Concrete_Wall_PBR")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.9
    shader.inputs["Metallic"].default_value = 0.0

    def surface_map(suffix, color_space, name):
        matches = sorted(CONCRETE_WALL_TEXTURE_DIR.glob(f"*_{suffix}_2k.jpg"))
        if not matches:
            return None
        image = bpy.data.images.load(str(matches[0]), check_existing=True)
        image.colorspace_settings.name = color_space
        image.pack()
        return image_node(nodes, image, name)

    color = surface_map("diff", "sRGB", "Concrete_Wall_Color_2K")
    rough = surface_map("rough", "Non-Color", "Concrete_Wall_Roughness_2K")
    arm = surface_map("arm", "Non-Color", "Concrete_Wall_ARM_2K")
    normal = surface_map("nor_gl", "Non-Color", "Concrete_Wall_Normal_OpenGL_2K")

    if color:
        links.new(color.outputs["Color"], shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (0.20, 0.21, 0.20, 1.0)
    if rough:
        links.new(rough.outputs["Color"], shader.inputs["Roughness"])
    elif arm:
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(arm.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Green"], shader.inputs["Roughness"])
    if normal:
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.space = "TANGENT"
        normal_node.inputs["Strength"].default_value = 0.38
        links.new(normal.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])
    if arm:
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(arm.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Blue"], shader.inputs["Metallic"])

    material["source_material"] = "Poly Haven Concrete Wall 008 (CC0)"
    material["source_texture_directory"] = str(CONCRETE_WALL_TEXTURE_DIR)
    material["preview_only"] = True
    return material


def add_level1_floor_context(collection):
    # Preview-only architecture is deliberately kept out of the game GLB.
    # The floor top sits 0.5 mm below the crate base to avoid z-fighting while
    # preserving a convincing contact shadow.
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.0, 0.0, -0.0005))
    floor = bpy.context.object
    floor.name = "Preview_Only_Level1_Worn_Concrete_Floor"
    floor.dimensions = (3.0, 3.0, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    floor.data.materials.append(make_concrete_floor_material())
    for old_collection in list(floor.users_collection):
        old_collection.objects.unlink(floor)
    collection.objects.link(floor)
    floor["preview_only"] = True
    floor["source_lore_context"] = "Level 1 Halls: concrete floors"
    floor["contact_offset_m"] = -0.0005

    # The Level 1 Halls include bland, discolored concrete walls. This is a
    # neutral wall-context backdrop, not a claim about a specific room layout.
    bpy.ops.mesh.primitive_plane_add(
        size=2.0,
        location=(0.0, 0.62, 1.10),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    wall = bpy.context.object
    wall.name = "Preview_Only_Level1_Discolored_Concrete_Wall"
    wall.dimensions = (3.0, 2.2, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    wall.data.materials.append(make_concrete_wall_material())
    for old_collection in list(wall.users_collection):
        old_collection.objects.unlink(wall)
    collection.objects.link(wall)
    wall["preview_only"] = True
    wall["source_lore_context"] = "Level 1 Halls: bland, discolored concrete walls"
    return floor, wall


def make_studio_setup(collection):
    target = Vector((0.0, 0.0, HEIGHT * 0.48))

    bpy.ops.object.camera_add(location=(1.18, -1.55, 1.12))
    camera = bpy.context.object
    camera.name = "Studio_Camera"
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 58
    camera.data.dof.use_dof = False
    bpy.context.scene.camera = camera

    def area_light(name, location, power, size, color):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = color
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
        for old_collection in list(light.users_collection):
            old_collection.objects.unlink(light)
        collection.objects.link(light)
        return light

    for obj in (camera,):
        for old_collection in list(obj.users_collection):
            old_collection.objects.unlink(obj)
        collection.objects.link(obj)

    area_light("Studio_Key_Softbox", (0.0, -1.25, 0.95), 130, 1.2, (1.0, 0.91, 0.80))
    area_light("Studio_Fill_Softbox", (1.15, 0.15, 0.75), 85, 1.0, (0.82, 0.88, 1.0))
    area_light("Studio_Rim_Softbox", (-0.8, 0.75, 1.15), 60, 0.95, (1.0, 0.96, 0.88))

    world = bpy.data.worlds.new("Crate_Studio_World") if not bpy.data.worlds else bpy.data.worlds[0]
    bpy.context.scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
    background.inputs["Strength"].default_value = 0.20


def build_crate():
    if bpy.app.version < (4, 5, 0):
        raise RuntimeError(
            f"Blender 4.5+ required; found {bpy.app.version_string}"
        )
    if min(WIDTH, DEPTH, HEIGHT) <= 4 * FRAME_WIDTH:
        raise ValueError("Crate dimensions are too small for the selected frame width.")

    clear_scene()
    # Avoid Blender creating a .blend1 backup when the final staged scene is saved.
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    collection = bpy.data.collections.new("Level1_Featureless_Crate")
    scene.collection.children.link(collection)
    material = make_wood_material()

    half_w = WIDTH / 2
    half_d = DEPTH / 2
    body_height = HEIGHT - BOARD
    base_shell_height = FRAME_WIDTH + BOARD
    wall_panel_height = body_height - base_shell_height - FRAME_WIDTH
    wall_center_z = base_shell_height + wall_panel_height / 2
    wall_panel_min_z = wall_center_z - wall_panel_height / 2
    wall_panel_max_z = wall_center_z + wall_panel_height / 2
    expected_wall_top_z = body_height - FRAME_WIDTH
    if abs(wall_panel_min_z - base_shell_height) > EPSILON:
        raise RuntimeError("Plywood walls must sit on the top face of the bottom assembly.")
    if abs(wall_panel_max_z - expected_wall_top_z) > EPSILON:
        raise RuntimeError("Plywood walls must terminate at the lower face of the top rails.")
    wall_collider_height = body_height - base_shell_height
    wall_collider_center_z = base_shell_height + wall_collider_height / 2
    inner_w = WIDTH - 2 * FRAME_WIDTH
    inner_d = DEPTH - 2 * FRAME_WIDTH
    body_parts = []

    # The reference image shows broad, continuous wooden faces with a simple
    # reinforcing perimeter frame. The article calls the boxes featureless;
    # no agent-added markings or decorative fittings are part of this model.
    # Frame details below are an art-direction interpretation of that image,
    # not a canon-specified construction blueprint.

    # Recessed base panel sits on the lower frame rails, leaving the interior
    # floor broad and continuous rather than exposing separate narrow slats.
    body_parts.append(create_board(
        "Plywood_Base_Panel",
        (inner_w, inner_d, BOARD),
        (0, 0, FRAME_WIDTH + BOARD / 2),
        material,
        collection,
    ))

    # Four broad plywood walls. Their outer faces are recessed behind the
    # perimeter frame by exactly FRAME_WIDTH; UV projection follows each
    # face's physical orientation and uses the texture's 0.5 m tile width.
    front_y = -half_d + FRAME_WIDTH + BOARD / 2
    back_y = half_d - FRAME_WIDTH - BOARD / 2
    left_x = -half_w + FRAME_WIDTH + BOARD / 2
    right_x = half_w - FRAME_WIDTH - BOARD / 2
    body_parts.append(create_board(
        "Plywood_Front_Panel",
        (inner_w, BOARD, wall_panel_height),
        (0, front_y, wall_center_z),
        material,
        collection,
    ))
    body_parts.append(create_board(
        "Plywood_Back_Panel",
        (inner_w, BOARD, wall_panel_height),
        (0, back_y, wall_center_z),
        material,
        collection,
    ))
    body_parts.append(create_board(
        "Plywood_Left_Panel",
        (BOARD, inner_d, wall_panel_height),
        (left_x, 0, wall_center_z),
        material,
        collection,
    ))
    body_parts.append(create_board(
        "Plywood_Right_Panel",
        (BOARD, inner_d, wall_panel_height),
        (right_x, 0, wall_center_z),
        material,
        collection,
    ))

    # Four uninterrupted corner posts give the box a credible timber frame.
    # They are square-section members, not decorative corner caps.
    for x_sign, x_name in ((-1, "Left"), (1, "Right")):
        for y_sign, y_name in ((-1, "Front"), (1, "Back")):
            body_parts.append(create_board(
                f"Frame_{x_name}_{y_name}_Corner_Post",
                (FRAME_WIDTH, FRAME_WIDTH, body_height),
                (
                    x_sign * (half_w - FRAME_WIDTH / 2),
                    y_sign * (half_d - FRAME_WIDTH / 2),
                    body_height / 2,
                ),
                material,
                collection,
            ))

    # Top and bottom rails connect the posts. The long rails stop at the
    # posts; the end rails fit between them. All members remain within the
    # same 0.60 × 0.45 × body-height outer envelope.
    for z_name, z_center in (
        ("Bottom", FRAME_WIDTH / 2),
        ("Top", body_height - FRAME_WIDTH / 2),
    ):
        body_parts.append(create_board(
            f"Frame_Front_{z_name}_Rail",
            (inner_w, FRAME_WIDTH, FRAME_WIDTH),
            (0, -half_d + FRAME_WIDTH / 2, z_center),
            material,
            collection,
        ))
        body_parts.append(create_board(
            f"Frame_Back_{z_name}_Rail",
            (inner_w, FRAME_WIDTH, FRAME_WIDTH),
            (0, half_d - FRAME_WIDTH / 2, z_center),
            material,
            collection,
        ))
        body_parts.append(create_board(
            f"Frame_Left_{z_name}_Rail",
            (FRAME_WIDTH, inner_d, FRAME_WIDTH),
            (-half_w + FRAME_WIDTH / 2, 0, z_center),
            material,
            collection,
        ))
        body_parts.append(create_board(
            f"Frame_Right_{z_name}_Rail",
            (FRAME_WIDTH, inner_d, FRAME_WIDTH),
            (half_w - FRAME_WIDTH / 2, 0, z_center),
            material,
            collection,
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
    body["plywood_panel_thickness_m"] = BOARD
    body["frame_member_width_m"] = FRAME_WIDTH
    body["base_shell_height_m"] = base_shell_height
    body["wall_panel_vertical_bounds_m"] = [
        base_shell_height,
        body_height - FRAME_WIDTH,
    ]
    body["construction_note"] = (
        "Broad plywood faces with butt-fitted perimeter rails and four "
        "corner posts, based on the Wikidot crate reference image. Exact "
        "dimensions and joinery are art-direction choices, not canon facts."
    )

    # The removable top uses one broad plywood insert with four flush
    # perimeter battens. Its bottom plane sits exactly on the body wall/frame
    # tops; the lid remains one independently selectable game node.
    lid_width = WIDTH - 2 * LID_CLEARANCE
    lid_depth = DEPTH - 2 * LID_CLEARANCE
    lid_center_z = HEIGHT - BOARD / 2
    lid_parts = []
    lid_parts.append(create_board(
        "Plywood_Lid_Panel",
        (lid_width - 2 * FRAME_WIDTH, lid_depth - 2 * FRAME_WIDTH, BOARD),
        (0, 0, lid_center_z),
        material,
        collection,
    ))
    lid_parts.append(create_board(
        "Frame_Lid_Front_Rail",
        (lid_width - 2 * FRAME_WIDTH, FRAME_WIDTH, BOARD),
        (0, -lid_depth / 2 + FRAME_WIDTH / 2, lid_center_z),
        material,
        collection,
    ))
    lid_parts.append(create_board(
        "Frame_Lid_Back_Rail",
        (lid_width - 2 * FRAME_WIDTH, FRAME_WIDTH, BOARD),
        (0, lid_depth / 2 - FRAME_WIDTH / 2, lid_center_z),
        material,
        collection,
    ))
    lid_parts.append(create_board(
        "Frame_Lid_Left_Rail",
        (FRAME_WIDTH, lid_depth - 2 * FRAME_WIDTH, BOARD),
        (-lid_width / 2 + FRAME_WIDTH / 2, 0, lid_center_z),
        material,
        collection,
    ))
    lid_parts.append(create_board(
        "Frame_Lid_Right_Rail",
        (FRAME_WIDTH, lid_depth - 2 * FRAME_WIDTH, BOARD),
        (lid_width / 2 - FRAME_WIDTH / 2, 0, lid_center_z),
        material,
        collection,
    ))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in lid_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = lid_parts[0]
    bpy.ops.object.join()
    lid = bpy.context.object
    lid.name = "Crate_Lid_Removable"
    lid.data.name = "Crate_Lid_Mesh"
    set_origin_at_world_point(lid, (0, 0, lid_center_z))
    lid.data.name = "Crate_Lid_Mesh"
    lid["interaction_role"] = "independent removable plywood lid with perimeter rails; no hinge or hardware"
    lid["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    lid["lid_clearance_per_side_m"] = LID_CLEARANCE

    # Rapier receives five face-to-face body colliders without volumetric
    # overlap: one thin bottom assembly (the lower rails plus plywood floor)
    # and four upper wall shells. Each wall shell spans the 24 mm frame plus
    # 12 mm plywood panel. Front/back own full width; side shells are trimmed
    # between them. The floor slab ends exactly where the wall shells begin.
    wall_shell_thickness = FRAME_WIDTH + BOARD
    side_wall_length = DEPTH - 2 * wall_shell_thickness
    if side_wall_length <= 0:
        raise ValueError("Crate depth is too small for the framed wall collider layout.")
    collider_boxes = [
        {
            "name": "base_floor",
            "center": [0.0, 0.0, base_shell_height / 2],
            "size": [WIDTH, DEPTH, base_shell_height],
        },
        {
            "name": "front_wall",
            "center": [0.0, -half_d + wall_shell_thickness / 2, wall_collider_center_z],
            "size": [WIDTH, wall_shell_thickness, wall_collider_height],
        },
        {
            "name": "back_wall",
            "center": [0.0, half_d - wall_shell_thickness / 2, wall_collider_center_z],
            "size": [WIDTH, wall_shell_thickness, wall_collider_height],
        },
        {
            "name": "left_wall",
            "center": [-half_w + wall_shell_thickness / 2, 0.0, wall_collider_center_z],
            "size": [wall_shell_thickness, side_wall_length, wall_collider_height],
        },
        {
            "name": "right_wall",
            "center": [half_w - wall_shell_thickness / 2, 0.0, wall_collider_center_z],
            "size": [wall_shell_thickness, side_wall_length, wall_collider_height],
        },
    ]
    # Collider transforms must use the same basis and units as the exported
    # glTF nodes. Rapier cuboids consume half-extents, not full dimensions.
    gltf_body_colliders = [
        {"name": box["name"], **blender_box_to_gltf_collider(box)}
        for box in collider_boxes
    ]
    gltf_lid_collider = {
        "shape": "cuboid",
        "center_m": [0.0, 0.0, 0.0],
        "half_extents_m": [lid_width / 2, BOARD / 2, lid_depth / 2],
    }
    body["collision_shape"] = "compound-frame-and-panels"
    body["collider_coordinate_system"] = "glTF Y-up meters"
    body["collider_boxes_json"] = json.dumps(
        gltf_body_colliders, separators=(",", ":")
    )
    lid["collision_shape"] = "cuboid"
    lid["collision_coordinate_system"] = "glTF Y-up meters"
    lid["collision_half_extents_m"] = gltf_lid_collider["half_extents_m"]
    lid["collision_center_local_m"] = [0.0, 0.0, 0.0]

    collider_data = {
        "schema_version": 1,
        "asset": "level1_featureless_crate",
        "coordinate_system": "glTF Y-up",
        "units": "meters",
        "rapier_dimensions": (
            "half-extents; pass directly to ColliderDesc.cuboid(hx, hy, hz)"
        ),
        "body": {
            "node": "Level1_Featureless_Crate_Body",
            "origin": "bottom_center",
            "shape": "compound",
            "frame_member_width_m": FRAME_WIDTH,
            "plywood_panel_thickness_m": BOARD,
            "base_shell_height_m": base_shell_height,
            "wall_shell_thickness_m": wall_shell_thickness,
            "collider_corner_policy": "bottom slab owns the lower rails; front/back upper shells own full width; side shells are trimmed between them",
            "colliders": gltf_body_colliders,
        },
        "lid": {
            "node": "Crate_Lid_Removable",
            "origin": "lid_center",
            "shape": "cuboid",
            "colliders": [gltf_lid_collider],
        },
    }
    COLLIDER_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    COLLIDER_OUTPUT.write_text(
        json.dumps(collider_data, indent=2) + "\n",
        encoding="utf-8",
    )

    validation = validate_geometry(body, lid, wall_panel_height, lid_width, lid_depth)
    body["geometry_validation"] = "passed"
    lid["geometry_validation"] = "passed"

    studio = bpy.data.collections.new("Studio_Render_Setup")
    scene.collection.children.link(studio)
    make_studio_setup(studio)

    # Stable render configuration for automated visual review. This render is
    # an authoring preview, not a substitute for the actual Level 1 lighting.
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.25
    scene.render.filepath = str(PREVIEW_OUTPUT)
    scene.render.image_settings.compression = 15

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    BLEND_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OPEN_PREVIEW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    CONTEXT_PREVIEW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    COLLIDER_OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    lid.select_set(True)
    bpy.context.view_layer.objects.active = body

    # Save an editable scene including the neutral studio camera and lighting.
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))

    # Export only the two game objects; studio camera and lights are excluded.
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

    # Closed studio preview.
    bpy.ops.render.render(write_still=True)

    # Add the preview-only Level 1 concrete floor before the open-lid view so
    # the removed lid visibly rests on a surface rather than appearing to float.
    add_level1_floor_context(studio)

    # Second inspection view: remove the lid from the opening, move it beside
    # the crate and tilt it slightly around its own center. This is a static
    # removable-lid presentation, not an animation or a hinge claim.
    lid.location.x = WIDTH / 2 + lid_width / 2 + 0.08
    lid.location.z = BOARD / 2
    lid.rotation_euler = (0.0, 0.0, 0.0)
    scene.camera.location = (1.55, -2.45, 1.72)
    target = Vector((0.22, 0.0, HEIGHT * 0.48))
    scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.lens = 56
    scene.render.filepath = str(OPEN_PREVIEW_OUTPUT)
    bpy.ops.render.render(write_still=True)

    # A third preview places the closed crate against concrete floor/wall
    # candidates. Hide product softboxes for this pass and use one restrained
    # overhead practical-like source so the asset is judged under flatter,
    # cooler warehouse-style illumination. This is art-direction lighting,
    # not a claim that every Level 1 area has this exact fixture or intensity.
    lid.location = (0.0, 0.0, lid_center_z)
    lid.rotation_euler = (0.0, 0.0, 0.0)
    for obj in studio.objects:
        if obj.type == "LIGHT" and obj.name.startswith("Studio_"):
            if obj.name == "Studio_Key_Softbox":
                obj.data.energy = 38
                obj.data.color = (0.88, 0.92, 1.0)
                obj.hide_render = False
            elif obj.name == "Studio_Fill_Softbox":
                # Reposition the fill in front of the crate. The earlier
                # rear-side placement left both vertical faces nearly black
                # in the concrete-context preview.
                obj.location = (1.0, -1.35, 0.72)
                obj.data.energy = 165
                obj.data.size = 1.25
                obj.data.color = (0.88, 0.92, 1.0)
                obj.rotation_euler = (
                    Vector((0.0, 0.0, 0.18)) - obj.location
                ).to_track_quat("-Z", "Y").to_euler()
                obj.hide_render = False
            else:
                obj.hide_render = True

    bpy.ops.object.light_add(type="AREA", location=(0.0, -0.05, 2.15))
    context_light = bpy.context.object
    context_light.name = "Preview_Only_Level1_Overhead_Area_Light"
    context_light.data.energy = 300
    context_light.data.shape = "RECTANGLE"
    context_light.data.size = 0.85
    context_light.data.size_y = 0.16
    context_light.data.color = (0.82, 0.88, 1.0)
    context_target = Vector((0.0, 0.05, 0.15))
    context_light.rotation_euler = (
        context_target - context_light.location
    ).to_track_quat("-Z", "Y").to_euler()
    for old_collection in list(context_light.users_collection):
        old_collection.objects.unlink(context_light)
    studio.objects.link(context_light)
    context_light["preview_only"] = True
    context_light["note"] = "Dominant cool overhead key with restrained front fills; preview stress lighting, not a canon-specific lighting specification."

    world_background = scene.world.node_tree.nodes.get("Background")
    world_background.inputs["Color"].default_value = (0.15, 0.16, 0.17, 1.0)
    world_background.inputs["Strength"].default_value = 0.16
    scene.view_settings.exposure = -0.35

    scene.camera.location = (1.45, -2.15, 1.05)
    target = Vector((0.0, 0.0, HEIGHT * 0.36))
    scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.lens = 52
    scene.render.filepath = str(CONTEXT_PREVIEW_OUTPUT)
    bpy.ops.render.render(write_still=True)

    print(f"Blender: {bpy.app.version_string}")
    print(f"Saved editable source: {BLEND_OUTPUT}")
    print(f"Exported GLB: {OUTPUT}")
    print(f"Rendered closed preview: {PREVIEW_OUTPUT}")
    print(f"Rendered open preview: {OPEN_PREVIEW_OUTPUT}")
    print(f"Rendered Level 1 floor context preview: {CONTEXT_PREVIEW_OUTPUT}")
    print(f"Exported Rapier collider sidecar: {COLLIDER_OUTPUT}")
    # Preserve the final closed, context-staged scene for inspection in Blender.
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))
    print(f"Closed dimensions (m): {WIDTH:.4f} x {DEPTH:.4f} x {HEIGHT:.4f}")
    print(f"Validated bounds: {json.dumps(validation, sort_keys=True)}")
    print(f"Body triangle count: {sum(len(poly.vertices) - 2 for poly in body.data.polygons)}")
    print("Body and removable lid remain separate. Gameplay behavior is not included.")


if __name__ == "__main__":
    build_crate()
