"""Offline contract tests for the Poly Haven-based Aquila export validator."""
from __future__ import annotations

import json
import struct
import tempfile
import unittest
from pathlib import Path

from validate_level1_aquila_ceiling_pipework_polyhaven import validate


def write_glb(path: Path, include_textures=True, include_anchor=True, include_preview=False, include_occlusion=True, shared_arm_texture=True):
    names = [
        "AquilaV2_MainRun_200cm", "AquilaV2_MainRun_Tee",
        "AquilaV2_TeeBranch_010cm", "AquilaV2_SecondaryRun_200cm", "AquilaV2_Support_01",
        "AquilaV2_Support_02", "AquilaV2_Support_03",
        "AquilaV2_Support_04", "AquilaV2_Clamp_01",
        "AquilaV2_HangerRod_01", "AquilaV2_Support_05",
    ]
    if include_anchor:
        names.append("LeakAnchor_Aquila_01")
    nodes = []
    for index, name in enumerate(names):
        if name == "LeakAnchor_Aquila_01":
            continue
        node = {"name": name, "mesh": index % 6}
        if name == "AquilaV2_MainRun_200cm":
            node["translation"] = [-1.6, 0.035, 0.17]
        elif name == "AquilaV2_MainRun_Tee":
            node["translation"] = [0.4, 0.135, 0.17]
            node["rotation"] = [1.0, 0.0, 0.0, 0.0]
        elif name == "AquilaV2_TeeBranch_010cm":
            node["translation"] = [0.4, 0.135, 0.17]
            node["rotation"] = [0.0, 0.0, 0.70710678, 0.70710678]
        nodes.append(node)
    if include_anchor:
        nodes.append({"name": "LeakAnchor_Aquila_01"})
    if include_preview:
        nodes.append({"name": "PreviewOnly_ConcreteCeiling_NotExported"})
    document = {
        "asset": {"version": "2.0"},
        "nodes": nodes,
        "meshes": [
            {"name": f"Mesh_{index}", "primitives": [
                {"attributes": {"POSITION": index}, "indices": index, "material": 0}
            ]} for index in range(6)
        ],
        "accessors": [{"count": 900} for _ in range(6)],
        "materials": [{
            "name": "PolyHaven metal",
            "pbrMetallicRoughness": {
                "metallicFactor": 0.8,
                "roughnessFactor": 0.62,
                "metallicRoughnessTexture": {"index": 2},
            },
            "normalTexture": {"index": 0},
            **({
                "occlusionTexture": {
                    "index": 2 if shared_arm_texture else 1,
                    "strength": 1.0,
                }
            } if include_occlusion else {}),
        }],
        "images": [{"bufferView": i, "mimeType": "image/jpeg"} for i in range(3)] if include_textures else [],
        "textures": [{"source": i} for i in range(3)] if include_textures else [],
    }
    raw = json.dumps(document, separators=(",", ":")).encode("utf-8")
    raw += b" " * ((4 - len(raw) % 4) % 4)
    length = 12 + 8 + len(raw)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, length)
        + struct.pack("<II", len(raw), 0x4E4F534A)
        + raw
    )


def sidecar():
    return {
        "schemaVersion": 1,
        "coordinateSystem": "glTF Y-up",
        "units": "meters",
        "bodyType": "fixed",
        "colliders": [
            {"name": "MainRun", "shape": "cuboid",
             "center": [0, 0.035, 0.17], "halfExtents": [1.62, 0.032, 0.032]},
            {"name": "SecondaryRun", "shape": "cuboid",
             "center": [0.0, -0.105, -0.17], "halfExtents": [1.62, 0.032, 0.032]},
            {"name": "TeeBranch", "shape": "cuboid",
             "center": [0.4, 0.185, 0.17], "halfExtents": [0.03, 0.05, 0.03]},
            *[
                {"name": f"SupportStation_{i}", "shape": "cuboid",
                 "center": [0, 0.13, 0], "halfExtents": [0.035, 0.13, 0.25]}
                for i in range(1, 6)
            ],
        ],
        "anchors": [{
            "node": "LeakAnchor_Aquila_01",
            "role": "water_leak_emitter_anchor",
            "enabledByDefault": False,
        }],
    }


class PolyHavenAquilaValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.glb = self.root / "asset.glb"
        self.colliders = self.root / "colliders.json"
        write_glb(self.glb)
        self.colliders.write_text(json.dumps(sidecar()), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_accepts_sourced_geometry_and_pbr_textures(self):
        report = validate(self.glb, self.colliders)
        self.assertEqual(report["validation"], "passed")
        self.assertEqual(report["images"], 3)
        self.assertEqual(report["textures"], 3)
        self.assertEqual(report["occlusionTextures"], 1)
        self.assertEqual(report["colliders"], 8)

    def test_rejects_missing_embedded_pbr_textures(self):
        write_glb(self.glb, include_textures=False)
        with self.assertRaisesRegex(ValueError, "PBR textures"):
            validate(self.glb, self.colliders)

    def test_rejects_missing_occlusion_texture(self):
        write_glb(self.glb, include_occlusion=False)
        with self.assertRaisesRegex(ValueError, "packed ARM AO or metallic-roughness"):
            validate(self.glb, self.colliders)

    def test_rejects_occlusion_texture_not_shared_with_arm_map(self):
        write_glb(self.glb, shared_arm_texture=False)
        with self.assertRaisesRegex(ValueError, "same packed ARM texture"):
            validate(self.glb, self.colliders)

    def test_rejects_missing_leak_anchor(self):
        write_glb(self.glb, include_anchor=False)
        with self.assertRaisesRegex(ValueError, "LeakAnchor_Aquila_01"):
            validate(self.glb, self.colliders)

    def test_rejects_invalid_collider_extents(self):
        data = sidecar()
        data["colliders"][0]["halfExtents"] = [1.0, 0.0, 0.04]
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "half-extents"):
            validate(self.glb, self.colliders)

    def test_rejects_short_secondary_run_collider(self):
        data = sidecar()
        data["colliders"][1]["center"][0] = -0.5
        data["colliders"][1]["halfExtents"][0] = 1.12
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "complete 3.2 m lower pipe"):
            validate(self.glb, self.colliders)

    def test_rejects_four_support_stations(self):
        data = sidecar()
        data["colliders"] = [
            collider for collider in data["colliders"]
            if collider.get("name") != "SupportStation_5"
        ]
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly eight"):
            validate(self.glb, self.colliders)

    def test_rejects_support_station_too_close_to_tee(self):
        data = sidecar()
        data["colliders"][3]["center"][0] = 0.45
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "crowds the vertical T riser"):
            validate(self.glb, self.colliders)

    def test_rejects_swapped_tee_branch_axes(self):
        data = sidecar()
        data["colliders"][2]["halfExtents"] = [0.03, 0.03, 0.05]
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "vertical riser"):
            validate(self.glb, self.colliders)

    def test_rejects_swapped_support_collider_axes(self):
        data = sidecar()
        data["colliders"][3]["halfExtents"] = [0.035, 0.25, 0.13]
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "glTF X/Y/Z axes"):
            validate(self.glb, self.colliders)

    def test_rejects_preview_geometry_in_runtime_export(self):
        write_glb(self.glb, include_preview=True)
        with self.assertRaisesRegex(ValueError, "preview-only geometry"):
            validate(self.glb, self.colliders)

    def test_rejects_enabled_leak_anchor(self):
        data = sidecar()
        data["anchors"][0]["enabledByDefault"] = True
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "disabled-by-default"):
            validate(self.glb, self.colliders)


if __name__ == "__main__":
    unittest.main()
