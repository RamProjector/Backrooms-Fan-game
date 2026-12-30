#!/usr/bin/env python3
"""Validate the checked-in Backrooms asset acquisition kit without network access."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "tools" / "assets" / "backrooms-asset-acquisition-kit.zip"
MANIFEST = ROOT / "tools" / "assets" / "asset-manifest.json"
REQUIRED_ARCHIVE_FILES = {
    "README.md",
    "docs/ASSET_ACQUISITION.md",
    "tests/test_download_assets.py",
    "tools/assets/asset-manifest.json",
    "tools/assets/download_assets.py",
}
MAX_ARCHIVE_BYTES = 2 * 1024 * 1024


def fail(message: str) -> None:
    raise SystemExit(f"ASSET KIT VALIDATION FAILED: {message}")


def load_json_from_zip(archive: zipfile.ZipFile, member: str) -> dict:
    try:
        return json.loads(archive.read(member))
    except (KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        fail(f"cannot read valid JSON from {member}: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()

    if not args.archive.is_file():
        fail(f"missing archive: {args.archive}")
    if not args.manifest.is_file():
        fail(f"missing manifest: {args.manifest}")
    size = args.archive.stat().st_size
    if size <= 0 or size > MAX_ARCHIVE_BYTES:
        fail(f"archive size outside safe bounds: {size} bytes")

    digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    try:
        with zipfile.ZipFile(args.archive) as archive:
            bad_member = archive.testzip()
            if bad_member:
                fail(f"CRC failure in archive member: {bad_member}")

            files: set[str] = set()
            for info in archive.infolist():
                path = PurePosixPath(info.filename)
                if path.is_absolute() or ".." in path.parts:
                    fail(f"unsafe archive path: {info.filename}")
                if info.is_dir():
                    continue
                relative = path.parts[1:] if path.parts[0] == "backrooms-asset-acquisition-kit" else path.parts
                files.add(str(PurePosixPath(*relative)))
            missing = REQUIRED_ARCHIVE_FILES - files
            if missing:
                fail("missing required archive files: " + ", ".join(sorted(missing)))

            embedded = load_json_from_zip(archive, "backrooms-asset-acquisition-kit/tools/assets/asset-manifest.json")
            external = json.loads(args.manifest.read_text(encoding="utf-8"))
            if embedded != external:
                fail("standalone manifest differs from the manifest inside the toolkit ZIP")
    except zipfile.BadZipFile as exc:
        fail(f"invalid ZIP archive: {exc}")

    records = external.get("assets")
    if not isinstance(records, list) or not records:
        fail("manifest must contain a non-empty assets array")
    ids: list[str] = []
    for record in records:
        if not isinstance(record, dict):
            fail("every asset record must be an object")
        for key in ("id", "name", "provider", "sourcePage", "license", "licenseUrl", "assetKind", "intendedLevels", "decision"):
            if not record.get(key):
                fail(f"asset record is missing required field {key!r}: {record.get('id', '<unknown>')}")
        if not isinstance(record["intendedLevels"], list) or not record["intendedLevels"]:
            fail(f"asset {record['id']} has no intended levels")
        ids.append(record["id"])
    if len(ids) != len(set(ids)):
        fail("asset IDs are not unique")

    print(f"Archive valid: {size} bytes; SHA-256 {digest}")
    print(f"Manifest valid: {len(records)} unique asset records")
    print("Embedded and standalone manifests match.")

    kit_root = Path("/tmp/backrooms-asset-kit-ci")
    if kit_root.exists():
        shutil.rmtree(kit_root)
    kit_root.mkdir(parents=True)
    with zipfile.ZipFile(args.archive) as archive:
        archive.extractall(kit_root)
    package = kit_root / "backrooms-asset-acquisition-kit"
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(package / "tests"), "-v"], check=True)
    downloader = package / "tools" / "assets" / "download_assets.py"
    manifest = package / "tools" / "assets" / "asset-manifest.json"
    subprocess.run([sys.executable, "-m", "py_compile", str(downloader)], check=True)
    subprocess.run([sys.executable, str(downloader), "--manifest", str(manifest), "--list"], check=True)
    subprocess.run([sys.executable, str(downloader), "--manifest", str(manifest), "--dry-run"], check=True)
    print("All offline asset-kit checks passed. Live downloads were intentionally not attempted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
