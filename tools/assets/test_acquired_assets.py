"""Post-commit integrity tests for acquired assets."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("verify_acquired_assets.py")
SPEC = importlib.util.spec_from_file_location("verify_acquired_assets", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class AcquiredAssetIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.asset_dir = self.root / "public/assets/level-0/test-material"
        self.asset_dir.mkdir(parents=True)
        self.source_page = "https://assets.example.test/test-material"
        self.license = "CC0 1.0 Universal"
        self.data = b"deterministic-test-asset-bytes"
        (self.asset_dir / "Color.jpg").write_bytes(self.data)
        self.digest = hashlib.sha256(self.data).hexdigest()
        metadata = {
            "sourcePage": self.source_page,
            "license": self.license,
            "maps": [{
                "file": "Color.jpg",
                "sizeBytes": len(self.data),
                "sha256": self.digest,
            }],
        }
        (self.asset_dir / "asset-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        (self.asset_dir / "ASSET_LICENSES.md").write_text(
            f"Source: {self.source_page}\nLicense: {self.license}\n",
            encoding="utf-8",
        )
        self.asset = {
            "id": "test-material",
            "sourcePage": self.source_page,
            "license": self.license,
            "downloadStatus": MODULE.ACQUIRED_STATUS,
            "assetDirectory": "public/assets/level-0/test-material",
            "metadataFile": "asset-metadata.json",
            "licenseFile": "ASSET_LICENSES.md",
            "downloadedAtUtc": "2026-12-30T00:00:00Z",
            "productionApproval": "pending-in-engine-review",
            "binaryAssetCommit": "a" * 64,
            "committedFiles": [{
                "file": "Color.jpg",
                "sizeBytes": len(self.data),
                "sha256": self.digest,
            }],
        }

    def tearDown(self):
        self.temp.cleanup()

    def validate(self, asset=None):
        return MODULE.validate_acquired_assets(
            {"assets": [self.asset if asset is None else asset]},
            self.root,
        )

    def test_valid_material_is_verified(self):
        result = self.validate()
        self.assertEqual(result["acquiredAssets"], 1)
        self.assertEqual(result["verifiedFiles"], 1)
        self.assertEqual(result["verifiedBytes"], len(self.data))

    def test_unacquired_candidate_is_not_treated_as_a_binary(self):
        candidate = {"id": "not-downloaded", "downloadStatus": "candidate"}
        result = MODULE.validate_acquired_assets({"assets": [candidate]}, self.root)
        self.assertEqual(result["verifiedFiles"], 0)

    def test_missing_binary_is_rejected(self):
        (self.asset_dir / "Color.jpg").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.validate()

    def test_size_mismatch_is_rejected(self):
        self.asset["committedFiles"][0]["sizeBytes"] += 1
        with self.assertRaisesRegex(ValueError, "size mismatch"):
            self.validate()

    def test_sha256_mismatch_is_rejected(self):
        self.asset["committedFiles"][0]["sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.validate()

    def test_metadata_hash_mismatch_is_rejected(self):
        metadata_path = self.asset_dir / "asset-metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["maps"][0]["sha256"] = "c" * 64
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "metadata.json SHA-256 mismatch"):
            self.validate()

    def test_license_record_is_required(self):
        (self.asset_dir / "ASSET_LICENSES.md").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.validate()

    def test_manifest_and_metadata_file_sets_must_match(self):
        metadata_path = self.asset_dir / "asset-metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        metadata["maps"].append({
            "file": "unlisted.jpg",
            "sizeBytes": 1,
            "sha256": "d" * 64,
        })
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "file mismatch"):
            self.validate()

    def test_path_traversal_is_rejected(self):
        self.asset["committedFiles"][0]["file"] = "../outside.jpg"
        with self.assertRaisesRegex(ValueError, "unsafe relative path"):
            self.validate()

    def test_production_approval_cannot_be_claimed_by_acquisition(self):
        self.asset["productionApproval"] = "approved"
        with self.assertRaisesRegex(ValueError, "must remain pending"):
            self.validate()

    def test_model_file_records_support_nested_paths(self):
        textures = self.asset_dir / "textures"
        textures.mkdir()
        model_data = b"test-gltf-root"
        texture_data = b"test-texture"
        (self.asset_dir / "model.gltf").write_bytes(model_data)
        (textures / "albedo.jpg").write_bytes(texture_data)
        (self.asset_dir / "Color.jpg").unlink()
        records = []
        for name, raw in (("model.gltf", model_data), ("textures/albedo.jpg", texture_data)):
            records.append({
                "path": name,
                "sizeBytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            })
        metadata = {
            "sourcePage": self.source_page,
            "license": self.license,
            "files": records,
        }
        (self.asset_dir / "asset-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        self.asset["committedFiles"] = records
        result = self.validate()
        self.assertEqual(result["verifiedFiles"], 2)

    def test_sha1_length_commit_ids_are_rejected_for_this_repository(self):
        self.asset["binaryAssetCommit"] = "a" * 40
        with self.assertRaisesRegex(ValueError, "full 64-character commit SHA"):
            self.validate()

    def test_dot_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unsafe relative path"):
            MODULE.safe_relative_path(".", "test-path")

    def test_acquired_record_requires_provenance_fields(self):
        self.asset.pop("binaryAssetCommit")
        with self.assertRaisesRegex(ValueError, "missing acquisition fields"):
            self.validate()


if __name__ == "__main__":
    unittest.main()
