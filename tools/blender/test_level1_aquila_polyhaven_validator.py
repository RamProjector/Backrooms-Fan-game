"""Offline contract tests for the Poly Haven-based Aquila export validator."""
from __future__ import annotations

import json
import struct
import tempfile
import unittest
from pathlib import Path

from validate_level1_aquila_ceiling_pipework_polyhaven import validate


def write_glb(path: Path, include_textures=True, include_anchor=True):
    names = [
        "AquilaV2_MainRun_200cm", "AquilaV2_MainRun_Tee",
        "AquilaV2_SecondaryRun_200cm", "AquilaV2_Support_01",
        "AquilaV2_Support_02", "AquilaV2_Support_03",
        "AquilaV2_Support_04", "AquilaV2_Clamp_01",
        "AquilaV2_HangerRod_01", "AquilaV2_Support_05",
    ]
    if include_anchor:
        names.append("LeakAnchor_Aquila_01")
    nodes = [{"name": name, "mesh": index} for index, name in enumerate(names) if name != "LeakAnchor_Aquila_01"]
    if include_anchor:
        nodes.append({"name": "LeakAnchor_Aquila_01"})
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
            "pbrMetallicRoughness": {"metallicFactor": 0.8, "roughnessFactor": 0.62},
            "normalTexture": {"index": 0},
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
            {"name": f"Collider_{i}", "shape": "cuboid",
             "center": [0, 0, 0], "halfExtents": [1.0, 0.04, 0.04]}
            for i in range(6)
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
        self.assertEqual(report["colliders"], 6)

    def test_rejects_missing_embedded_pbr_textures(self):
        write_glb(self.glb, include_textures=False)
        with self.assertRaisesRegex(ValueError, "PBR textures"):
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

    def test_rejects_enabled_leak_anchor(self):
        data = sidecar()
        data["anchors"][0]["enabledByDefault"] = True
        self.colliders.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "disabled-by-default"):
            validate(self.glb, self.colliders)


if __name__ == "__main__":
    unittest.main()
