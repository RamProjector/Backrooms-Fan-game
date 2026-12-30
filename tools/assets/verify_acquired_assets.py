#!/usr/bin/env python3
"""Verify every downloaded asset recorded as acquired in the repository manifest."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "tools" / "assets" / "asset-manifest.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
ACQUIRED_STATUS = "acquired-and-sha256-verified"


def safe_relative_path(value: str, context: str) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise ValueError(f"{context}: invalid relative path {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"{context}: unsafe relative path {value!r}")
    if ":" in path.parts[0]:
        raise ValueError(f"{context}: drive-qualified path is not allowed: {value!r}")
    return path


def resolve_tracked_file(root: Path, base: Path, relative: str, context: str) -> Path:
    safe = safe_relative_path(relative, context)
    base_resolved = base.resolve()
    candidate = base.joinpath(*safe.parts)

    current = base
    if current.is_symlink():
        raise ValueError(f"{context}: asset directory cannot be a symlink")
    for part in safe.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"{context}: symlinks are not allowed: {relative}")

    resolved = candidate.resolve()
    if not resolved.is_relative_to(base_resolved):
        raise ValueError(f"{context}: file escapes the asset directory: {relative}")
    if not resolved.is_file():
        raise ValueError(f"{context}: tracked file is missing: {relative}")
    return resolved


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _metadata_records(metadata: dict, context: str) -> dict[str, dict]:
    records = metadata.get("maps")
    name_key = "file"
    if records is None:
        records = metadata.get("files")
        name_key = "path"
    if not isinstance(records, list) or not records:
        raise ValueError(f"{context}: asset-metadata.json has no maps/files list")

    result: dict[str, dict] = {}
    for index, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f"{context}: metadata record {index} must be an object")
        name = item.get(name_key)
        safe_relative_path(name, f"{context}: metadata record {index}")
        if name in result:
            raise ValueError(f"{context}: duplicate metadata file record: {name}")
        result[name] = item
    return result


def validate_acquired_assets(manifest: dict, root: Path = ROOT) -> dict:
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise ValueError("manifest assets must be a list")

    acquired_count = 0
    file_count = 0
    total_bytes = 0
    seen_global_paths: set[str] = set()

    for index, asset in enumerate(assets):
        if not isinstance(asset, dict):
            raise ValueError(f"manifest asset {index} must be an object")
        asset_id = asset.get("id", f"assets[{index}]")
        status = asset.get("downloadStatus")
        committed = asset.get("committedFiles", [])

        if status != ACQUIRED_STATUS:
            if committed:
                raise ValueError(f"{asset_id}: committedFiles exist without acquired status")
            continue

        acquired_count += 1
        required = ("assetDirectory", "metadataFile", "licenseFile", "sourcePage",
                    "license", "downloadedAtUtc", "productionApproval",
                    "binaryAssetCommit")
        missing = [key for key in required if not asset.get(key)]
        if missing:
            raise ValueError(f"{asset_id}: missing acquisition fields: {', '.join(missing)}")
        if not isinstance(asset["binaryAssetCommit"], str) or not GIT_SHA_RE.fullmatch(asset["binaryAssetCommit"]):
            raise ValueError(f"{asset_id}: binaryAssetCommit must be a full 64-character commit SHA")
        if str(asset["productionApproval"]).lower().startswith("approved"):
            raise ValueError(f"{asset_id}: production approval must remain pending until in-engine review")
        if not isinstance(committed, list) or not committed:
            raise ValueError(f"{asset_id}: committedFiles must be a non-empty list")

        asset_dir_rel = safe_relative_path(asset["assetDirectory"], f"{asset_id}: assetDirectory")
        asset_dir = root.joinpath(*asset_dir_rel.parts)
        if asset_dir.is_symlink() or not asset_dir.is_dir():
            raise ValueError(f"{asset_id}: asset directory missing or is a symlink: {asset_dir_rel}")

        metadata_path = resolve_tracked_file(root, asset_dir, asset["metadataFile"], f"{asset_id}: metadata")
        license_path = resolve_tracked_file(root, asset_dir, asset["licenseFile"], f"{asset_id}: license")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("sourcePage") != asset["sourcePage"]:
            raise ValueError(f"{asset_id}: sourcePage does not match asset-metadata.json")
        if metadata.get("license") != asset["license"]:
            raise ValueError(f"{asset_id}: license does not match asset-metadata.json")

        license_text = license_path.read_text(encoding="utf-8")
        if asset["sourcePage"] not in license_text or asset["license"] not in license_text:
            raise ValueError(f"{asset_id}: license record does not include its source and license")

        expected: dict[str, dict] = {}
        for record_index, record in enumerate(committed):
            if not isinstance(record, dict):
                raise ValueError(f"{asset_id}: committedFiles[{record_index}] must be an object")
            name = record.get("path") or record.get("file")
            safe_relative_path(name, f"{asset_id}: committedFiles[{record_index}]")
            if name in expected:
                raise ValueError(f"{asset_id}: duplicate committed file record: {name}")
            if not isinstance(record.get("sizeBytes"), int) or record["sizeBytes"] <= 0:
                raise ValueError(f"{asset_id}: invalid sizeBytes for {name}")
            digest = record.get("sha256")
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                raise ValueError(f"{asset_id}: invalid SHA-256 for {name}")
            expected[name] = record

        actual_metadata = _metadata_records(metadata, asset_id)
        if set(expected) != set(actual_metadata):
            missing_metadata = sorted(set(expected) - set(actual_metadata))
            extra_metadata = sorted(set(actual_metadata) - set(expected))
            raise ValueError(
                f"{asset_id}: manifest/metadata file mismatch; "
                f"missing metadata={missing_metadata}; extra metadata={extra_metadata}"
            )

        for name, record in expected.items():
            metadata_record = actual_metadata[name]
            path = resolve_tracked_file(root, asset_dir, name, f"{asset_id}: binary")
            actual_size = path.stat().st_size
            if actual_size != record["sizeBytes"]:
                raise ValueError(
                    f"{asset_id}: size mismatch for {name}: expected {record['sizeBytes']}, got {actual_size}"
                )
            actual_hash = sha256_file(path)
            if actual_hash != record["sha256"]:
                raise ValueError(f"{asset_id}: SHA-256 mismatch for {name}")
            if metadata_record.get("sizeBytes") != actual_size:
                raise ValueError(f"{asset_id}: asset-metadata.json size mismatch for {name}")
            if metadata_record.get("sha256") != actual_hash:
                raise ValueError(f"{asset_id}: asset-metadata.json SHA-256 mismatch for {name}")

            repo_path = (asset_dir_rel / name).as_posix()
            if repo_path in seen_global_paths:
                raise ValueError(f"{asset_id}: duplicate repository asset path: {repo_path}")
            seen_global_paths.add(repo_path)
            file_count += 1
            total_bytes += actual_size

    return {
        "acquiredAssets": acquired_count,
        "verifiedFiles": file_count,
        "verifiedBytes": total_bytes,
    }


def main() -> int:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        result = validate_acquired_assets(manifest)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Asset integrity validation failed: {exc}", file=sys.stderr)
        return 1

    print(
        "Acquired assets verified: "
        f"{result['acquiredAssets']} packages, "
        f"{result['verifiedFiles']} binary files, "
        f"{result['verifiedBytes']:,} bytes."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
