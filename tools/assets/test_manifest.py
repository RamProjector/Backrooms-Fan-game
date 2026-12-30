"""Tests for the curated asset manifest validator."""
import importlib.util
import json
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("validate_manifest.py")
spec = importlib.util.spec_from_file_location("validate_manifest", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


class ManifestValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(module.MANIFEST.read_text(encoding="utf-8"))

    def test_repository_manifest_passes(self):
        module.validate(self.data)

    def test_all_asset_ids_are_unique(self):
        ids = [asset["id"] for asset in self.data["assets"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_sources_use_https_and_external_licenses_are_verified(self):
        for asset in self.data["assets"]:
            module.require_https(asset["sourcePage"], "sourcePage", asset["id"])
            self.assertTrue(asset.get("license"), f'{asset["id"]}: license/provenance description is required')
            if asset["provider"] == "project-authored":
                # Do not invent a third-party license URL for work authored
                # in this repository when the repository has no declared
                # distribution license. The source reference and provenance
                # description remain mandatory.
                self.assertNotIn("licenseUrl", asset)
            else:
                module.require_https(asset["licenseUrl"], "licenseUrl", asset["id"])

    def test_level_zero_carpet_candidate_is_present(self):
        carpet = next(a for a in self.data["assets"] if a["id"] == "ambientcg-carpet-016")
        self.assertIn("Level 0", carpet["intendedLevels"])

    def test_industrial_models_are_not_assigned_to_level_zero(self):
        industrial = [a for a in self.data["assets"] if a["id"].startswith("polyhaven-modular-")]
        self.assertTrue(industrial)
        for asset in industrial:
            self.assertNotIn("Level 0", asset["intendedLevels"])

    def test_unknown_provider_is_rejected(self):
        broken = json.loads(json.dumps(self.data))
        broken["assets"][0]["provider"] = "unknown-provider"
        with self.assertRaises(ValueError):
            module.validate(broken)

    def test_insecure_source_url_is_rejected(self):
        with self.assertRaises(ValueError):
            module.require_https("http://example.com/model", "sourcePage", "test-asset")


if __name__ == "__main__":
    unittest.main()
