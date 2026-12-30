"""Offline contract tests for the Aquila pipework GLB/sidecar validator."""
from __future__ import annotations

import json
import struct
import tempfile
import unittest
from pathlib import Path

from validate_level1_aquila_ceiling_pipework import validate


def write_test_glb(path: Path, include_anchor: bool = True, include_pipework_nodes: bool = True) -> None:
    nodes = [{"name": "Level1_Aquila_CeilingPipework_Root"}]
    if include_anchor:
        nodes.append({"name": "LeakAnchor_Aquila_01"})
    if include_pipework_nodes:
        nodes.extend({"name": f"Pipework_Material_{index}", "mesh": index} for index in range(3))
    document = {
        "asset": {"version": "2.0"},
        "nodes": nodes,
        "meshes": [
            {"name": f"MeshData_{index}", "primitives": [{"attributes": {"POSITION": index}, "indices": index, "material": index}]}
            for index in range(3)
        ],
        "materials": [
            {"name": f"Material_{index}", "pbrMetallicRoughness": {"metallicFactor": 0.5, "roughnessFactor": 0.6}}
            for index in range(4)
        ],
        "accessors": [{"count": 1500} for _ in range(3)],
    }
    payload = json.dumps(document, separators=(",", ":")).encode("utf-8")
    payload += b" " * ((4 - len(payload) % 4) % 4)
    length = 12 + 8 + len(payload)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, length) + struct.pack("<II", len(payload), 0x4E4F534A) + payload)


def valid_sidecar() -> dict:
    return {
        "schemaVersion": 1,
        "coordinateSystem": "glTF Y-up",
        "units": "meters",
        "bodyType": "fixed",
        "colliders": [
            {"name": f"Collider_{index}", "shape": "cuboid", "center": [0, 0, 0], "halfExtents": [0.1, 0.02, 0.02]}
            for index in range(5)
        ],
        "anchors": [{"node": "LeakAnchor_Aquila_01", "role": "water_leak_emitter_anchor", "enabledByDefault": False}],
    }


class AquilaPipeworkValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.glb = self.root / "asset.glb"
        self.sidecar = self.root / "colliders.json"
        write_test_glb(self.glb)
        self.sidecar.write_text(json.dumps(valid_sidecar()), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_accepts_valid_glb_and_sidecar(self) -> None:
        report = validate(self.glb, self.sidecar)
        self.assertEqual(report["validation"], "passed")
        self.assertEqual(report["meshes"], 3)
        self.assertEqual(report["triangles"], 1500)
        self.assertEqual(report["colliders"], 5)

    def test_rejects_missing_leak_anchor(self) -> None:
        write_test_glb(self.glb, include_anchor=False)
        with self.assertRaisesRegex(ValueError, "LeakAnchor_Aquila_01"):
            validate(self.glb, self.sidecar)

    def test_rejects_missing_pipework_object_nodes(self) -> None:
        write_test_glb(self.glb, include_pipework_nodes=False)
        with self.assertRaisesRegex(ValueError, "Pipework_ object nodes"):
            validate(self.glb, self.sidecar)

    def test_rejects_invalid_collider_extents(self) -> None:
        sidecar = valid_sidecar()
        sidecar["colliders"][0]["halfExtents"] = [0.1, 0.0, 0.02]
        self.sidecar.write_text(json.dumps(sidecar), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "positive half-extents"):
            validate(self.glb, self.sidecar)

    def test_rejects_enabled_leak_anchor_by_default(self) -> None:
        sidecar = valid_sidecar()
        sidecar["anchors"][0]["enabledByDefault"] = True
        self.sidecar.write_text(json.dumps(sidecar), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inactive LeakAnchor"):
            validate(self.glb, self.sidecar)


if __name__ == "__main__":
    unittest.main()
