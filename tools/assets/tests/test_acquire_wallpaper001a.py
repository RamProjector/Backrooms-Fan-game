"""Tests for the Wallpaper001A acquisition script; no network calls are made."""
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import acquire_wallpaper001a as acquirer


class Wallpaper001AAcquisitionTests(unittest.TestCase):
    def test_safe_member_paths(self):
        self.assertTrue(acquirer.is_safe_member("Wallpaper001A_2K-JPG_Color.jpg"))
        self.assertFalse(acquirer.is_safe_member("../escape.jpg"))
        self.assertFalse(acquirer.is_safe_member("/absolute.jpg"))

    def test_only_expected_2k_jpegs_selected(self):
        self.assertTrue(acquirer.is_wallpaper001a_2k_map("Wallpaper001A_2K-JPG_Color.jpg"))
        self.assertTrue(acquirer.is_wallpaper001a_2k_map("folder/Wallpaper001A_2K-JPG_NormalGL.jpeg"))
        self.assertFalse(acquirer.is_wallpaper001a_2k_map("Wallpaper001A_1K-JPG_Color.jpg"))
        self.assertFalse(acquirer.is_wallpaper001a_2k_map("Other_2K-JPG_Color.jpg"))
        self.assertFalse(acquirer.is_wallpaper001a_2k_map("Wallpaper001A_2K-JPG_Color.png"))
        self.assertFalse(acquirer.is_wallpaper001a_2k_map("Wallpaper001A_2K-JPG_NormalDX.jpg"))

    def test_archive_extraction_writes_maps_and_hash_metadata(self):
        jpeg = b"\xff\xd8\xff" + b"mock-jpeg-bytes"
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("Wallpaper001A_2K-JPG_Color.jpg", jpeg)
            archive.writestr("Wallpaper001A_1K-JPG_Color.jpg", jpeg)
        asset = {
            "id": "ambientcg-wallpaper-001a",
            "name": "Wallpaper 001 A",
            "sourcePage": "https://ambientcg.com/view?id=Wallpaper001A",
            "downloadUrl": "https://ambientcg.com/get?file=Wallpaper001A_2K-JPG.zip",
            "license": "CC0 1.0 Universal",
            "licenseUrl": "https://docs.ambientcg.com/license/",
        }
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "wallpaper001a"
            result = acquirer.verify_and_stage(output.getvalue(), asset, target)
            self.assertEqual(len(result["maps"]), 1)
            self.assertTrue((target / "Wallpaper001A_2K-JPG_Color.jpg").is_file())
            metadata = json.loads((target / "asset-metadata.json").read_text())
            self.assertEqual(metadata["maps"][0]["sha256"], acquirer.sha256_bytes(jpeg))

    def test_existing_target_is_not_overwritten(self):
        asset = {
            "id": "ambientcg-wallpaper-001a",
            "name": "Wallpaper 001 A",
            "sourcePage": "https://ambientcg.com/view?id=Wallpaper001A",
            "downloadUrl": "https://ambientcg.com/get?file=Wallpaper001A_2K-JPG.zip",
            "license": "CC0 1.0 Universal",
            "licenseUrl": "https://docs.ambientcg.com/license/",
        }
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "wallpaper001a"
            target.mkdir()
            with self.assertRaises(FileExistsError):
                acquirer.verify_and_stage(b"not a zip", asset, target)


if __name__ == "__main__":
    unittest.main()
