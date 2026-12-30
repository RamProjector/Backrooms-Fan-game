#!/usr/bin/env python3
"""Build an original, lore-constrained Level 1 Aquila Sector ceiling pipework module.

This is a static environmental asset candidate. It does not implement a leak
simulation, water particles, level placement, or gameplay interaction.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(os.environ.get("PIPEWORK_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework.glb"))
BLEND_OUTPUT = Path(os.environ.get("PIPEWORK_BLEND_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework.blend"))
PREVIEW_OUTPUT = Path(os.environ.get("PIPEWORK_PREVIEW_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework_preview.png"))
DETAIL_PREVIEW_OUTPUT = Path(os.environ.get("PIPEWORK_DETAIL_PREVIEW_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework_detail.png"))
COLLIDER_OUTPUT = Path(os.environ.get("PIPEWORK_COLLIDER_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework_colliders.json"))
METADATA_OUTPUT = Path(os.environ.get("PIPEWORK_METADATA_OUTPUT", ROOT / "artifacts" / "level1_aquila_ceiling_pipework_metadata.json"))

ASSET_COLLECTION_NAME = "GameAsset_Level1_Aquila_CeilingPipework"
PREVIEW_COLLECTION_NAME = "PreviewOnly_NotExported"


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.name != bpy.context.scene.collection.name:
            bpy.data.collections.remove(collection)


def make_collection(name: str):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def set_active_collection(collection) -> None:
    layer_collection = bpy.context.view_layer.layer_collection
    target = None

    def walk(node):
        nonlocal target
        if node.collection == collection:
            target = node
            return
        for child in node.children:
            walk(child)

    walk(layer_collection)
    if target is not None:
        bpy.context.view_layer.active_layer_collection = target


def principled_material(name: str, color, metallic: float, roughness: float, micro_bump: float = 0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if micro_bump > 0:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 155.0
        noise.inputs["Detail"].default_value = 2.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.13
        bump.inputs["Distance"].default_value = micro_bump
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def link_asset(obj):
    target = bpy.data.collections[ASSET_COLLECTION_NAME]
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    target.objects.link(obj)
    return obj


def link_preview(obj):
    target = bpy.data.collections[PREVIEW_COLLECTION_NAME]
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    target.objects.link(obj)
    return obj


def assign_material(obj, material) -> None:
    if obj.type == "MESH":
        obj.data.materials.clear()
        obj.data.materials.append(material)


def add_cylinder_between(name: str, start, end, radius: float, material, vertices: int = 48):
    start_v = Vector(start)
    end_v = Vector(end)
    delta = end_v - start_v
    if delta.length <= 1e-6:
        raise ValueError(f"Cannot create zero-length cylinder: {name}")
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=delta.length,
        end_fill_type="NGON",
        location=(start_v + end_v) * 0.5,
    )
    obj = link_asset(bpy.context.object)
    obj.name = name
    obj.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    assign_material(obj, material)
    bevel = obj.modifiers.new("Small manufactured edge radii", "BEVEL")
    bevel.width = min(radius * 0.10, 0.0018)
    bevel.segments = 2
    obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def add_box(name: str, location, dimensions, material, bevel_width: float = 0.002):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = link_asset(bpy.context.object)
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_material(obj, material)
    if bevel_width > 0:
        bevel = obj.modifiers.new("Pressed and deburred edges", "BEVEL")
        bevel.width = bevel_width
        bevel.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return obj


def add_torus(name: str, location, major_radius: float, minor_radius: float, material, axis="X"):
    rotation = (0.0, math.pi / 2.0, 0.0) if axis == "X" else (0.0, 0.0, 0.0)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48,
        minor_segments=12,
        location=location,
        rotation=rotation,
        major_radius=major_radius,
        minor_radius=minor_radius,
    )
    obj = link_asset(bpy.context.object)
    obj.name = name
    assign_material(obj, material)
    return obj


def add_curve_pipe(name: str, points, radius: float, material):
    curve = bpy.data.curves.new(name + " geometry", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 24
    curve.bevel_depth = radius
    curve.bevel_resolution = 8
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coordinate in zip(spline.bezier_points, points):
        point.co = Vector(coordinate)
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj = link_asset(obj)
    obj.data.materials.append(material)
    return obj


def add_area_light(name: str, location, target, energy: float, size: float):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = link_preview(bpy.context.object)
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector(target) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light


def add_preview_camera(name: str, location, target, ortho_scale: float):
    bpy.ops.object.camera_add(location=location)
    camera = link_preview(bpy.context.object)
    camera.name = name
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = ortho_scale
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat("-Z", "Y").to_euler()
    return camera


def to_gltf_y_up(point):
    """Convert Blender Z-up coordinates to glTF Y-up coordinates."""
    x, y, z = point
    return [round(float(x), 6), round(float(z), 6), round(float(-y), 6)]


def merge_asset_meshes_by_material() -> None:
    """Bake curves/modifiers and merge static geometry by material to limit draw calls."""
    collection = bpy.data.collections[ASSET_COLLECTION_NAME]
    meshes = [obj for obj in collection.objects if obj.type == "MESH"]
    curves = [obj for obj in collection.objects if obj.type == "CURVE"]
    for obj in curves:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
    meshes = [obj for obj in collection.objects if obj.type == "MESH"]
    buckets = {}
    for obj in meshes:
        material_name = obj.data.materials[0].name if obj.data.materials else "Unassigned"
        buckets.setdefault(material_name, []).append(obj)
    for material_name, objects in buckets.items():
        if len(objects) == 1:
            objects[0].name = "Pipework_" + material_name.replace(" ", "_")
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        active = objects[0]
        bpy.context.view_layer.objects.active = active
        bpy.ops.object.join()
        active.name = "Pipework_" + material_name.replace(" ", "_")
        if active.data.materials:
            active.data.materials[0] = bpy.data.materials.get(material_name)


def build_asset():
    steel = principled_material("Aquila | aged galvanized steel", (0.31, 0.34, 0.34), 0.72, 0.48, 0.00045)
    painted = principled_material("Aquila | muted service-pipe enamel", (0.19, 0.23, 0.21), 0.48, 0.57, 0.0005)
    dark = principled_material("Aquila | darkened fittings", (0.095, 0.105, 0.105), 0.68, 0.52, 0.00035)
    brass = principled_material("Aquila | aged brass fasteners", (0.28, 0.22, 0.12), 0.78, 0.43, 0.0002)

    # Two modest-diameter service runs. The small offset is art direction, not canon.
    y_primary, z_primary, r_primary = -0.19, 0.005, 0.026
    y_secondary, z_secondary, r_secondary = 0.19, -0.075, 0.018
    add_curve_pipe(
        "Primary galvanized service pipe with return elbow",
        [(-1.62, y_primary, z_primary), (1.20, y_primary, z_primary), (1.39, y_primary, -0.16), (1.39, y_primary, -0.39)],
        r_primary,
        steel,
    )
    add_curve_pipe(
        "Secondary painted service pipe with drop",
        [(-1.60, y_secondary, z_secondary), (1.13, y_secondary, z_secondary), (1.31, y_secondary, -0.22), (1.31, y_secondary, -0.36)],
        r_secondary,
        painted,
    )

    # Rolled couplings, unions and end caps along the straight sections.
    for index, x in enumerate((-1.18, -0.12, 0.92), start=1):
        add_torus(f"Primary pipe union bead {index}", (x, y_primary, z_primary), r_primary + 0.0032, 0.003, dark)
        add_cylinder_between(
            f"Primary union sleeve {index}",
            (x - 0.032, y_primary, z_primary),
            (x + 0.032, y_primary, z_primary),
            r_primary + 0.0015,
            steel,
        )
        add_torus(f"Secondary pipe coupling bead {index}", (x + 0.08, y_secondary, z_secondary), r_secondary + 0.0025, 0.0025, dark)
        add_cylinder_between(
            f"Secondary union sleeve {index}",
            (x + 0.05, y_secondary, z_secondary),
            (x + 0.11, y_secondary, z_secondary),
            r_secondary + 0.0012,
            painted,
        )

    # A restrained flanged connection and fasteners on the primary line.
    flange_x = -1.48
    add_cylinder_between(
        "Primary line shallow flange",
        (flange_x - 0.009, y_primary, z_primary),
        (flange_x + 0.009, y_primary, z_primary),
        0.044,
        dark,
    )
    for bolt_index in range(6):
        angle = (2.0 * math.pi * bolt_index) / 6.0
        bolt_y = y_primary + math.cos(angle) * 0.033
        bolt_z = z_primary + math.sin(angle) * 0.033
        add_cylinder_between(
            f"Primary flange hex-head fastener {bolt_index + 1}",
            (flange_x - 0.012, bolt_y, bolt_z),
            (flange_x + 0.012, bolt_y, bolt_z),
            0.0042,
            brass,
            vertices=6,
        )

    # A single small downward-facing take-off marks a possible leak location.
    # The runtime may later attach a water emitter to the named empty anchor.
    leak_x = 0.43
    add_torus("Leak take-off saddle collar", (leak_x, y_primary, z_primary - 0.021), 0.030, 0.0032, dark, axis="X")
    add_cylinder_between(
        "Leak take-off neck",
        (leak_x, y_primary, z_primary - 0.025),
        (leak_x, y_primary, z_primary - 0.13),
        0.012,
        steel,
    )
    add_torus("Leak nipple threaded shoulder", (leak_x, y_primary, z_primary - 0.12), 0.015, 0.0025, brass, axis="Z")
    add_cylinder_between(
        "Leak nipple open-end collar",
        (leak_x, y_primary, z_primary - 0.13),
        (leak_x, y_primary, z_primary - 0.155),
        0.014,
        dark,
    )
    anchor = bpy.data.objects.new("LeakAnchor_Aquila_01", None)
    bpy.context.scene.collection.objects.link(anchor)
    link_asset(anchor)
    anchor.empty_display_type = "SPHERE"
    anchor.empty_display_size = 0.025
    anchor.location = (leak_x, y_primary, z_primary - 0.16)
    anchor["interaction_role"] = "water_leak_emitter_anchor"
    anchor["activation"] = "runtime-controlled; disabled by default"
    anchor["lore_scope"] = "Aquila Sector ceiling-pipe leak candidate"

    # Five transverse support stations with suspended threaded rods and split collars.
    support_positions = (-1.30, -0.65, 0.0, 0.65, 1.30)
    for station, x in enumerate(support_positions, start=1):
        add_box(
            f"Support station {station} transverse channel",
            (x, 0.0, 0.165),
            (0.052, 0.66, 0.038),
            dark,
            bevel_width=0.0025,
        )
        for pipe_index, (pipe_y, pipe_z, radius) in enumerate(
            ((y_primary, z_primary, r_primary), (y_secondary, z_secondary, r_secondary)),
            start=1,
        ):
            add_torus(
                f"Support {station} pipe {pipe_index} retaining clamp",
                (x, pipe_y, pipe_z),
                radius + 0.006,
                0.0033,
                steel,
                axis="X",
            )
            add_box(
                f"Support {station} pipe {pipe_index} clamp saddle",
                (x, pipe_y, pipe_z + radius + 0.006),
                (0.060, 0.060, 0.009),
                dark,
                bevel_width=0.001,
            )
        for side, y in enumerate((-0.28, 0.28), start=1):
            add_cylinder_between(
                f"Support {station} threaded hanger rod {side}",
                (x, y, 0.185),
                (x, y, 0.477),
                0.006,
                steel,
                vertices=16,
            )
            add_box(
                f"Support {station} ceiling anchor plate {side}",
                (x, y, 0.484),
                (0.095, 0.070, 0.012),
                dark,
                bevel_width=0.0015,
            )
            add_cylinder_between(
                f"Support {station} anchor fastener {side}",
                (x, y, 0.483),
                (x, y, 0.493),
                0.006,
                brass,
                vertices=6,
            )

    # Local end braces keep the pipe module structurally legible without adding a ceiling.
    for end_x in (-1.52, 1.43):
        add_box(
            "End support angle bracket",
            (end_x, 0.0, 0.17),
            (0.045, 0.74, 0.035),
            dark,
            bevel_width=0.002,
        )

    merge_asset_meshes_by_material()
    root = bpy.data.objects.new("Level1_Aquila_CeilingPipework_Root", None)
    bpy.context.scene.collection.objects.link(root)
    link_asset(root)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.12
    root["asset_role"] = "static_ceiling_pipework_module"
    for obj in list(bpy.data.collections[ASSET_COLLECTION_NAME].objects):
        if obj != root:
            obj.parent = root

    return {
        "steel": steel,
        "painted": painted,
        "dark": dark,
        "brass": brass,
        "leak_anchor_blender": (leak_x, y_primary, z_primary - 0.16),
        "support_positions": support_positions,
        "pipe_centres": ((y_primary, z_primary, r_primary), (y_secondary, z_secondary, r_secondary)),
    }


def build_preview(materials) -> None:
    concrete = principled_material("Preview only | neutral cast concrete", (0.24, 0.25, 0.24), 0.05, 0.88, 0.001)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.55))
    ceiling = link_preview(bpy.context.object)
    ceiling.name = "PreviewOnly_CeilingSlab_NotExported"
    ceiling.dimensions = (3.75, 1.18, 0.12)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_material(ceiling, concrete)
    bevel = ceiling.modifiers.new("Concrete slab edge break", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 3
    ceiling.modifiers.new("Preview weighted normals", "WEIGHTED_NORMAL")

    world = bpy.context.scene.world or bpy.data.worlds.new("Aquila preview world")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.09, 0.10, 0.105, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28

    add_area_light("Preview | broad cool key", (1.3, -3.8, 2.4), (0.0, 0.0, 0.0), 850.0, 3.2)
    add_area_light("Preview | soft overhead bounce", (-2.4, 1.2, 2.5), (0.0, 0.0, 0.0), 520.0, 2.8)
    add_area_light("Preview | narrow rim", (2.8, 2.0, 1.2), (0.0, 0.0, 0.0), 420.0, 1.8)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.camera = add_preview_camera("Preview camera | full module", (3.8, -4.8, -0.72), (0.0, 0.0, 0.05), 4.65)
    scene.render.filepath = str(PREVIEW_OUTPUT)
    bpy.ops.render.render(write_still=True)

    scene.camera = add_preview_camera("Preview camera | leak detail", (1.15, -1.35, -0.48), (0.42, -0.16, -0.06), 1.65)
    scene.render.filepath = str(DETAIL_PREVIEW_OUTPUT)
    bpy.ops.render.render(write_still=True)


def write_sidecars(data) -> None:
    pipe_colliders = []
    for index, (pipe_y, pipe_z, radius) in enumerate(data["pipe_centres"], start=1):
        pipe_colliders.append({
            "name": f"PipeRun_{index}",
            "shape": "cuboid",
            "center": to_gltf_y_up((0.0, pipe_y, pipe_z)),
            "halfExtents": [1.48, round(radius * 1.2, 6), round(radius * 1.2, 6)],
            "purpose": "conservative static collision proxy for the straight pipe run",
        })
    for index, x in enumerate(data["support_positions"], start=1):
        pipe_colliders.append({
            "name": f"SupportStation_{index}",
            "shape": "cuboid",
            "center": to_gltf_y_up((x, 0.0, 0.17)),
            "halfExtents": [0.028, 0.018, 0.34],
            "purpose": "support channel and clamp collision proxy",
        })
    COLLIDER_OUTPUT.write_text(json.dumps({
        "schemaVersion": 1,
        "coordinateSystem": "glTF Y-up",
        "units": "meters",
        "bodyType": "fixed",
        "asset": "Level 1 Aquila Sector ceiling pipework candidate",
        "colliders": pipe_colliders,
        "anchors": [{
            "node": "LeakAnchor_Aquila_01",
            "role": "water_leak_emitter_anchor",
            "position": to_gltf_y_up(data["leak_anchor_blender"]),
            "enabledByDefault": False,
            "note": "Anchor only; no water simulation or particle effect is included in this asset.",
        }],
        "integrationNotes": [
            "Create a fixed Rapier rigid body for the pipework module.",
            "These simplified cuboids are conservative collision proxies, not detailed pipe-surface colliders.",
            "The leak anchor is a named node for future runtime VFX; it does not activate itself.",
        ],
    }, indent=2) + "\n", encoding="utf-8")

    METADATA_OUTPUT.write_text(json.dumps({
        "assetId": "level1-aquila-ceiling-pipework-authored",
        "name": "Aquila Sector ceiling pipework module",
        "source": "Original Blender-authored geometry in this repository",
        "loreReference": "https://backrooms-wiki.wikidot.com/level-1",
        "loreBasis": "The Level 1 article describes small ceiling pipes that leak damp water in the Aquila Sector.",
        "designBoundary": "Pipe diameters, route, support spacing, fittings, materials and leak location are art-direction choices, not canon specifications.",
        "license": "Original project-authored geometry; no third-party model or texture binaries are included.",
        "generator": "tools/blender/create_level1_aquila_ceiling_pipework.py",
        "units": "meters",
        "coordinateSystem": "glTF Y-up",
        "staticGeometryMergedByMaterial": True,
        "runtimeStatus": "candidate-not-integrated",
        "waterSimulation": "not implemented; LeakAnchor_Aquila_01 is a future attachment point only",
    }, indent=2) + "\n", encoding="utf-8")


def export_glb() -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.collections[ASSET_COLLECTION_NAME].objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects.get("Level1_Aquila_CeilingPipework_Root")
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_animations=False,
        export_materials="EXPORT",
    )


def main() -> None:
    for path in (OUTPUT, BLEND_OUTPUT, PREVIEW_OUTPUT, DETAIL_PREVIEW_OUTPUT, COLLIDER_OUTPUT, METADATA_OUTPUT):
        ensure_parent(path)
    clear_scene()
    make_collection(ASSET_COLLECTION_NAME)
    make_collection(PREVIEW_COLLECTION_NAME)
    set_active_collection(bpy.data.collections[ASSET_COLLECTION_NAME])
    asset_data = build_asset()
    build_preview(asset_data)
    write_sidecars(asset_data)
    # Save the editable authoring file including the preview staging collection.
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))
    export_glb()
    print(json.dumps({
        "glb": str(OUTPUT),
        "blend": str(BLEND_OUTPUT),
        "preview": str(PREVIEW_OUTPUT),
        "detailPreview": str(DETAIL_PREVIEW_OUTPUT),
        "colliders": str(COLLIDER_OUTPUT),
        "metadata": str(METADATA_OUTPUT),
    }, indent=2))


if __name__ == "__main__":
    main()
