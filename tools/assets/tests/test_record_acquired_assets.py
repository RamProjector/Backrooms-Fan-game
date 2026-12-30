"""Tests for recording completed material acquisition provenance."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import record_acquired_assets as recorder


class RecordAcquiredAssetsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.asset_id = "polyhaven-concrete-test"
        self.asset_dir = self.root / "public/assets/level-1/concrete-test"
        self.asset_dir.mkdir(parents=True)
        self.data = b"material-map-bytes"
        digest = hashlib.sha256(self.data).hexdigest()
        (self.asset_dir / "color.jpg").write_bytes(self.data)
        self.source = "https://polyhaven.com/a/concrete_test"
        self.license = "CC0 1.0"
        metadata = {
            "manifestId": self.asset_id,
            "sourcePage": self.source,
            "license": self.license,
            "format": "2K JPG PBR maps",
            "retrievedAtUtc": "2026-12-30T00:00:00Z",
            "totalBytes": len(self.data),
            "files": [{
                "path": "color.jpg",
                "map": "diff",
                "sizeBytes": len(self.data),
                "sha256": digest,
                "providerMd5": "0" * 32,
            }],
        }
        (self.asset_dir / "asset-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        (self.asset_dir / "ASSET_LICENSES.md").write_text(
            f"Source: {self.source}\nLicense: {self.license}\n",
            encoding="utf-8",
        )
        self.manifest = {"assets": [{
            "id": self.asset_id,
            "assetKind": "material",
            "sourcePage": self.source,
            "license": self.license,
            "assetDirectory": "public/assets/level-1/concrete-test",
            "requiredMaps": ["diff"],
            "downloadStatus": "queued-for-acquisition",
            "productionApproval": "pending-in-engine-review",
        }]}

    def tearDown(self):
        self.temp.cleanup()

    def record(self, commit="a" * 64):
        return recorder.record_acquisitions(self.manifest, self.root, [self.asset_id], commit)

    def test_records_valid_acquisition_and_commit(self):
        asset = self.record()["assets"][0]
        self.assertEqual(asset["downloadStatus"], "acquired-and-sha256-verified")
        self.assertEqual(asset["binaryAssetCommit"], "a" * 64)
        self.assertEqual(asset["committedFiles"][0]["path"], "color.jpg")
        self.assertEqual(asset["productionApproval"], "pending-in-engine-review")

    def test_rejects_sha1_length_commit_ids(self):
        with self.assertRaisesRegex(ValueError, "64-character"):
            self.record("a" * 40)

    def test_rejects_missing_file(self):
        (self.asset_dir / "color.jpg").unlink()
        with self.assertRaisesRegex(ValueError, "file size/existence"):
            self.record()

    def test_rejects_license_source_mismatch(self):
        (self.asset_dir / "ASSET_LICENSES.md").write_text("License: CC0 1.0\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not include its source"):
            self.record()

    def test_rejects_duplicate_asset_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicate manifest asset IDs"):
            recorder.record_acquisitions(self.manifest, self.root, [self.asset_id, self.asset_id], "a" * 64)

    def test_rejects_unknown_or_already_acquired_assets(self):
        with self.assertRaisesRegex(ValueError, "does not contain"):
            recorder.record_acquisitions(self.manifest, self.root, ["unknown"], "a" * 64)
        self.manifest["assets"][0]["downloadStatus"] = "acquired-and-sha256-verified"
        with self.assertRaisesRegex(ValueError, "already acquired"):
            self.record()


    def test_records_model_acquisition_with_gltf_inspection(self):
        gltf_bytes = b'{"asset":{"version":"2.0"},"meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}]}'
        model_path = self.asset_dir / "shelves.gltf"
        model_path.write_bytes(gltf_bytes)
        digest = hashlib.sha256(gltf_bytes).hexdigest()
        model_metadata = {
            "manifestId": self.asset_id,
            "sourcePage": self.source,
            "license": self.license,
            "format": "2K glTF",
            "retrievedAtUtc": "2026-12-30T00:00:00Z",
            "totalBytes": len(gltf_bytes),
            "files": [{"path": "shelves.gltf", "sizeBytes": len(gltf_bytes), "sha256": digest}],
            "inspection": {"meshCount": 1, "triangleCountEstimate": 12},
        }
        (self.asset_dir / "asset-metadata.json").write_text(json.dumps(model_metadata), encoding="utf-8")
        self.manifest["assets"][0]["assetKind"] = "model"
        self.manifest["assets"][0].pop("requiredMaps", None)
        asset = self.record()["assets"][0]
        self.assertEqual(asset["downloadStatus"], "acquired-and-sha256-verified")
        self.assertEqual(asset["committedFiles"][0]["path"], "shelves.gltf")
        self.assertEqual(asset["productionApproval"], "pending-in-engine-review")

    def test_model_requires_gltf_mesh_and_triangle_inspection(self):
        gltf_bytes = b'{"asset":{"version":"2.0"}}'
        (self.asset_dir / "shelves.gltf").write_bytes(gltf_bytes)
        model_metadata = {
            "manifestId": self.asset_id,
            "sourcePage": self.source,
            "license": self.license,
            "format": "2K glTF",
            "retrievedAtUtc": "2026-12-30T00:00:00Z",
            "totalBytes": len(gltf_bytes),
            "files": [{"path": "shelves.gltf", "sizeBytes": len(gltf_bytes), "sha256": hashlib.sha256(gltf_bytes).hexdigest()}],
            "inspection": {"meshCount": 0, "triangleCountEstimate": 0},
        }
        (self.asset_dir / "asset-metadata.json").write_text(json.dumps(model_metadata), encoding="utf-8")
        self.manifest["assets"][0]["assetKind"] = "model"
        self.manifest["assets"][0].pop("requiredMaps", None)
        with self.assertRaisesRegex(ValueError, "did not report meshes and triangles"):
            self.record()

    def test_rejects_map_set_mismatch(self):
        self.manifest["assets"][0]["requiredMaps"] = ["ao"]
        with self.assertRaisesRegex(ValueError, "map set"):
            self.record()


if __name__ == "__main__":
    unittest.main()
