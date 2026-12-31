#!/usr/bin/env python3
"""Assemble a lore-constrained Aquila Sector pipe module from the acquired
Poly Haven Modular Pipes CC0 kit. Keeps the original kit's weathered PBR maps.
This is an asset build only; it does not implement water or gameplay."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE_GLTF = ROOT / "public/assets/level-1/modular_pipes/modular_pipes_2k.gltf"
OUTPUT_DIR = Path(os.environ.get("AQUILA_POLYHAVEN_OUTPUT", ROOT / "artifacts"))
STEM = "level1_aquila_ceiling_pipework_polyhaven"
GLB_OUTPUT = OUTPUT_DIR / f"{STEM}.glb"
BLEND_OUTPUT = OUTPUT_DIR / f"{STEM}.blend"
PREVIEW_OUTPUT = OUTPUT_DIR / f"{STEM}_preview.png"
DETAIL_OUTPUT = OUTPUT_DIR / f"{STEM}_detail.png"
COLLIDER_OUTPUT = OUTPUT_DIR / f"{STEM}_colliders.json"
METADATA_OUTPUT = OUTPUT_DIR / f"{STEM}_metadata.json"

ASSET_COLLECTION = "GameAsset_Aquila_PolyHaven_KitAssembly"
PREVIEW_COLLECTION = "PreviewOnly_NotExported"


def ensure_output() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not SOURCE_GLTF.is_file():
        raise FileNotFoundError(f"Acquired Poly Haven source glTF is missing: {SOURCE_GLTF}")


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


def link_to(obj, collection) -> None:
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    collection.objects.link(obj)


def find_bsdf(material):
    if not material or not material.use_nodes:
        return None
    return next((node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)


def add_subtle_surface_wear(material) -> None:
    """Layer fine roughness-scale relief over the kit's authored normal map."""
    bsdf = find_bsdf(material)
    if bsdf is None:
        return
    normal_input = bsdf.inputs.get("Normal")
    if normal_input is None or not normal_input.links:
        return
    tree = material.node_tree
    links = tree.links
    original_normal = normal_input.links[0].from_socket
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.name = "Aquila restrained micro-wear"
    noise.inputs["Scale"].default_value = 92.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.72
    bump = tree.nodes.new("ShaderNodeBump")
    bump.name = "Aquila micro-wear over source normal"
    bump.inputs["Strength"].default_value = 0.075
    bump.inputs["Distance"].default_value = 0.00022
    links.remove(normal_input.links[0])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(original_normal, bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], normal_input)


def add_gltf_occlusion_texture(material) -> None:
    """Expose the source packed ARM image as glTF's red-channel AO texture.

    The glTF Blender exporter reads a non-rendering node group named
    glTF Material Output. Its Occlusion input is the official hook for
    emitting an occlusionTexture; this may share the packed ARM image
    with metallic and roughness.
    """
    if not material or not material.use_nodes:
        raise RuntimeError("Cannot add glTF occlusion output to an unnodeified material.")

    tree = material.node_tree
    arm_nodes = [
        node for node in tree.nodes
        if node.type == "TEX_IMAGE"
        and node.image is not None
        and (
            "arm" in Path(node.image.filepath).name.lower()
            or "metal_arm" in node.image.name.lower()
        )
    ]
    if len(arm_nodes) != 1:
        found = [node.image.name for node in arm_nodes]
        raise RuntimeError(
            "Expected exactly one source metal ARM image node for glTF AO; "
            f"found {len(arm_nodes)}: {found}"
        )
    arm_node = arm_nodes[0]
    arm_node.image.colorspace_settings.name = "Non-Color"

    group_name = "glTF Material Output"
    group = bpy.data.node_groups.get(group_name)
    if group is None:
        group = bpy.data.node_groups.new(group_name, "ShaderNodeTree")
        group.interface.new_socket(
            name="Occlusion",
            in_out="INPUT",
            socket_type="NodeSocketFloat",
        )
        group.nodes.new("NodeGroupInput")
        group.nodes.new("NodeGroupOutput")
    elif not any(
        item.item_type == "SOCKET"
        and item.in_out == "INPUT"
        and item.name == "Occlusion"
        for item in group.interface.items_tree
    ):
        group.interface.new_socket(
            name="Occlusion",
            in_out="INPUT",
            socket_type="NodeSocketFloat",
        )

    # Reuse an existing glTF output node when rebuilding the same material.
    output_nodes = [
        node for node in tree.nodes
        if node.type == "GROUP" and node.node_tree == group
    ]
    output_node = output_nodes[0] if output_nodes else tree.nodes.new("ShaderNodeGroup")
    output_node.node_tree = group
    output_node.name = "Aquila glTF Material Output"
    output_node.label = "glTF Material Output | packed AO"
    output_node.location = (-380.0, -500.0)
    occlusion_input = output_node.inputs.get("Occlusion")
    if occlusion_input is None:
        raise RuntimeError("glTF Material Output group did not expose its Occlusion input.")

    for link in list(occlusion_input.links):
        tree.links.remove(link)
    color_output = arm_node.outputs.get("Color")
    if color_output is None:
        raise RuntimeError("Source ARM image node has no Color output.")
    tree.links.new(color_output, occlusion_input)


def import_source_components():
    bpy.ops.import_scene.gltf(filepath=str(SOURCE_GLTF))
    source_objects = {
        obj.name: obj for obj in bpy.context.scene.objects
        if obj.type == "MESH" and obj.data is not None
    }
    required = {
        "pipe_thin_200cm_metal", "pipe_thin_100cm_metal",
        "pipe_thin_60cm_metal", "pipe_thin_40cm_metal",
        "pipe_thin_20cm_metal", "pipe_thin_10cm_metal",
        "pipe_thin_junction_t_metal", "pipe_thin_support_metal",
    }
    missing = sorted(required - set(source_objects))
    if missing:
        raise RuntimeError("Poly Haven source parts are missing: " + ", ".join(missing))
    metal = source_objects["pipe_thin_200cm_metal"].data.materials[0]
    if metal is None or not metal.use_nodes:
        raise RuntimeError("The imported Poly Haven metal PBR material did not load.")
    add_gltf_occlusion_texture(metal)
    images = [image for image in bpy.data.images if image.source == "FILE"]
    if len(images) < 3:
        raise RuntimeError(f"Expected source PBR maps to load; found only {len(images)} file images.")
    return source_objects, metal, len(images)


def component(source_objects, name: str, source_name: str, location, z_rotation=0.0, rotation_axis="Z", collection=None):
    source = source_objects[source_name]
    obj = source.copy()
    obj.data = source.data
    obj.animation_data_clear()
    obj.name = name
    obj.parent = None
    link_to(obj, collection or bpy.data.collections[ASSET_COLLECTION])

    # Preserve the source node's axis conversion, but discard its catalogue
    # display-grid translation. Apply our assembly placement explicitly.
    source_basis = source.matrix_world.to_3x3().to_4x4()
    local_rotation = Matrix.Rotation(math.radians(z_rotation), 4, rotation_axis)
    obj.matrix_world = Matrix.Translation(Vector(location)) @ local_rotation @ source_basis
    obj["sourceProvider"] = "Poly Haven"
    obj["sourceComponent"] = source_name
    obj["sourceLicense"] = "CC0 1.0"
    return obj


def add_box(name, location, dimensions, material, collection):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    link_to(obj, collection)
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material:
        obj.data.materials.append(material)
    bevel = obj.modifiers.new("Small fabricated edge radius", "BEVEL")
    bevel.width = min(dimensions) * 0.08
    bevel.segments = 2
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    obj["authoring"] = "Project-authored support detail"
    return obj


def add_cylinder_between(name, start, end, radius, material, collection, vertices=16):
    start_v, end_v = Vector(start), Vector(end)
    direction = end_v - start_v
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=direction.length,
        location=(start_v + end_v) * 0.5,
    )
    obj = bpy.context.object
    link_to(obj, collection)
    obj.name = name
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    if material:
        obj.data.materials.append(material)
    bevel = obj.modifiers.new("Edge break", "BEVEL")
    bevel.width = min(radius * 0.1, 0.0015)
    bevel.segments = 2
    obj.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    obj["authoring"] = "Project-authored support detail"
    return obj


def add_torus(name, location, major, minor, material, collection):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48, minor_segments=12,
        major_radius=major, minor_radius=minor,
        location=location, rotation=(0.0, math.pi / 2.0, 0.0),
    )
    obj = bpy.context.object
    link_to(obj, collection)
    obj.name = name
    if material:
        obj.data.materials.append(material)
    obj["authoring"] = "Project-authored pipe clamp detail"
    return obj


def build_assembly(source_objects, metal, collection):
    # Two small-diameter parallel runs: main run is 3.2 m, secondary is 2.2 m.
    # Exact dimensions/routing are art direction, not Wikidot specifications.
    z_main, z_secondary = 0.035, -0.105
    y_main, y_secondary = -0.17, 0.17

    # Main line: 2.0 m section + real T fitting + 0.6 m + 0.4 m + 0.1 m.
    component(source_objects, "AquilaV2_MainRun_200cm", "pipe_thin_200cm_metal",
              (-1.6, y_main, z_main), collection=collection)
    # The source kit's T is authored upright: its horizontal crossbar sits
    # 13 cm above the stem origin. Flip it so that crossbar aligns with the
    # horizontal run while its stem rises toward the ceiling connector.
    # The source mesh crossbar sits at its local origin while its stem rises
    # 13 cm along local Y. Keep the upright orientation and align that origin
    # with the horizontal run; the short riser begins at the stem's upper end.
    # The source T barrel centerline is +10 cm on its local vertical axis.
    # Invert around its crossbar so the stem rises from the main run to the
    # ceiling; place the origin 10 cm above the main pipe's centerline.
    tee_origin_z = z_main + 0.10
    component(source_objects, "AquilaV2_MainRun_Tee", "pipe_thin_junction_t_metal",
              (0.4, y_main, tee_origin_z), z_rotation=180.0,
              rotation_axis="X", collection=collection)
    component(source_objects, "AquilaV2_MainRun_060cm", "pipe_thin_60cm_metal",
              (0.5, y_main, z_main), collection=collection)
    component(source_objects, "AquilaV2_MainRun_040cm", "pipe_thin_40cm_metal",
              (1.1, y_main, z_main), collection=collection)
    component(source_objects, "AquilaV2_MainRun_010cm", "pipe_thin_10cm_metal",
              (1.5, y_main, z_main), collection=collection)
    # The source T fitting's third opening points vertically upward.
    # A 10 cm sourced segment continues that riser to the ceiling plane.
    component(source_objects, "AquilaV2_TeeBranch_010cm", "pipe_thin_10cm_metal",
              (0.4, y_main, tee_origin_z), z_rotation=-90.0,
              rotation_axis="Y", collection=collection)

    # The parallel lower run spans the same 3.2 m support grid so every
    # suspended clamp lands on real pipe rather than dangling beyond an end.
    component(source_objects, "AquilaV2_SecondaryRun_200cm", "pipe_thin_200cm_metal",
              (-1.6, y_secondary, z_secondary), collection=collection)
    component(source_objects, "AquilaV2_SecondaryRun_100cm", "pipe_thin_100cm_metal",
              (0.4, y_secondary, z_secondary), collection=collection)
    component(source_objects, "AquilaV2_SecondaryRun_020cm", "pipe_thin_20cm_metal",
              (1.4, y_secondary, z_secondary), collection=collection)

    # Five repeated but restrained service hangers. Custom clamps/anchors are
    # kept separate from the acquired pipe geometry and use the kit's metal.
    stations = (-1.35, -0.68, 0.0, 0.68, 1.35)
    for station_index, x in enumerate(stations, start=1):
        for pipe_index, (y, z) in enumerate(((y_main, z_main), (y_secondary, z_secondary)), start=1):
            add_torus(
                f"AquilaV2_Clamp_{station_index}_{pipe_index}",
                (x, y, z), 0.032, 0.0032, metal, collection,
            )
            add_cylinder_between(
                f"AquilaV2_HangerRod_{station_index}_{pipe_index}",
                (x, y, z + 0.028), (x, y, 0.235), 0.0045, metal, collection,
            )
        add_box(
            f"AquilaV2_CeilingAnchor_{station_index}",
            (x, 0.0, 0.247), (0.085, 0.48, 0.014), metal, collection,
        )
        for side in (-1, 1):
            add_cylinder_between(
                f"AquilaV2_AnchorFastener_{station_index}_{side}",
                (x, side * 0.19, 0.247), (x, side * 0.19, 0.258),
                0.0055, metal, collection, vertices=8,
            )

    # A discreet additional source-kit support component is placed between
    # the two runs as a real component, not a generic invented machine.
    component(source_objects, "AquilaV2_SourceKitSupport", "pipe_thin_support_metal",
              (-1.38, 0.0, 0.02), collection=collection)

    # Runtime-only attachment point; disabled in the collider sidecar.
    anchor = bpy.data.objects.new("LeakAnchor_Aquila_01", None)
    collection.objects.link(anchor)
    anchor.location = (0.58, y_main, z_main - 0.045)
    anchor.empty_display_type = "SPHERE"
    anchor.empty_display_size = 0.025
    anchor["role"] = "water_leak_emitter_anchor"
    anchor["enabledByDefault"] = False
    anchor["note"] = "Attachment point only; no water/VFX simulation is included."

    return {
        "pipeRuns": [
            {"name": "MainRun", "center": (0.0, y_main, z_main), "halfExtents": (1.62, 0.032, 0.032)},
            {"name": "SecondaryRun", "center": (0.0, y_secondary, z_secondary), "halfExtents": (1.62, 0.032, 0.032)},
        ],
        "teeBranch": {
            "center": (0.4, y_main, z_main + 0.15),
            "halfExtents": (0.03, 0.03, 0.05),
        },
        "supportStations": stations,
        "anchor": (0.58, y_main, z_main - 0.045),
    }


def build_preview(metal):
    preview = bpy.data.collections[PREVIEW_COLLECTION]
    concrete = bpy.data.materials.new("PreviewOnly | aged cast concrete")
    concrete.diffuse_color = (0.24, 0.245, 0.24, 1.0)
    concrete.use_nodes = True
    bsdf = find_bsdf(concrete)
    bsdf.inputs["Base Color"].default_value = (0.16, 0.17, 0.16, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.96
    # Restrained surface relief prevents the preview-only ceiling from reading
    # as a featureless white slab. This material is never exported to the GLB.
    noise = concrete.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 58.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.78
    bump = concrete.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.008
    concrete.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    concrete.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.305))
    ceiling = bpy.context.object
    link_to(ceiling, preview)
    ceiling.name = "PreviewOnly_ConcreteCeiling_NotExported"
    ceiling.dimensions = (3.8, 0.72, 0.09)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ceiling.data.materials.append(concrete)

    world = bpy.context.scene.world or bpy.data.worlds.new("Aquila Poly Haven preview")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.125, 0.12, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.22

    def area(name, location, target, energy, size):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        link_to(light, preview)
        light.name = name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (Vector(target) - light.location).to_track_quat("-Z", "Y").to_euler()

    area("Preview | cool fluorescent key", (0.3, -2.5, 1.8), (0, 0, 0), 720, 2.8)
    area("Preview | soft bounce", (-2.4, 1.1, 1.2), (0, 0, 0), 420, 2.0)
    area("Preview | narrow metal rim", (2.7, 1.5, 0.8), (0, 0, 0), 360, 1.4)

    def camera(name, location, target, scale):
        bpy.ops.object.camera_add(location=location)
        cam = bpy.context.object
        link_to(cam, preview)
        cam.name = name
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = scale
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        return cam

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.camera = camera("Preview camera | full assembly", (3.6, -4.2, -0.82), (0.0, 0.0, 0.02), 4.65)
    scene.render.filepath = str(PREVIEW_OUTPUT)
    bpy.ops.render.render(write_still=True)

    # The detail view isolates the metalwork rather than filling the frame with
    # the contextual ceiling slab.
    ceiling.hide_render = True
    scene.camera = camera("Preview camera | fittings and hanger detail", (0.95, -1.8, -0.34), (0.35, -0.06, -0.01), 1.75)
    scene.render.filepath = str(DETAIL_OUTPUT)
    bpy.ops.render.render(write_still=True)


def blender_to_gltf(point):
    x, y, z = point
    return [round(float(x), 6), round(float(z), 6), round(float(-y), 6)]


def write_sidecars(data, source_image_count):
    colliders = []
    for run in data["pipeRuns"]:
        colliders.append({
            "name": run["name"], "shape": "cuboid",
            "center": blender_to_gltf(run["center"]),
            "halfExtents": list(run["halfExtents"]),
            "purpose": "Conservative static proxy for the small-diameter pipe run.",
        })
    branch = data["teeBranch"]
    colliders.append({
        "name": "TeeBranch", "shape": "cuboid",
        "center": blender_to_gltf(branch["center"]),
        "halfExtents": [
            branch["halfExtents"][0],
            branch["halfExtents"][2],
            branch["halfExtents"][1],
        ],
        "purpose": "Static proxy for the short vertical riser from the T fitting.",
    })
    for index, x in enumerate(data["supportStations"], start=1):
        colliders.append({
            "name": f"SupportStation_{index}", "shape": "cuboid",
            "center": blender_to_gltf((x, 0.0, 0.13)),
            "halfExtents": [0.035, 0.13, 0.25],
            "purpose": "Conservative proxy for the paired hanger station.",
        })
    COLLIDER_OUTPUT.write_text(json.dumps({
        "schemaVersion": 1, "coordinateSystem": "glTF Y-up", "units": "meters",
        "bodyType": "fixed", "colliders": colliders,
        "anchors": [{
            "node": "LeakAnchor_Aquila_01", "role": "water_leak_emitter_anchor",
            "position": blender_to_gltf(data["anchor"]), "enabledByDefault": False,
        }],
        "notes": [
            "Static broad-phase proxies only; verify in Rapier against the real ceiling.",
            "The leak anchor is inert metadata and does not implement water, droplets or puddles.",
        ],
    }, indent=2) + "\n", encoding="utf-8")

    METADATA_OUTPUT.write_text(json.dumps({
        "assetId": "level1-aquila-ceiling-pipework-polyhaven-adaptation",
        "name": "Aquila Sector ceiling pipework — Poly Haven assembly",
        "sourceProvider": "Poly Haven",
        "sourcePage": "https://polyhaven.com/a/modular_pipes",
        "sourceLicense": "CC0 1.0",
        "sourceAuthor": "Kuutti Siitonen",
        "sourceAssetDirectory": "public/assets/level-1/modular_pipes",
        "sourceFormat": "2K glTF plus API-listed dependencies",
        "sourceImageCountLoaded": source_image_count,
        "assemblyScript": "tools/blender/create_level1_aquila_ceiling_pipework_polyhaven.py",
        "loreReference": "https://backrooms-wiki.wikidot.com/level-1",
        "loreBoundary": "Small ceiling pipes are described in the Aquila Sector; exact routing, diameter, fitting layout and support spacing are art direction, not canon specifications.",
        "geometrySource": "Selected original modular components from the CC0 Poly Haven kit, assembled with project-authored supports and presentation.",
        "runtimeStatus": "candidate-not-integrated",
        "waterSimulation": "not implemented; LeakAnchor_Aquila_01 is a disabled-by-default attachment point only",
        "qualityStatus": "B-candidate pending visual and in-engine approval; retain the source kit attribution and do not call the render production-approved.",
    }, indent=2) + "\n", encoding="utf-8")


def export_glb(collection):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in collection.objects:
        obj.select_set(True)
    active = next((o for o in collection.objects if o.type == "MESH"), None)
    bpy.context.view_layer.objects.active = active
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUTPUT), export_format="GLB", use_selection=True,
        export_apply=True, export_extras=True, export_animations=False,
        export_materials="EXPORT", export_image_format="AUTO",
    )


def main():
    ensure_output()
    clear_scene()
    asset_collection = make_collection(ASSET_COLLECTION)
    preview_collection = make_collection(PREVIEW_COLLECTION)
    source_objects, metal, image_count = import_source_components()
    # Reuse the source kit's actual normal/roughness/metallic maps, with only
    # a restrained procedural micro-wear layer over the authored normal map.
    add_subtle_surface_wear(metal)
    data = build_assembly(source_objects, metal, asset_collection)
    # Remove the imported catalogue display objects BEFORE rendering. The
    # copied source meshes in the asset collection remain intact; leaving the
    # original 106-part source scene visible produces misleading floating
    # parts in the inspection images.
    retained = set(asset_collection.objects)
    for obj in list(bpy.context.scene.objects):
        if obj not in retained:
            bpy.data.objects.remove(obj, do_unlink=True)
    build_preview(metal)
    write_sidecars(data, image_count)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUTPUT))
    export_glb(asset_collection)
    print(json.dumps({
        "glb": str(GLB_OUTPUT), "blend": str(BLEND_OUTPUT),
        "preview": str(PREVIEW_OUTPUT), "detailPreview": str(DETAIL_OUTPUT),
        "colliders": str(COLLIDER_OUTPUT), "metadata": str(METADATA_OUTPUT),
        "sourceComponents": len([o for o in asset_collection.objects if o.type == "MESH"]),
    }, indent=2))


if __name__ == "__main__":
    main()
