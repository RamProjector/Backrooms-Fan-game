"""Build a scratch-authored, wall-mounted Level 1 electrical-panel landmark.

Lore boundary:
  The Level 1 Wikidot page names an electric panel as a possible navigation
  landmark. It does not prescribe panel dimensions, manufacturer, appearance,
  circuitry, warning labels, lights or internal layout. This restrained
  industrial enclosure is an art-direction interpretation, not canon detail.

Run from the repository root:
  blender --background --python tools/blender/create_level1_electrical_panel.py

Requires Blender 4.5 LTS+ and the bundled glTF 2.0 exporter.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(os.environ.get(
    "PANEL_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_electrical_panel.glb",
))
BLEND_OUTPUT = Path(os.environ.get(
    "PANEL_BLEND_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_electrical_panel.blend",
))
CLOSED_PREVIEW = Path(os.environ.get(
    "PANEL_CLOSED_PREVIEW",
    ROOT / "public/assets/level-1/generated/level1_electrical_panel_closed.png",
))
OPEN_PREVIEW = Path(os.environ.get(
    "PANEL_OPEN_PREVIEW",
    ROOT / "public/assets/level-1/generated/level1_electrical_panel_open.png",
))
COLLIDER_OUTPUT = Path(os.environ.get(
    "PANEL_COLLIDER_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_electrical_panel_colliders.json",
))
WALL_TEXTURE_DIR = Path(os.environ.get(
    "PANEL_WALL_TEXTURE_DIR",
    ROOT / "public/assets/level-1/concrete_wall_008",
))

WIDTH = 0.48
HEIGHT = 0.62
DEPTH = 0.18
SHEET = 0.0035
DOOR_WIDTH = WIDTH - 0.018
DOOR_HEIGHT = HEIGHT - 0.018
DOOR_THICKNESS = 0.012
BEVEL = 0.0015
EPSILON = 1e-5


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def move_to_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def make_material(name, color, metallic=0.0, roughness=0.7):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    material["authoring_note"] = "Scratch-authored glTF-compatible Principled PBR material."
    return material


def add_box(name, dimensions, location, material, collection, bevel=BEVEL):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)

    if bevel > 0:
        modifier = obj.modifiers.new("Small_sheet_metal_edge_radius", "BEVEL")
        modifier.width = min(bevel, min(dimensions) * 0.16)
        modifier.segments = 3
        modifier.limit_method = "ANGLE"
        modifier.angle_limit = math.radians(28)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)

    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    move_to_collection(obj, collection)
    return obj


def add_cylinder(name, radius, depth, location, material, collection, axis="Z", vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler.x = math.radians(90)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.data.materials.append(material)

    bevel = obj.modifiers.new("Cylinder_edge_break", "BEVEL")
    bevel.width = min(0.0008, radius * 0.18)
    bevel.segments = 2
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    move_to_collection(obj, collection)
    return obj


def add_curve(name, points, radius, material, collection):
    data = bpy.data.curves.new(name, type="CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coordinate in zip(spline.bezier_points, points):
        point.co = coordinate
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    data.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    return obj


def join_parts(parts, name, mesh_name, collection):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    obj.data.name = mesh_name
    for old in list(obj.users_collection):
        if old != collection:
            old.objects.unlink(obj)
    if collection not in obj.users_collection:
        collection.objects.link(obj)
    return obj


def set_origin_world(obj, point):
    bpy.context.scene.cursor.location = point
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.select_set(False)


def load_wall_image(suffix, color_space):
    matches = sorted(WALL_TEXTURE_DIR.glob(f"*_{suffix}_2k.jpg"))
    if not matches:
        return None
    image = bpy.data.images.load(str(matches[0]), check_existing=True)
    image.colorspace_settings.name = color_space
    image.pack()
    return image


def make_wall_material():
    material = bpy.data.materials.new("Preview_Only_Level1_Concrete_Wall_008")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = 0.9
    shader.inputs["Metallic"].default_value = 0.0

    diffuse = load_wall_image("diff", "sRGB")
    rough = load_wall_image("rough", "Non-Color")
    arm = load_wall_image("arm", "Non-Color")
    normal = load_wall_image("nor_gl", "Non-Color")

    def image_node(image, label):
        node = nodes.new("ShaderNodeTexImage")
        node.name = label
        node.label = label
        node.image = image
        return node

    if diffuse:
        links.new(image_node(diffuse, "Concrete_Wall_Color_2K").outputs["Color"],
                  shader.inputs["Base Color"])
    else:
        shader.inputs["Base Color"].default_value = (0.22, 0.23, 0.22, 1.0)
    if rough:
        links.new(image_node(rough, "Concrete_Wall_Roughness_2K").outputs["Color"],
                  shader.inputs["Roughness"])
    elif arm:
        node = image_node(arm, "Concrete_Wall_ARM_2K")
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Green"], shader.inputs["Roughness"])
    if arm:
        node = image_node(arm, "Concrete_Wall_ARM_Metallic")
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Blue"], shader.inputs["Metallic"])
    if normal:
        node = image_node(normal, "Concrete_Wall_Normal_OpenGL_2K")
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.space = "TANGENT"
        normal_node.inputs["Strength"].default_value = 0.38
        links.new(node.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    material["source_material"] = "Poly Haven Concrete Wall 008 (CC0)"
    material["preview_only"] = True
    return material


def add_preview_wall(collection):
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0.0, 0.018, HEIGHT / 2))
    wall = bpy.context.object
    wall.name = "Preview_Only_Level1_Concrete_Wall"
    wall.rotation_euler.x = math.radians(90)
    wall.dimensions = (2.6, 2.2, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    wall.data.materials.append(make_wall_material())
    move_to_collection(wall, collection)
    wall["preview_only"] = True
    wall["lore_context"] = "Level 1 Halls have bland, discolored walls."
    return wall


def make_studio(collection):
    target = Vector((0.0, -0.07, HEIGHT * 0.53))
    bpy.ops.object.camera_add(location=(0.78, -1.55, 0.93))
    camera = bpy.context.object
    camera.name = "Panel_Studio_Camera"
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 55
    camera.data.dof.use_dof = False
    bpy.context.scene.camera = camera
    move_to_collection(camera, collection)

    def area(name, location, power, size, color):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = color
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
        move_to_collection(light, collection)

    area("Panel_Key_Softbox", (0.05, -0.90, 1.18), 42, 0.9, (1.0, 0.93, 0.84))
    area("Panel_Fill_Softbox", (0.95, -0.45, 0.52), 16, 0.8, (0.82, 0.88, 1.0))
    area("Panel_Rim_Softbox", (-0.7, 0.20, 0.95), 26, 0.75, (1.0, 0.98, 0.92))

    world = bpy.data.worlds.new("Electrical_Panel_Studio_World") if not bpy.data.worlds else bpy.data.worlds[0]
    bpy.context.scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
    background.inputs["Strength"].default_value = 0.10


def blender_box_to_gltf_collider(center, size):
    return {
        "shape": "cuboid",
        "center_m": [float(center[0]), float(center[2]), -float(center[1])],
        "half_extents_m": [
            float(size[0]) / 2,
            float(size[2]) / 2,
            float(size[1]) / 2,
        ],
    }


def blender_object_bounds_to_gltf_collider(obj, padding=0.002):
    # The door assembly includes small hinge caps, leaves, fasteners and a
    # quarter-turn latch. Derive its collider from the actual hinge-local mesh
    # bounds so every physical protrusion remains inside the collider.
    corners = [Vector(corner) for corner in obj.bound_box]
    minimum = [min(point[axis] for point in corners) for axis in range(3)]
    maximum = [max(point[axis] for point in corners) for axis in range(3)]
    center = [(minimum[axis] + maximum[axis]) / 2 for axis in range(3)]
    size = [maximum[axis] - minimum[axis] for axis in range(3)]
    return {
        "shape": "cuboid",
        "center_m": [float(center[0]), float(center[2]), -float(center[1])],
        "half_extents_m": [
            float(size[0]) / 2 + padding,
            float(size[2]) / 2 + padding,
            float(size[1]) / 2 + padding,
        ],
        "mesh_bounds_padding_m": padding,
    }


def build_panel():
    if bpy.app.version < (4, 5, 0):
        raise RuntimeError(f"Blender 4.5+ required; found {bpy.app.version_string}")

    clear_scene()
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    asset_collection = bpy.data.collections.new("Level1_Electrical_Panel_Asset")
    scene.collection.children.link(asset_collection)
    preview_collection = bpy.data.collections.new("Preview_Only_Studio_and_Wall")
    scene.collection.children.link(preview_collection)

    paint = make_material("Aged_Grey_Green_Enamel", (0.095, 0.112, 0.096), 0.24, 0.86)
    interior_metal = make_material("Dull_Galvanized_Internal_Steel", (0.17, 0.185, 0.17), 0.48, 0.76)
    dark_metal = make_material("Dark_Oxidized_Hardware", (0.028, 0.034, 0.031), 0.58, 0.82)
    plastic = make_material("Matte_Breaker_Polymer", (0.022, 0.028, 0.026), 0.0, 0.88)
    toggle = make_material("Grey_Breaker_Toggle_Polymer", (0.19, 0.205, 0.185), 0.0, 0.84)
    red_wire = make_material("Insulated_Wire_Red", (0.22, 0.018, 0.012), 0.0, 0.86)
    blue_wire = make_material("Insulated_Wire_Blue", (0.012, 0.045, 0.11), 0.0, 0.88)
    black_wire = make_material("Insulated_Wire_Black", (0.008, 0.011, 0.010), 0.0, 0.9)
    copper = make_material("Dull_Copper_Terminals", (0.16, 0.075, 0.032), 0.68, 0.72)
    fastener = make_material("Aged_Zinc_Plated_Fasteners", (0.19, 0.205, 0.195), 0.72, 0.68)
    worn_steel = make_material("Exposed_Steel_Edge_Wear", (0.22, 0.235, 0.22), 0.52, 0.78)
    gasket = make_material("Door_Seal_Dark_Rubber", (0.018, 0.022, 0.020), 0.0, 0.92)

    body_parts = []
    half_w = WIDTH / 2
    half_d = DEPTH
    front_y = -DEPTH
    center_y = -DEPTH / 2

    # Main wall-mounted folded-metal cabinet shell. All geometry is modeled
    # explicitly; the Level 1 article does not describe these details.
    body_parts.append(add_box("Cabinet_Back_Plate", (WIDTH, SHEET, HEIGHT),
                              (0.0, -SHEET / 2, HEIGHT / 2), paint, asset_collection))
    body_parts.append(add_box("Cabinet_Left_Side", (SHEET, DEPTH, HEIGHT),
                              (-half_w + SHEET / 2, center_y, HEIGHT / 2), paint, asset_collection))
    body_parts.append(add_box("Cabinet_Right_Side", (SHEET, DEPTH, HEIGHT),
                              (half_w - SHEET / 2, center_y, HEIGHT / 2), paint, asset_collection))
    body_parts.append(add_box("Cabinet_Top", (WIDTH - 2 * SHEET, DEPTH, SHEET),
                              (0.0, center_y, HEIGHT - SHEET / 2), paint, asset_collection))
    body_parts.append(add_box("Cabinet_Bottom", (WIDTH - 2 * SHEET, DEPTH, SHEET),
                              (0.0, center_y, SHEET / 2), paint, asset_collection))

    # Front return flanges and a recessed inner frame create a believable door seat.
    flange_y = front_y + 0.003
    body_parts.append(add_box("Front_Flange_Left", (0.010, 0.006, HEIGHT - 0.018),
                              (-half_w + 0.005, flange_y, HEIGHT / 2), paint, asset_collection))
    body_parts.append(add_box("Front_Flange_Right", (0.010, 0.006, HEIGHT - 0.018),
                              (half_w - 0.005, flange_y, HEIGHT / 2), paint, asset_collection))
    body_parts.append(add_box("Front_Flange_Top", (WIDTH, 0.006, 0.010),
                              (0.0, flange_y, HEIGHT - 0.005), paint, asset_collection))
    body_parts.append(add_box("Front_Flange_Bottom", (WIDTH, 0.006, 0.010),
                              (0.0, flange_y, 0.005), paint, asset_collection))

    # Interior mounting plate, rails and breaker modules are exposed only when
    # the separate door is opened. No text, logos, lights or warning decals.
    body_parts.append(add_box("Internal_Mounting_Plate", (WIDTH - 2 * SHEET, 0.003, HEIGHT - 2 * SHEET),
                              (0.0, -0.013, HEIGHT / 2), interior_metal, asset_collection, 0.0008))
    for index, z in enumerate((0.205, 0.425), start=1):
        body_parts.append(add_box(f"DIN_Rail_{index}", (0.37, 0.010, 0.014),
                                  (0.0, -0.030, z), dark_metal, asset_collection, 0.001))
        for x in (-0.16, 0.16):
            body_parts.append(add_cylinder(f"Rail_Fixing_{index}_{x:+.2f}", 0.0035, 0.004,
                                           (x, -0.037, z), fastener, asset_collection, axis="Y", vertices=16))

    # A larger main breaker and three branch breakers, all unmarked and unlit.
    breaker_specs = [
        ("Main_Breaker", -0.135, 0.090, 0.155, 0.070),
        ("Branch_Breaker_A", 0.005, 0.052, 0.115, 0.048),
        ("Branch_Breaker_B", 0.075, 0.052, 0.115, 0.048),
        ("Branch_Breaker_C", 0.145, 0.052, 0.115, 0.048),
    ]
    for name, x, width, height, depth in breaker_specs:
        z = 0.31 if name == "Main_Breaker" else 0.33
        body_parts.append(add_box(name, (width, depth, height),
                                  (x, -0.061, z), plastic, asset_collection, 0.002))
        toggle_w = 0.025 if name == "Main_Breaker" else 0.017
        toggle_h = 0.043 if name == "Main_Breaker" else 0.030
        body_parts.append(add_box(f"{name}_Toggle", (toggle_w, 0.009, toggle_h),
                                  (x, -0.096, z + 0.004), toggle, asset_collection, 0.002))
        body_parts.append(add_box(f"{name}_Lower_Recess", (width * 0.55, 0.002, 0.010),
                                  (x, -0.096, z - height * 0.30), dark_metal, asset_collection, 0.0005))

    # Terminal blocks and dull copper screw heads.
    for x in (-0.17, -0.10, 0.10, 0.17):
        body_parts.append(add_box(f"Terminal_Block_{x:+.2f}", (0.026, 0.022, 0.026),
                                  (x, -0.047, 0.515), plastic, asset_collection, 0.001))
        body_parts.append(add_cylinder(f"Terminal_Screw_{x:+.2f}", 0.003, 0.003,
                                       (x, -0.060, 0.515), copper, asset_collection, axis="Y", vertices=16))

    # Short insulated wire runs are tucked inside the enclosure, not decorative.
    body_parts.append(add_curve("Red_Conductor_Run",
                                [(-0.17, -0.064, 0.515), (-0.20, -0.075, 0.47),
                                 (-0.20, -0.075, 0.22), (-0.17, -0.064, 0.20)],
                                0.0019, red_wire, asset_collection))
    body_parts.append(add_curve("Blue_Conductor_Run",
                                [(0.17, -0.064, 0.515), (0.19, -0.076, 0.48),
                                 (0.19, -0.076, 0.22), (0.16, -0.064, 0.20)],
                                0.0019, blue_wire, asset_collection))
    body_parts.append(add_curve("Black_Conductor_Run",
                                [(-0.10, -0.064, 0.20), (-0.08, -0.078, 0.17),
                                 (0.08, -0.078, 0.17), (0.10, -0.064, 0.20)],
                                0.0018, black_wire, asset_collection))

    # A lower DIN rail and six compact terminal blocks give the lower half
    # a functional cable-distribution layout instead of leaving it empty.
    body_parts.append(add_box("Lower_DIN_Rail", (0.35, 0.010, 0.012),
                              (0.0, -0.031, 0.135), dark_metal, asset_collection, 0.001))
    lower_terminal_xs = (-0.15, -0.09, -0.03, 0.03, 0.09, 0.15)
    for index, x in enumerate(lower_terminal_xs, start=1):
        body_parts.append(add_box(f"Lower_Terminal_Block_{index}",
                                  (0.034, 0.022, 0.032),
                                  (x, -0.049, 0.135),
                                  plastic, asset_collection, 0.001))
        body_parts.append(add_cylinder(f"Lower_Terminal_Screw_{index}",
                                       0.0028, 0.0025,
                                       (x, -0.061, 0.135),
                                       copper, asset_collection, axis="Y", vertices=16))

    # Three compression glands seat on the cabinet floor.
    for index, x in enumerate((-0.12, 0.0, 0.12), start=1):
        body_parts.append(add_cylinder(f"Bottom_Cable_Gland_Base_{index}",
                                       0.014, 0.007,
                                       (x, -0.070, 0.007),
                                       dark_metal, asset_collection, axis="Z", vertices=24))
        body_parts.append(add_cylinder(f"Bottom_Cable_Gland_Nut_{index}",
                                       0.009, 0.005,
                                       (x, -0.070, 0.013),
                                       fastener, asset_collection, axis="Z", vertices=20))

    # Branch conductors route from breaker outputs to the lower terminal strip
    # and continue to the compression glands; no wires hang loose in the box.
    body_parts.append(add_curve("Red_Branch_Output",
                                [(-0.135, -0.103, 0.235), (-0.135, -0.093, 0.190),
                                 (-0.130, -0.075, 0.158), (-0.150, -0.063, 0.135)],
                                0.0018, red_wire, asset_collection))
    body_parts.append(add_curve("Blue_Branch_Output",
                                [(0.075, -0.103, 0.272), (0.080, -0.092, 0.215),
                                 (0.065, -0.074, 0.165), (0.090, -0.063, 0.135)],
                                0.0018, blue_wire, asset_collection))
    body_parts.append(add_curve("Black_Branch_Output",
                                [(0.145, -0.103, 0.272), (0.155, -0.092, 0.215),
                                 (0.130, -0.074, 0.165), (0.150, -0.063, 0.135)],
                                0.0018, black_wire, asset_collection))
    body_parts.append(add_curve("Red_Cable_Entry_Lead",
                                [(-0.150, -0.063, 0.135), (-0.130, -0.067, 0.090),
                                 (-0.120, -0.070, 0.052), (-0.120, -0.070, 0.018)],
                                0.0020, red_wire, asset_collection))
    body_parts.append(add_curve("Blue_Cable_Entry_Lead",
                                [(0.090, -0.063, 0.135), (0.055, -0.067, 0.090),
                                 (0.020, -0.070, 0.052), (0.000, -0.070, 0.018)],
                                0.0020, blue_wire, asset_collection))
    body_parts.append(add_curve("Black_Cable_Entry_Lead",
                                [(0.150, -0.063, 0.135), (0.140, -0.067, 0.090),
                                 (0.130, -0.070, 0.052), (0.120, -0.070, 0.018)],
                                0.0020, black_wire, asset_collection))

    # Three simple hinges attached to the fixed cabinet body.
    hinge_x = -DOOR_WIDTH / 2
    hinge_y = -DEPTH - 0.006
    hinge_zs = (0.105, HEIGHT / 2, HEIGHT - 0.105)
    for index, z in enumerate(hinge_zs, start=1):
        body_parts.append(add_cylinder(f"Fixed_Hinge_Barrel_{index}", 0.0055, 0.050,
                                       (hinge_x, hinge_y, z), dark_metal, asset_collection, axis="Z"))
        body_parts.append(add_box(f"Fixed_Hinge_Leaf_{index}", (0.020, 0.004, 0.044),
                                  (hinge_x + 0.010, hinge_y + 0.002, z),
                                  fastener, asset_collection, 0.0008))

    body = join_parts(body_parts, "Level1_Electrical_Panel_Cabinet",
                      "Electrical_Panel_Cabinet_Mesh", asset_collection)
    set_origin_world(body, (0.0, 0.0, 0.0))
    body["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    body["canon_use"] = "Possible Halls navigation landmark; article names an electric panel."
    body["design_boundary"] = "Generic industrial enclosure is art direction, not a specified canon model."
    body["outer_dimensions_m"] = [WIDTH, HEIGHT, DEPTH]
    body["material_origin"] = "All cabinet, internal component and wire geometry authored from scratch."

    # The front door is an independent mesh with its origin on the left hinge axis.
    door_parts = []
    door_center_y = -DEPTH - DOOR_THICKNESS / 2
    door_front_y = -DEPTH - DOOR_THICKNESS
    door_parts.append(add_box("Door_Main_Sheet", (DOOR_WIDTH, DOOR_THICKNESS, DOOR_HEIGHT),
                              (0.0, door_center_y, HEIGHT / 2), paint, asset_collection, 0.002))
    door_parts.append(add_box("Door_Back_Reinforcement", (DOOR_WIDTH - 0.025, 0.003, DOOR_HEIGHT - 0.025),
                              (0.0, -DEPTH + 0.0015, HEIGHT / 2), interior_metal, asset_collection, 0.0008))
    # Two low-profile stiffening ribs and a narrow perimeter return make the
    # inside of the door read as folded sheet metal rather than a blank slab.
    for index, z in enumerate((0.19, 0.43), start=1):
        door_parts.append(add_box(f"Door_Inner_Stiffening_Rib_{index}",
                                  (DOOR_WIDTH - 0.055, 0.006, 0.010),
                                  (0.0, -DEPTH + 0.005, z),
                                  dark_metal, asset_collection, 0.0012))
        for x in (-0.17, 0.17):
            door_parts.append(add_cylinder(f"Door_Rib_Fixing_{index}_{x:+.2f}",
                                           0.0025, 0.002,
                                           (x, -DEPTH + 0.001, z),
                                           fastener, asset_collection, axis="Y", vertices=16))
    # A narrow dark seal sits behind the door perimeter. It is mainly visible
    # when the door opens and also makes the closed seam legible.
    gasket_y = -DEPTH + 0.001
    door_parts.append(add_box("Door_Inner_Seal_Top", (DOOR_WIDTH - 0.010, 0.0015, 0.004),
                              (0.0, gasket_y, HEIGHT - 0.018), gasket, asset_collection, 0.0005))
    door_parts.append(add_box("Door_Inner_Seal_Bottom", (DOOR_WIDTH - 0.010, 0.0015, 0.004),
                              (0.0, gasket_y, 0.018), gasket, asset_collection, 0.0005))

    # Hinge leaves follow the door; the fixed barrels remain on the cabinet.
    for index, z in enumerate(hinge_zs, start=1):
        door_parts.append(add_box(f"Door_Hinge_Leaf_{index}", (0.018, 0.003, 0.040),
                                  (hinge_x + 0.008, -DEPTH - 0.004, z),
                                  fastener, asset_collection, 0.0008))
        door_parts.append(add_cylinder(f"Door_Hinge_Pin_Cap_{index}", 0.0032, 0.003,
                                       (hinge_x, hinge_y, z + 0.026),
                                       fastener, asset_collection, axis="Z", vertices=16))

    # Small plain quarter-turn latch; no lettering, brand plate or illuminated state.
    latch_x = DOOR_WIDTH / 2 - 0.025
    door_parts.append(add_cylinder("Quarter_Turn_Latch_Housing", 0.009, 0.006,
                                   (latch_x, door_front_y - 0.003, HEIGHT / 2),
                                   dark_metal, asset_collection, axis="Y"))
    door_parts.append(add_cylinder("Quarter_Turn_Latch_Core", 0.0045, 0.003,
                                   (latch_x, door_front_y - 0.0075, HEIGHT / 2),
                                   fastener, asset_collection, axis="Y", vertices=20))
    door_parts.append(add_box("Latch_Handle", (0.026, 0.004, 0.006),
                              (latch_x, door_front_y - 0.010, HEIGHT / 2 + 0.002),
                              fastener, asset_collection, 0.001))

    # Restrained fasteners and a handful of tiny edge chips on the blank front.
    # The chips are sparse and localized to exposed corners; they are not a
    # repeated grunge pattern or decorative stencil.
    for x in (-DOOR_WIDTH / 2 + 0.018, DOOR_WIDTH / 2 - 0.018):
        for z in (0.022, HEIGHT - 0.022):
            door_parts.append(add_cylinder(f"Door_Fastener_{x:+.3f}_{z:.3f}", 0.0038, 0.0025,
                                           (x, door_front_y - 0.002, z),
                                           fastener, asset_collection, axis="Y", vertices=20))
    edge_chips = [
        (-0.204, 0.105, 0.014, 0.0015),
        (-0.204, 0.474, 0.009, 0.0012),
        (0.205, 0.145, 0.010, 0.0014),
        (0.205, 0.522, 0.013, 0.0013),
        (-0.135, 0.012, 0.011, 0.0012),
        (0.132, HEIGHT - 0.012, 0.009, 0.0011),
    ]
    for index, (x, z, width, height) in enumerate(edge_chips, start=1):
        door_parts.append(add_box(f"Door_Enamel_Chip_{index}",
                                  (width, 0.0007, height),
                                  (x, door_front_y - 0.0012, z),
                                  worn_steel, asset_collection, 0.00015))

    door = join_parts(door_parts, "Level1_Electrical_Panel_Door",
                      "Electrical_Panel_Door_Mesh", asset_collection)
    hinge_pivot = (hinge_x, hinge_y, HEIGHT / 2)
    set_origin_world(door, hinge_pivot)
    door["interaction_role"] = "independently hinged front door"
    door["pivot_axis"] = "local vertical (glTF Y-up)"
    door["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    door["door_dimensions_m"] = [DOOR_WIDTH, DOOR_HEIGHT, DOOR_THICKNESS]
    door["surface_detail_note"] = "Sparse edge wear and inner stiffening ribs are proposed art direction."

    # Preview-only wall: it is not selected for GLB export.
    add_preview_wall(preview_collection)
    make_studio(preview_collection)

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.9
    scene.render.film_transparent = False
    scene.render.filepath = str(CLOSED_PREVIEW)

    for path in (OUTPUT, BLEND_OUTPUT, CLOSED_PREVIEW, OPEN_PREVIEW, COLLIDER_OUTPUT):
        path.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    door.select_set(True)
    bpy.context.view_layer.objects.active = body

    # Closed GLB export has exactly two game nodes: cabinet and hinged door.
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_yup=True,
    )

    # The cabinet and moving door colliders are expressed in glTF Y-up meters.
    # Door bounds are measured from the actual joined mesh in hinge-local space.
    door_collider = blender_object_bounds_to_gltf_collider(door, padding=0.002)
    panel_collider = {
        "schema_version": 1,
        "asset": "level1_electrical_panel",
        "coordinate_system": "glTF Y-up",
        "units": "meters",
        "rapier_dimensions": "half-extents; pass directly to ColliderDesc.cuboid(hx, hy, hz)",
        "cabinet": {
            "node": "Level1_Electrical_Panel_Cabinet",
            "origin": "bottom_center_back",
            "colliders": [
                {
                    "shape": "cuboid",
                    "center_m": [0.0, HEIGHT / 2, (DEPTH + 0.012) / 2],
                    "half_extents_m": [WIDTH / 2, HEIGHT / 2, (DEPTH + 0.012) / 2],
                }
            ],
        },
        "door": {
            "node": "Level1_Electrical_Panel_Door",
            "origin": "left_hinge_axis",
            "colliders": [door_collider],
            "note": "Door collider is local to the door pivot and must rotate with its rigid body.",
            "collision_filter": "Disable contacts between this door and its owning cabinet; retain world contacts.",
        },
    }
    COLLIDER_OUTPUT.write_text(json.dumps(panel_collider, indent=2) + "\n", encoding="utf-8")

    # Closed render.
    door.rotation_euler.z = 0.0
    scene.render.filepath = str(CLOSED_PREVIEW)
    bpy.ops.render.render(write_still=True)

    # Open render: hinge pivot is real geometry origin, not a fake door offset.
    door.rotation_euler.z = math.radians(-105)
    scene.camera.location = (0.45, -2.25, 0.98)
    target = Vector((-0.16, -0.08, HEIGHT * 0.53))
    scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.lens = 40
    scene.render.filepath = str(OPEN_PREVIEW)
    bpy.ops.render.render(write_still=True)

    # Save the editable Blender source in its closed state, with studio staging.
    door.rotation_euler.z = 0.0
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    door.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))

    print(f"Blender: {bpy.app.version_string}")
    print(f"GLB: {OUTPUT}")
    print(f"Editable Blender source: {BLEND_OUTPUT}")
    print(f"Closed preview: {CLOSED_PREVIEW}")
    print(f"Open preview: {OPEN_PREVIEW}")
    print(f"Collider sidecar: {COLLIDER_OUTPUT}")
    print(f"Panel outer dimensions: {WIDTH:.3f} x {HEIGHT:.3f} x {DEPTH:.3f} m")
    print(f"Cabinet triangle count: {sum(len(poly.vertices) - 2 for poly in body.data.polygons)}")
    print(f"Door triangle count: {sum(len(poly.vertices) - 2 for poly in door.data.polygons)}")


if __name__ == "__main__":
    build_panel()
