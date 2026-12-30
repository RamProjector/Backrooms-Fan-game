"""Offline tests for the selected Level 1 Poly Haven PBR material acquisition."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import acquire_level1_concrete_materials as acquirer


def map_record(data: bytes, url: str) -> dict:
    return {"url": url, "size": len(data), "md5": acquirer.md5_bytes(data)}


def fake_jpeg(label: bytes) -> bytes:
    return b"\xff\xd8\xff" + label + b"\xff\xd9"


class Level1ConcreteMaterialTests(unittest.TestCase):
    def setUp(self):
        self.asset = {
            "manifestId": "polyhaven-concrete-test",
            "providerAssetId": "concrete_test",
            "name": "Concrete Test",
            "sourcePage": "https://polyhaven.com/a/concrete_test",
            "targetDirectory": "public/assets/level-1/concrete_test",
            "license": "CC0 1.0",
            "requiredMaps": sorted(acquirer.EXPECTED_MAPS),
            "intendedUse": "Test-only concrete surface.",
        }
        self.map_bytes = {key: fake_jpeg(key.encode("ascii")) for key in self.asset["requiredMaps"]}
        self.file_tree = {
            key: {
                "2k": {"jpg": map_record(data, f"https://dl.polyhaven.org/{key}_2k.jpg")},
                "4k": {"jpg": {"url": f"https://dl.polyhaven.org/{key}_4k.jpg", "size": 999}},
            }
            for key, data in self.map_bytes.items()
        }
        self.info = {
            "type": 1,
            "name": "Concrete Test",
            "description": "Test surface",
            "authors": {"Test Artist": "All"},
            "dimensions": [300, 300],
            "category": "Concrete",
            "tags": ["grey", "worn"],
        }

    def test_request_loads_reviewed_2k_cc0_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "request.json"
            request = {"schemaVersion": 1, "resolution": "2K", "format": "jpg", "assets": [self.asset]}
            path.write_text(json.dumps(request), encoding="utf-8")
            self.assertEqual(len(acquirer.load_request(path)["assets"]), 1)

    def test_request_rejects_unreviewed_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "request.json"
            asset = dict(self.asset, license="Unknown")
            path.write_text(json.dumps({
                "schemaVersion": 1, "resolution": "2K", "format": "jpg", "assets": [asset]
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                acquirer.load_request(path)

    def test_selects_only_required_2k_jpg_maps(self):
        plan = acquirer.select_2k_jpg_maps(self.file_tree, self.asset["requiredMaps"])
        self.assertEqual({x["map"] for x in plan}, acquirer.EXPECTED_MAPS)
        self.assertTrue(all("_4k" not in x["metadata"]["url"] for x in plan))

    def test_missing_required_map_fails_without_fallback(self):
        tree = dict(self.file_tree)
        del tree["nor_gl"]
        with self.assertRaisesRegex(ValueError, "Required 2K JPG map"):
            acquirer.select_2k_jpg_maps(tree, self.asset["requiredMaps"])
    def test_title_case_polyhaven_api_map_keys_are_normalized(self):
        aliases = {
            "ao": "AO",
            "arm": "arm",
            "diff": "Diffuse",
            "disp": "Displacement",
            "nor_gl": "nor_gl",
            "rough": "Rough",
        }
        title_case_tree = {aliases[name]: record for name, record in self.file_tree.items()}
        plan = acquirer.select_2k_jpg_maps(title_case_tree, self.asset["requiredMaps"])
        self.assertEqual({item["map"] for item in plan}, acquirer.EXPECTED_MAPS)
        self.assertEqual({item["apiMap"] for item in plan}, set(aliases.values()))

    def test_insecure_download_host_is_rejected_during_selection(self):
        tree = dict(self.file_tree)
        tree["diff"] = {"2k": {"jpg": {"url": "http://evil.example/color.jpg"}}}
        with self.assertRaises(ValueError):
            acquirer.select_2k_jpg_maps(tree, self.asset["requiredMaps"])
        with self.assertRaises(ValueError):
            acquirer.ensure_polyhaven_https("https://evil.example/color.jpg")

    def test_provider_map_size_and_md5_are_verified(self):
        data = fake_jpeg(b"one")
        record = map_record(data, "https://dl.polyhaven.org/map.jpg")
        self.assertEqual(acquirer.download_map_record(record, fetch_fn=lambda url, limit, accept: data), data)
        record["md5"] = "0" * 32
        with self.assertRaisesRegex(ValueError, "MD5 mismatch"):
            acquirer.download_map_record(record, fetch_fn=lambda url, limit, accept: data)

    def test_non_jpeg_content_is_rejected(self):
        data = b"not-a-jpeg"
        record = {"url": "https://dl.polyhaven.org/map.jpg", "size": len(data)}
        with self.assertRaisesRegex(ValueError, "not a valid JPEG"):
            acquirer.download_map_record(record, fetch_fn=lambda url, limit, accept: data)

    def test_stages_maps_metadata_and_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def fake_download(metadata):
                for key, data in self.map_bytes.items():
                    if metadata["url"].endswith(f"{key}_2k.jpg"):
                        return data
                raise AssertionError("Unexpected map URL")
            result = acquirer.acquire_one(self.info, self.file_tree, self.asset, download_fn=fake_download, root=root)
            target = root / self.asset["targetDirectory"]
            self.assertEqual(result["fileCount"], 6)
            self.assertTrue((target / "asset-metadata.json").is_file())
            self.assertTrue((target / "ASSET_LICENSES.md").is_file())
            self.assertEqual(len(list(target.glob("*.jpg"))), 6)
            saved = json.loads((target / "asset-metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["license"], "CC0 1.0")
            self.assertEqual({x["map"] for x in saved["files"]}, acquirer.EXPECTED_MAPS)

    def test_existing_asset_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / self.asset["targetDirectory"]
            target.mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                acquirer.acquire_one(self.info, self.file_tree, self.asset, root=root)

    def test_incorrect_asset_type_or_name_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "metadata mismatch"):
                acquirer.acquire_one(dict(self.info, type=2), self.file_tree, self.asset, root=root)


if __name__ == "__main__":
    unittest.main()
