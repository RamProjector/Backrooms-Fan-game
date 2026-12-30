#!/usr/bin/env python3
"""Record downloaded asset metadata and binary commit provenance in asset-manifest.json."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tools" / "assets" / "asset-manifest.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def safe_rel(value: str) -> PurePosixPath:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise ValueError(f"Unsafe relative path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"Unsafe relative path: {value!r}")
    if ":" in path.parts[0]:
        raise ValueError(f"Drive-qualified path is not allowed: {value!r}")
    return path


def record_acquisitions(manifest: dict, root: Path, asset_ids: list[str], binary_commit: str) -> dict:
    if not isinstance(binary_commit, str) or not SHA256_RE.fullmatch(binary_commit):
        raise ValueError("binary commit must be a full 64-character SHA-256 Git commit ID")
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        raise ValueError("manifest assets must be a list")
    matches = {asset.get("id"): asset for asset in assets if isinstance(asset, dict)}
    if len(asset_ids) != len(set(asset_ids)):
        raise ValueError("duplicate manifest asset IDs supplied")
    missing = sorted(set(asset_ids) - set(matches))
    if missing:
        raise ValueError(f"manifest does not contain requested asset IDs: {missing}")

    for asset_id in asset_ids:
        asset = matches[asset_id]
        if asset.get("downloadStatus") == "acquired-and-sha256-verified":
            raise ValueError(f"{asset_id}: refusing to overwrite an already acquired manifest entry")
        asset_kind = asset.get("assetKind")
        if asset_kind not in {"material", "model"} or asset.get("license") != "CC0 1.0":
            raise ValueError(f"{asset_id}: only reviewed CC0 material/model entries may be recorded by this tool")

        asset_dir = safe_rel(asset.get("assetDirectory"))
        asset_root = root.joinpath(*asset_dir.parts)
        metadata_path = asset_root / "asset-metadata.json"
        license_path = asset_root / "ASSET_LICENSES.md"
        if not metadata_path.is_file() or not license_path.is_file():
            raise ValueError(f"{asset_id}: asset metadata or license record is missing")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("manifestId") != asset_id:
            raise ValueError(f"{asset_id}: metadata manifestId mismatch")
        if metadata.get("sourcePage") != asset.get("sourcePage"):
            raise ValueError(f"{asset_id}: sourcePage mismatch")
        if metadata.get("license") != asset.get("license"):
            raise ValueError(f"{asset_id}: license mismatch")
        expected_format = "2K JPG PBR maps" if asset_kind == "material" else "2K glTF"
        if metadata.get("format") != expected_format:
            raise ValueError(f"{asset_id}: unexpected or unapproved {asset_kind} format; expected {expected_format!r}")
        license_text = license_path.read_text(encoding="utf-8")
        if asset["sourcePage"] not in license_text or asset["license"] not in license_text:
            raise ValueError(f"{asset_id}: license record does not include its source and license")

        records = metadata.get("files")
        if not isinstance(records, list) or not records:
            raise ValueError(f"{asset_id}: metadata file list is empty")
        committed = []
        names = set()
        for item in records:
            if not isinstance(item, dict):
                raise ValueError(f"{asset_id}: malformed metadata file record")
            rel = safe_rel(item.get("path"))
            if str(rel) in names:
                raise ValueError(f"{asset_id}: duplicate material map path: {rel}")
            names.add(str(rel))
            path = asset_root.joinpath(*rel.parts)
            if not path.is_file() or path.stat().st_size != item.get("sizeBytes"):
                raise ValueError(f"{asset_id}: file size/existence verification failed: {rel}")
            digest = item.get("sha256")
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                raise ValueError(f"{asset_id}: invalid SHA-256 in metadata: {rel}")
            committed_record = {
                "path": str(rel),
                "sizeBytes": item["sizeBytes"],
                "sha256": digest,
            }
            if item.get("providerMd5"):
                committed_record["providerMd5"] = item["providerMd5"]
            committed.append(committed_record)

        total_bytes = sum(item["sizeBytes"] for item in committed)
        if metadata.get("totalBytes") != total_bytes:
            raise ValueError(f"{asset_id}: totalBytes does not equal the sum of file sizes")
        if asset_kind == "material":
            expected_maps = set(asset.get("requiredMaps") or [])
            actual_maps = {item.get("map") for item in records}
            if expected_maps and actual_maps != expected_maps:
                raise ValueError(f"{asset_id}: downloaded map set does not match the reviewed request")
        else:
            inspection = metadata.get("inspection") or {}
            if not isinstance(inspection, dict) or inspection.get("meshCount", 0) <= 0 or inspection.get("triangleCountEstimate", 0) <= 0:
                raise ValueError(f"{asset_id}: model glTF inspection did not report meshes and triangles")
            if not any(str(item.get("path", "")).lower().endswith(".gltf") for item in records):
                raise ValueError(f"{asset_id}: model package is missing its glTF root")

        asset.update({
            "downloadStatus": "acquired-and-sha256-verified",
            "downloadedAtUtc": metadata.get("retrievedAtUtc"),
            "downloadedBytes": total_bytes,
            "binaryAssetCommit": binary_commit,
            "metadataFile": "asset-metadata.json",
            "licenseFile": "ASSET_LICENSES.md",
            "committedFiles": committed,
        })
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit-sha", required=True)
    parser.add_argument("--asset-id", action="append", required=True)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    updated = record_acquisitions(manifest, args.root, args.asset_id, args.commit_sha)
    temp = args.manifest.with_suffix(args.manifest.suffix + ".tmp")
    temp.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    temp.replace(args.manifest)
    print(f"Recorded {len(args.asset_id)} acquired material(s) at binary commit {args.commit_sha}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Acquisition manifest update failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
