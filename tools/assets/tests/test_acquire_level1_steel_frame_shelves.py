"""Offline tests for Poly Haven Steel Frame Shelves 01 acquisition."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import acquire_level1_steel_frame_shelves as acquirer


def file_record(data: bytes, url: str) -> dict:
    return {"url": url, "size": len(data), "md5": acquirer.md5_bytes(data)}


class Level1SteelFrameShelvesTests(unittest.TestCase):

    def test_request_is_pinned_to_the_reviewed_candidate_and_2k_gltf(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            request = {
                "schemaVersion": 1,
                "assetId": "polyhaven-level1-steel-frame-shelves-01",
                "providerAssetId": "steel_frame_shelves_01",
                "resolution": "2K",
                "format": "gltf",
                "license": "CC0 1.0",
            }
            path.write_text(json.dumps(request), encoding="utf-8")
            self.assertEqual(acquirer.load_request(path)["providerAssetId"], "steel_frame_shelves_01")
            request["resolution"] = "8K"
            path.write_text(json.dumps(request), encoding="utf-8")
            with self.assertRaises(ValueError):
                acquirer.load_request(path)

    def test_selects_only_2k_gltf(self):
        package = {"url": "https://cdn.polyhaven.com/model.gltf", "md5": "abc", "size": 10, "include": {}}
        files = {"gltf": {"2k": {"gltf": package}, "4k": {"gltf": {"url": "https://cdn.polyhaven.com/4k.gltf"}}}}
        self.assertEqual(acquirer.select_2k_gltf_package(files), package)

    def test_missing_2k_gltf_fails_without_fallback(self):
        with self.assertRaises(ValueError):
            acquirer.select_2k_gltf_package({"gltf": {"1k": {"gltf": {"url": "https://cdn.polyhaven.com/1k.gltf"}}}})

    def test_safe_paths_reject_traversal_and_windows_paths(self):
        self.assertEqual(str(acquirer.safe_relative_path("textures/base color.jpg")), "textures/base color.jpg")
        for path in ("../escape.jpg", "/absolute.jpg", "C:/evil.jpg", "textures/../../escape.png", "bad\\path.jpg"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                acquirer.safe_relative_path(path)

    def test_only_https_polyhaven_hosts_are_allowed(self):
        acquirer.ensure_polyhaven_https("https://cdn.polyhaven.com/file.gltf")
        acquirer.ensure_polyhaven_https("https://dl.polyhaven.org/file/model.bin")
        for url in ("http://cdn.polyhaven.com/model.gltf", "https://evil.example/model.gltf"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                acquirer.ensure_polyhaven_https(url)

    def test_file_plan_contains_gltf_and_dependencies(self):
        package = {
            "url": "https://cdn.polyhaven.com/models/light.gltf",
            "include": {
                "light.bin": {"url": "https://cdn.polyhaven.com/models/light.bin"},
                "textures/diffuse.jpg": {"url": "https://cdn.polyhaven.com/models/diffuse.jpg"},
            },
        }
        plan = acquirer.make_file_plan(package)
        self.assertEqual({item["path"] for item in plan}, {"light.gltf", "light.bin", "textures/diffuse.jpg"})
        self.assertEqual(sum(item["role"] == "dependency" for item in plan), 2)

    def test_gltf_validation_checks_external_files_and_geometry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "light.bin").write_bytes(b"binary")
            (root / "light.jpg").write_bytes(b"image")
            gltf = {
                "asset": {"version": "2.0"},
                "scenes": [{"nodes": [0]}],
                "nodes": [{"mesh": 0}],
                "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
                "accessors": [{"count": 8}, {"count": 36}],
                "materials": [{"name": "metal"}],
                "images": [{"uri": "light.jpg"}],
                "buffers": [{"uri": "light.bin", "byteLength": 6}],
            }
            root_file = root / "light.gltf"
            root_file.write_text(json.dumps(gltf), encoding="utf-8")
            result = acquirer.validate_gltf(root_file, root)
            self.assertEqual(result["meshCount"], 1)
            self.assertEqual(result["triangleCountEstimate"], 12)
            self.assertEqual(set(result["externalDependencies"]), {"light.bin", "light.jpg"})

    def test_missing_gltf_dependency_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            root_file = root / "light.gltf"
            root_file.write_text(json.dumps({"asset": {"version": "2.0"}, "buffers": [{"uri": "../missing.bin"}]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                acquirer.validate_gltf(root_file, root)

    def test_package_download_stages_files_and_integrity_metadata(self):
        gltf_bytes = json.dumps({
            "asset": {"version": "2.0"},
            "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
            "accessors": [{"count": 36}],
            "materials": [{"name": "painted metal"}],
            "images": [{"uri": "textures/color.jpg"}],
        }).encode("utf-8")
        texture_bytes = b"verified-texture-data"
        package = {
            "url": "https://cdn.polyhaven.com/steel_frame_shelves_01.gltf",
            "md5": acquirer.md5_bytes(gltf_bytes),
            "size": len(gltf_bytes),
            "include": {
                "textures/color.jpg": file_record(texture_bytes, "https://cdn.polyhaven.com/textures/color.jpg")
            },
        }
        info = {
            "name": "Steel Frame Shelves 01",
            "description": "Optional shelf candidate",
            "authors": {"James Ray Cock": "All"},
            "type": 2,
        }

        def fake_download(record):
            return gltf_bytes if record is package else texture_bytes

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "steel_frame_shelves_01"
            result = acquirer.verify_and_stage(info, package, target, download_fn=fake_download)
            self.assertTrue((target / "steel_frame_shelves_01.gltf").is_file())
            self.assertTrue((target / "textures" / "color.jpg").is_file())
            self.assertTrue((target / "asset-metadata.json").is_file())
            self.assertTrue((target / "ASSET_LICENSES.md").is_file())
            self.assertEqual(result["fileCount"], 2)
            self.assertEqual(result["inspection"]["meshCount"], 1)

    def test_existing_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "existing"
            target.mkdir()
            with self.assertRaises(FileExistsError):
                acquirer.verify_and_stage({}, {"url": "https://cdn.polyhaven.com/file.gltf"}, target)


if __name__ == "__main__":
    unittest.main()
