"""Build a scratch-authored Level 1 retail-backroom metal shelving rack.

Lore boundary:
  The Level 1 Wikidot describes a large Gild-sector corridor lined with metal
  shelves resembling the back rooms of a retail store, stocked with crates.
  It does not prescribe a rack design, measurements, shelf count, paint color
  or manufacturing method. Those choices below are art direction, not canon.

Run from the repository root:
  blender --background --python tools/blender/create_level1_metal_storage_shelf.py

Optional environment variables:
  SHELF_OUTPUT=artifacts/shelf/level1_metal_backroom_shelf.glb
  SHELF_BLEND_OUTPUT=artifacts/shelf/level1_metal_backroom_shelf.blend
  SHELF_PREVIEW_OUTPUT=artifacts/shelf/level1_metal_backroom_shelf_preview.png
  SHELF_EMPTY_PREVIEW_OUTPUT=artifacts/shelf/level1_metal_backroom_shelf_empty.png
  SHELF_COLLIDER_OUTPUT=artifacts/shelf/level1_metal_backroom_shelf_colliders.json
  SHELF_CRATE_GLB=public/assets/level-1/generated/featureless-crate/level1_featureless_crate.glb
  SHELF_FLOOR_TEXTURE_DIR=public/assets/level-1/concrete_floor_worn_001
  SHELF_WALL_TEXTURE_DIR=public/assets/level-1/concrete_wall_008

Requires Blender 4.5 LTS+ and the bundled glTF 2.0 importer/exporter.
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
    "SHELF_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_metal_backroom_shelf.glb",
))
BLEND_OUTPUT = Path(os.environ.get(
    "SHELF_BLEND_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_metal_backroom_shelf.blend",
))
PREVIEW_OUTPUT = Path(os.environ.get(
    "SHELF_PREVIEW_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_metal_backroom_shelf_preview.png",
))
EMPTY_PREVIEW_OUTPUT = Path(os.environ.get(
    "SHELF_EMPTY_PREVIEW_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_metal_backroom_shelf_empty.png",
))
COLLIDER_OUTPUT = Path(os.environ.get(
    "SHELF_COLLIDER_OUTPUT",
    ROOT / "public/assets/level-1/generated/level1_metal_backroom_shelf_colliders.json",
))
CRATE_GLB = Path(os.environ.get(
    "SHELF_CRATE_GLB",
    ROOT / "public/assets/level-1/generated/featureless-crate/level1_featureless_crate.glb",
))
FLOOR_TEXTURE_DIR = Path(os.environ.get(
    "SHELF_FLOOR_TEXTURE_DIR",
    ROOT / "public/assets/level-1/concrete_floor_worn_001",
))
WALL_TEXTURE_DIR = Path(os.environ.get(
    "SHELF_WALL_TEXTURE_DIR",
    ROOT / "public/assets/level-1/concrete_wall_008",
))

# Proposed dimensions for a plain retail-backroom storage rack.
# The source article does not define these values.
RACK_WIDTH = 1.40
RACK_DEPTH = 0.60
RACK_HEIGHT = 2.10
POST = 0.040
POST_SKIN = 0.003
SHELF_THICKNESS = 0.012
LIP_HEIGHT = 0.018
LIP_THICKNESS = 0.002
SHELF_LEVELS = (0.12, 0.72, 1.32, 1.92)
BEVEL = 0.0012
EPSILON = 1e-6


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


def make_metal_material(name, color, metallic, roughness):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    material["authoring_note"] = (
        "Muted, powder-coated industrial steel. No decorative chrome or "
        "modern showroom finish is intended."
    )
    return material


def add_box(name, dimensions, location, material, collection, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)

    if bevel > 0:
        modifier = obj.modifiers.new("Manufactured_edge_radius", "BEVEL")
        modifier.width = min(bevel, min(dimensions) * 0.12)
        modifier.segments = 2
        modifier.limit_method = "ANGLE"
        modifier.angle_limit = math.radians(30)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)

    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    move_to_collection(obj, collection)
    return obj


def add_hex_bolt(name, location, material, collection):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=6,
        radius=0.0048,
        depth=0.006,
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler.x = math.radians(90)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    move_to_collection(obj, collection)
    return obj


def add_diagonal_strap(name, start, end, thickness, material, collection):
    start_vec = Vector(start)
    end_vec = Vector(end)
    direction = end_vec - start_vec
    length = direction.length
    midpoint = (start_vec + end_vec) * 0.5

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=midpoint)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (thickness, thickness, length)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    obj.data.materials.append(material)

    bevel = obj.modifiers.new("Strap_edge_break", "BEVEL")
    bevel.width = min(0.0007, thickness * 0.15)
    bevel.segments = 2
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bevel.name)

    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    move_to_collection(obj, collection)
    return obj


def join_by_material(objects, collection):
    groups = {}
    for obj in objects:
        material_name = obj.data.materials[0].name if obj.data.materials else "Unassigned"
        groups.setdefault(material_name, []).append(obj)

    joined = []
    for material_name, parts in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for obj in parts:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        merged = bpy.context.object
        merged.name = f"Shelf_{material_name.replace(' ', '_')}"
        merged.data.name = f"{merged.name}_Mesh"

        # Set every exported mesh origin to the rack's bottom-center origin.
        bpy.context.scene.cursor.location = (0.0, 0.0, 0.0)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        move_to_collection(merged, collection)
        joined.append(merged)
    return joined


def find_map(directory: Path, suffix: str):
    if not directory.is_dir():
        return None
    candidates = sorted(directory.glob(f"*_{suffix}_2k.jpg"))
    return candidates[0] if candidates else None


def image_node(nodes, links, image, name):
    node = nodes.new("ShaderNodeTexImage")
    node.name = name
    node.label = name
    node.image = image
    node.interpolation = "Linear"
    return node


def make_preview_concrete_material(name, directory: Path, fallback_color):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*fallback_color, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*fallback_color, 1.0)
    shader.inputs["Roughness"].default_value = 0.88

    diffuse = find_map(directory, "diff")
    rough = find_map(directory, "rough")
    normal = find_map(directory, "nor_gl")
    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (5.0, 5.0, 1.0)
    links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    if diffuse:
        image = bpy.data.images.load(str(diffuse), check_existing=True)
        image.colorspace_settings.name = "sRGB"
        image.pack()
        node = image_node(nodes, links, image, f"{name}_Color")
        links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        links.new(node.outputs["Color"], shader.inputs["Base Color"])
    if rough:
        image = bpy.data.images.load(str(rough), check_existing=True)
        image.colorspace_settings.name = "Non-Color"
        image.pack()
        node = image_node(nodes, links, image, f"{name}_Roughness")
        links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        links.new(node.outputs["Color"], shader.inputs["Roughness"])
    if normal:
        image = bpy.data.images.load(str(normal), check_existing=True)
        image.colorspace_settings.name = "Non-Color"
        image.pack()
        node = image_node(nodes, links, image, f"{name}_Normal")
        links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        normal_node = nodes.new("ShaderNodeNormalMap")
        normal_node.inputs["Strength"].default_value = 0.55
        links.new(node.outputs["Color"], normal_node.inputs["Color"])
        links.new(normal_node.outputs["Normal"], shader.inputs["Normal"])

    material["preview_only"] = True
    return material


def create_rack(collection):
    frame_mat = make_metal_material(
        "Shelf_Powder_Coated_Steel",
        (0.035, 0.045, 0.050),
        metallic=0.035,
        roughness=0.90,
    )
    pan_mat = make_metal_material(
        "Shelf_Galvanized_Deck_Sheet",
        (0.085, 0.095, 0.100),
        metallic=0.16,
        roughness=0.88,
    )
    hardware_mat = make_metal_material(
        "Shelf_Dark_Fasteners",
        (0.018, 0.022, 0.025),
        metallic=0.34,
        roughness=0.86,
    )
    slot_mat = make_metal_material(
        "Shelf_Upright_Slot_Recesses",
        (0.006, 0.009, 0.011),
        metallic=0.02,
        roughness=0.96,
    )
    wear_mat = make_metal_material(
        "Shelf_Localized_Bare_Steel_Scuffs",
        (0.15, 0.16, 0.15),
        metallic=0.28,
        roughness=0.80,
    )

    parts = []
    x_positions = (
        -(RACK_WIDTH / 2 - POST / 2),
        +(RACK_WIDTH / 2 - POST / 2),
    )
    y_positions = (
        -(RACK_DEPTH / 2 - POST / 2),
        +(RACK_DEPTH / 2 - POST / 2),
    )

    # Each upright is a formed steel C-channel: a continuous outward web and
    # two inward returns. The dark narrow marks are recessed slot interiors,
    # not logos or printed decorations.
    for x_index, x in enumerate(x_positions):
        for y_index, y in enumerate(y_positions):
            outward = -1 if y_index == 0 else 1
            web_y = y + outward * (POST / 2 - POST_SKIN / 2)
            parts.append(add_box(
                f"Upright_{x_index}_{y_index}_Web",
                (POST, POST_SKIN, RACK_HEIGHT),
                (x, web_y, RACK_HEIGHT / 2),
                frame_mat, collection, bevel=0.0008,
            ))
            return_depth = POST - POST_SKIN
            for side in (-1, 1):
                parts.append(add_box(
                    f"Upright_{x_index}_{y_index}_Return_{side}",
                    (POST_SKIN, return_depth, RACK_HEIGHT),
                    (x + side * (POST / 2 - POST_SKIN / 2), y - outward * POST_SKIN / 2, RACK_HEIGHT / 2),
                    frame_mat, collection, bevel=0.0006,
                ))

            # Recessed modular slots at a regular pitch along the exposed web.
            # A narrow dark inset face sits just proud of the exposed web
            # so it remains visible in the render; it is not a printed marking.
            slot_y = web_y + outward * (POST_SKIN / 2 + 0.00012)
            for slot_index in range(27):
                slot_z = 0.14 + slot_index * 0.070
                if slot_z > RACK_HEIGHT - 0.08:
                    continue
                parts.append(add_box(
                    f"Upright_{x_index}_{y_index}_Slot_{slot_index:02d}",
                    (0.008, 0.00024, 0.0045),
                    (x, slot_y, slot_z),
                    slot_mat, collection,
                    bevel=0.00005,
                ))

    # Each tier uses front/back support beams, short side beams, two underside
    # stiffeners and a folded sheet-metal tray with a low retaining lip.
    inside_width = RACK_WIDTH - 2 * POST - 0.004
    inside_depth = RACK_DEPTH - 2 * POST - 0.004
    rail_length = RACK_WIDTH - POST + 0.002
    side_rail_length = RACK_DEPTH - POST + 0.002

    for tier, level in enumerate(SHELF_LEVELS):
        rail_z = level - SHELF_THICKNESS - 0.032 / 2
        front_y = -(RACK_DEPTH / 2 - POST / 2)
        rear_y = +(RACK_DEPTH / 2 - POST / 2)

        for side_name, y in (("Front", front_y), ("Rear", rear_y)):
            parts.append(add_box(
                f"Tier_{tier}_{side_name}_Support_Beam",
                (rail_length, 0.032, 0.032),
                (0, y, rail_z),
                frame_mat, collection, bevel=0.001,
            ))

        for side_name, x in (("Left", -RACK_WIDTH / 2 + POST / 2),
                             ("Right", RACK_WIDTH / 2 - POST / 2)):
            parts.append(add_box(
                f"Tier_{tier}_{side_name}_Support_Beam",
                (0.032, side_rail_length, 0.032),
                (x, 0, rail_z),
                frame_mat, collection, bevel=0.001,
            ))

        # Deck plate; all folded edges stay inside the upright footprint.
        plate_z = level - SHELF_THICKNESS / 2
        parts.append(add_box(
            f"Tier_{tier}_Deck_Plate",
            (inside_width, inside_depth, SHELF_THICKNESS),
            (0, 0, plate_z),
            pan_mat, collection, bevel=0.0007,
        ))

        # Front and rear upturned lips.
        parts.append(add_box(
            f"Tier_{tier}_Front_Retaining_Lip",
            (inside_width, LIP_THICKNESS, LIP_HEIGHT),
            (0, -inside_depth / 2 + LIP_THICKNESS / 2, level + LIP_HEIGHT / 2),
            pan_mat, collection, bevel=0.0005,
        ))
        parts.append(add_box(
            f"Tier_{tier}_Rear_Retaining_Lip",
            (inside_width, LIP_THICKNESS, LIP_HEIGHT),
            (0, inside_depth / 2 - LIP_THICKNESS / 2, level + LIP_HEIGHT / 2),
            pan_mat, collection, bevel=0.0005,
        ))
        # Side lips stop short of the front/rear lips, forming clean corners.
        for side_name, x in (("Left", -inside_width / 2 + LIP_THICKNESS / 2),
                             ("Right", inside_width / 2 - LIP_THICKNESS / 2)):
            parts.append(add_box(
                f"Tier_{tier}_{side_name}_Retaining_Lip",
                (LIP_THICKNESS, inside_depth - 2 * LIP_THICKNESS, LIP_HEIGHT),
                (x, 0, level + LIP_HEIGHT / 2),
                pan_mat, collection, bevel=0.0005,
            ))

        # Underside hat-channel approximations keep the thin pans from reading
        # as unsupported paper-thin plates.
        for rib_index, x in enumerate((-0.36, 0.36)):
            parts.append(add_box(
                f"Tier_{tier}_Underside_Rib_{rib_index}",
                (0.016, inside_depth - 0.04, 0.018),
                (x, 0, level - SHELF_THICKNESS - 0.009),
                frame_mat, collection, bevel=0.0005,
            ))

        # Small hex fasteners at the beam-to-upright connections. They are
        # flush to the outer faces and stay inside the declared rack bounds.
        for x in x_positions:
            for outward in (-1, 1):
                y = outward * (RACK_DEPTH / 2 - 0.003)
                parts.append(add_hex_bolt(
                    f"Tier_{tier}_Bolt_{x}_{outward}",
                    (x, y, rail_z),
                    hardware_mat, collection,
                ))

    # A restrained rear X-brace stabilizes the frame; it remains behind the
    # crate loading face and is intentionally thinner than the uprights.
    brace_y = RACK_DEPTH / 2 - POST / 2
    parts.append(add_diagonal_strap(
        "Rear_X_Brace_A",
        (-inside_width / 2, brace_y, 0.08),
        (inside_width / 2, brace_y, RACK_HEIGHT - 0.08),
        0.012, frame_mat, collection,
    ))
    parts.append(add_diagonal_strap(
        "Rear_X_Brace_B",
        (inside_width / 2, brace_y - 0.002, 0.08),
        (-inside_width / 2, brace_y - 0.002, RACK_HEIGHT - 0.08),
        0.012, frame_mat, collection,
    ))

    # A few narrow, localized abrasions break up the clean coating at
    # common handling/contact height. These are sparse art-direction details,
    # not a blanket grunge pass or a canon-specific damage pattern.
    front_surface_y = -RACK_DEPTH / 2 - 0.00015
    for upright_index, x in enumerate(x_positions):
        scuff_specs = (
            (-0.010, 0.34, 0.010, 0.0018),
            (0.008, 0.92, 0.008, 0.0012),
            (-0.006, 1.54, 0.009, 0.0014),
        )
        for scuff_index, (offset_x, z, width, height) in enumerate(scuff_specs):
            parts.append(add_box(
                f"Front_Upright_{upright_index}_Localized_Scuff_{scuff_index}",
                (width, 0.00030, height),
                (x + offset_x, front_surface_y, z),
                wear_mat, collection,
                bevel=0.00008,
            ))

    # A few scuffs on the front edge of the lower two deck pans are visible
    # when crates are removed; they remain small and non-decorative.
    for tier, level in enumerate(SHELF_LEVELS[:2]):
        for side in (-1, 1):
            parts.append(add_box(
                f"Tier_{tier}_Front_Lip_Scuff_{side}",
                (0.014, 0.00030, 0.0010),
                (side * 0.43, -inside_depth / 2 - 0.00015, level + 0.008),
                wear_mat, collection,
                bevel=0.00005,
            ))

    # Small top tie bars keep the four posts visually tied together.
    for side_name, y in (("Front", front_y), ("Rear", rear_y)):
        parts.append(add_box(
            f"Top_{side_name}_Tie",
            (rail_length, 0.028, 0.028),
            (0, y, RACK_HEIGHT - 0.02),
            frame_mat, collection, bevel=0.0008,
        ))

    merged = join_by_material(parts, collection)
    return merged, {
        "frame_material": frame_mat,
        "deck_material": pan_mat,
        "hardware_material": hardware_mat,
        "slot_material": slot_mat,
        "inside_width": inside_width,
        "inside_depth": inside_depth,
    }


def build_collider_sidecar(path: Path):
    inside_width = RACK_WIDTH - 2 * POST - 0.004
    inside_depth = RACK_DEPTH - 2 * POST - 0.004
    post_x = RACK_WIDTH / 2 - POST / 2
    post_y = RACK_DEPTH / 2 - POST / 2
    colliders = []

    # Blender Z-up -> glTF Y-up mapping used by the exporter:
    # (x, y, z) -> (x, z, -y), and half-extents are reordered likewise.
    for x_name, x in (("Left", -post_x), ("Right", post_x)):
        for y_name, y in (("Front", -post_y), ("Rear", post_y)):
            colliders.append({
                "name": f"upright_{y_name.lower()}_{x_name.lower()}",
                "shape": "cuboid",
                "center_m": [x, RACK_HEIGHT / 2, -y],
                "half_extents_m": [POST / 2, RACK_HEIGHT / 2, POST / 2],
            })

    for tier, level in enumerate(SHELF_LEVELS, start=1):
        colliders.append({
            "name": f"shelf_deck_{tier}",
            "shape": "cuboid",
            "center_m": [0.0, level - SHELF_THICKNESS / 2, 0.0],
            "half_extents_m": [
                inside_width / 2,
                SHELF_THICKNESS / 2,
                inside_depth / 2,
            ],
        })

    sidecar = {
        "schema_version": 1,
        "asset": "level1_metal_backroom_shelf",
        "coordinate_system": "glTF Y-up",
        "units": "meters",
        "body_type": "static",
        "rapier_dimensions": "half-extents; pass directly to ColliderDesc.cuboid(hx, hy, hz)",
        "collision_policy": (
            "Four upright cuboids and four deck cuboids. Rails, retaining lips, "
            "fasteners and rear brace are visual/static structure details; "
            "the deck cuboids provide the load-bearing shelf collision surfaces."
        ),
        "colliders": colliders,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")


def add_camera_and_lights(scene, collection):
    bpy.ops.object.camera_add(location=(2.75, -4.4, 2.35))
    camera = bpy.context.object
    camera.name = "Shelf_Inspection_Camera"
    direction = Vector((0.0, 0.0, 1.02)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 58
    scene.camera = camera
    move_to_collection(camera, collection)

    lights = [
        ("Shelf_Key_Area", (1.1, -2.2, 3.45), 540, 2.6),
        ("Shelf_Fill_Area", (-2.4, -1.2, 2.35), 270, 2.2),
        ("Shelf_Rim_Area", (0.4, 2.0, 3.1), 400, 2.0),
    ]
    for name, location, power, size in lights:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        direction = Vector((0, 0, 1.0)) - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        move_to_collection(light, collection)


def add_preview_context(preview_collection):
    floor_mat = make_preview_concrete_material(
        "Preview_Concrete_Floor",
        FLOOR_TEXTURE_DIR,
        (0.28, 0.28, 0.26),
    )
    wall_mat = make_preview_concrete_material(
        "Preview_Concrete_Wall",
        WALL_TEXTURE_DIR,
        (0.40, 0.39, 0.36),
    )

    add_box(
        "Preview_Floor",
        (8.0, 8.0, 0.12),
        (0, 0, -0.06),
        floor_mat, preview_collection,
    )
    add_box(
        "Preview_Wall",
        (8.0, 0.14, 3.6),
        (0, 0.78, 1.72),
        wall_mat, preview_collection,
    )


def import_crate_preview(preview_collection):
    if not CRATE_GLB.is_file():
        raise FileNotFoundError(f"Required scratch-authored crate GLB is missing: {CRATE_GLB}")

    # Import one real crate, then make linked-mesh instances for the shelf
    # composition. These are preview-only and excluded from the shelf GLB.
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=str(CRATE_GLB))
        source_parts = [obj for obj in bpy.data.objects if obj not in before]
    except Exception as error:
        print(f"WARNING: could not import crate GLB for preview ({error}); using a dimension-matched preview proxy.")
        source_parts = []

    if not source_parts:
        proxy_material = make_metal_material(
            "Preview_Only_Crate_Wood",
            (0.30, 0.20, 0.12),
            metallic=0.0,
            roughness=0.78,
        )
        source_parts = []
        for tier_index in (0, 1):
            for crate_index, center_x in enumerate((-0.31, 0.31)):
                level = SHELF_LEVELS[tier_index]
                proxy = add_box(
                    f"Preview_Crate_Proxy_{tier_index}_{crate_index}",
                    (0.60, 0.45, 0.40),
                    (center_x, 0.0, level + 0.20),
                    proxy_material,
                    preview_collection,
                    bevel=0.001,
                )
                source_parts.append(proxy)
        return source_parts

    for obj in source_parts:
        move_to_collection(obj, preview_collection)

    def clone_crate(parts, offset_x, offset_z):
        clones = []
        for source in parts:
            clone = source.copy()
            clone.data = source.data
            preview_collection.objects.link(clone)
            clone.location += Vector((offset_x, 0.0, offset_z))
            clones.append(clone)
        return clones

    # Two crates fit side-by-side on the lowest two tiers. The second tier is
    # populated to show that the rack's proposed shelf spacing fits the crate.
    base_x = -0.31
    base_z = SHELF_LEVELS[0]
    for obj in source_parts:
        obj.location += Vector((base_x, 0.0, base_z))
    right_crate = clone_crate(source_parts, 0.62, 0.0)
    clone_crate(source_parts, 0.0, SHELF_LEVELS[1] - base_z)
    clone_crate(right_crate, 0.0, SHELF_LEVELS[1] - base_z)

    return source_parts


def render_previews(scene, rack_objects, preview_collection):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.world.color = (0.12, 0.12, 0.12)

    add_camera_and_lights(scene, preview_collection)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in rack_objects:
        obj.select_set(False)

    # With crates visible.
    for obj in preview_collection.objects:
        obj.hide_render = False
    scene.render.filepath = str(PREVIEW_OUTPUT)
    PREVIEW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)

    # Empty rack inspection view, with the same lights and camera.
    for obj in preview_collection.objects:
        if (obj.name.startswith("Crate_") or obj.name.startswith("Level1_")
                or obj.name.startswith("Preview_Crate_")):
            obj.hide_render = True
    scene.render.filepath = str(EMPTY_PREVIEW_OUTPUT)
    EMPTY_PREVIEW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    for obj in preview_collection.objects:
        obj.hide_render = False


def build():
    clear_scene()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    rack_collection = bpy.data.collections.new("Level1_Metal_Backroom_Shelf")
    bpy.context.scene.collection.children.link(rack_collection)
    preview_collection = bpy.data.collections.new("Preview_Only_Wall_Floor_Crates_Lights")
    bpy.context.scene.collection.children.link(preview_collection)

    rack_objects, details = create_rack(rack_collection)
    rack_root = rack_objects[0]
    rack_root["lore_reference"] = "https://backrooms-wiki.wikidot.com/level-1"
    rack_root["canon_observation"] = (
        "Gild-sector narrative: a large corridor lined with metal shelves "
        "like retail-store back rooms, stocked with wooden crates."
    )
    rack_root["art_direction_dimensions_m"] = [RACK_WIDTH, RACK_HEIGHT, RACK_DEPTH]
    rack_root["shelf_levels_m"] = list(SHELF_LEVELS)
    rack_root["crate_compatibility"] = "Designed around the repository's 0.60 x 0.45 x 0.40 m crate candidate."
    rack_root["design_boundary"] = (
        "The source does not define shelf dimensions, uprights, shelf count, "
        "paint color or fabrication method."
    )

    build_collider_sidecar(COLLIDER_OUTPUT)
    add_preview_context(preview_collection)
    import_crate_preview(preview_collection)
    render_previews(bpy.context.scene, rack_objects, preview_collection)

    # Export only the scratch-authored rack; floor, wall, camera, lights and
    # imported wooden crates are preview context and are not part of this GLB.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in rack_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rack_root

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    BLEND_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
        export_yup=True,
    )

    print(f"Saved editable Blender source: {BLEND_OUTPUT}")
    print(f"Exported scratch-authored shelf GLB: {OUTPUT}")
    print(f"Rapier collider sidecar: {COLLIDER_OUTPUT}")
    print(f"Proposed dimensions (m): {RACK_WIDTH:.3f} x {RACK_HEIGHT:.3f} x {RACK_DEPTH:.3f}")
    print(f"Shelf deck levels (m): {list(SHELF_LEVELS)}")
    print("Preview-only crates, concrete wall and floor are excluded from the GLB.")
    print("No shelf placement, spawning, crate lifecycle or runtime interaction is implemented.")


if __name__ == "__main__":
    build()
