#!/usr/bin/env python3
"""Download, verify, and stage the Level 0 Wallpaper001A 2K PBR maps from ambientCG."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tools" / "assets" / "asset-manifest.json"
DEFAULT_TARGET = ROOT / "public" / "assets" / "level-0" / "wallpaper001a"
USER_AGENT = "BackroomsFanGameAssetAcquirer/1.0 (CC0 asset retrieval; project tool)"
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_EXPANDED_BYTES = 512 * 1024 * 1024


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and "" not in path.parts


def is_wallpaper001a_2k_map(name: str) -> bool:
    path = PurePosixPath(name)
    base = path.name.lower()
    return (
        path.suffix.lower() in {".jpg", ".jpeg"}
        and base.startswith("wallpaper001a_2k-jpg_")
        and not base.endswith("_preview.jpg")
        and not base.endswith("_normaldx.jpg")
    )


def load_asset(manifest_path: Path, asset_id: str) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for item in data.get("assets", []):
        if item.get("id") == asset_id:
            return item
    raise ValueError(f"asset id not present in manifest: {asset_id}")


def download_archive(url: str, max_bytes: int) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/zip,application/octet-stream,*/*"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise ValueError(f"archive exceeds configured limit: {length} bytes")
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("archive exceeded configured download limit")
    if not data.startswith(b"PK\x03\x04"):
        raise ValueError("provider response is not a ZIP archive")
    return data


def verify_and_stage(archive_bytes: bytes, asset: dict, target: Path) -> dict:
    if target.exists():
        raise FileExistsError(f"target already exists; refusing to overwrite: {target}")
    archive_hash = sha256_bytes(archive_bytes)
    stage = target.with_name(target.name + ".staging")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    maps: list[dict] = []
    expanded = 0
    try:
        with tempfile.NamedTemporaryFile(suffix=".zip") as temp:
            temp.write(archive_bytes)
            temp.flush()
            with zipfile.ZipFile(temp.name) as archive:
                bad = archive.testzip()
                if bad:
                    raise ValueError(f"ZIP CRC check failed: {bad}")
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    if not is_safe_member(info.filename):
                        raise ValueError(f"unsafe archive member path: {info.filename}")
                    if (info.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ValueError(f"symbolic link not allowed in archive: {info.filename}")
                    expanded += info.file_size
                    if expanded > MAX_EXPANDED_BYTES:
                        raise ValueError("archive expanded-size limit exceeded")
                    if not is_wallpaper001a_2k_map(info.filename):
                        continue
                    raw = archive.read(info)
                    if len(raw) < 4 or raw[:3] != b"\xff\xd8\xff":
                        raise ValueError(f"selected map is not a valid JPEG: {info.filename}")
                    filename = PurePosixPath(info.filename).name
                    output = stage / filename
                    if output.exists():
                        raise ValueError(f"duplicate map filename in archive: {filename}")
                    output.write_bytes(raw)
                    maps.append({"file": filename, "sizeBytes": len(raw), "sha256": sha256_bytes(raw)})
        if not maps:
            raise ValueError("no Wallpaper001A 2K JPEG PBR maps were found; archive entries: " + "; ".join(archive.namelist()))
        maps.sort(key=lambda x: x["file"])
        metadata = {
            "assetId": asset["id"],
            "name": asset["name"],
            "provider": "ambientCG",
            "sourcePage": asset["sourcePage"],
            "downloadUrl": asset["downloadUrl"],
            "license": asset["license"],
            "licenseUrl": asset["licenseUrl"],
            "retrievedAtUtc": datetime.now(timezone.utc).isoformat(),
            "archiveSizeBytes": len(archive_bytes),
            "archiveSha256": archive_hash,
            "maps": maps,
        }
        (stage / "asset-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        lines = [
            "# Wallpaper 001 A — asset license and integrity record",
            "",
            "- Provider: ambientCG",
            f"- Source: {asset['sourcePage']}",
            f"- License: {asset['license']}",
            f"- License details: {asset['licenseUrl']}",
            f"- Downloaded: {metadata['retrievedAtUtc']}",
            f"- Source archive SHA-256: `{archive_hash}`",
            "",
            "## Included 2K JPEG maps",
            "",
            "| File | Size | SHA-256 |",
            "|---|---:|---|",
        ]
        for item in maps:
            lines.append(f"| `{item['file']}` | {item['sizeBytes']:,} bytes | `{item['sha256']}` |")
        lines.extend(["", "Maps were selected from the official Wallpaper001A 2K JPG package. Review the in-engine scale, tiling, roughness response, and lighting before declaring the material production-approved.", ""])
        (stage / "ASSET_LICENSES.md").write_text("\n".join(lines), encoding="utf-8")
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage, target)
        return metadata
    except Exception:
        if stage.exists():
            shutil.rmtree(stage)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--max-download-mb", type=int, default=256)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    asset = load_asset(args.manifest, "ambientcg-wallpaper-001a")
    if asset.get("provider") != "ambientcg" or "CC0" not in asset.get("license", ""):
        raise ValueError("Wallpaper001A manifest record does not meet provider/license policy")
    if not asset.get("downloadUrl", "").startswith("https://"):
        raise ValueError("Wallpaper001A download URL must use HTTPS")
    if args.dry_run:
        print(json.dumps({"asset": asset["id"], "url": asset["downloadUrl"], "target": str(args.target), "maxDownloadBytes": args.max_download_mb * 1024 * 1024}, indent=2))
        return 0

    archive = download_archive(asset["downloadUrl"], args.max_download_mb * 1024 * 1024)
    result = verify_and_stage(archive, asset, args.target)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"asset acquisition failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
