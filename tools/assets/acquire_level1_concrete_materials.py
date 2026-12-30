#!/usr/bin/env python3
"""Acquire selected Poly Haven 2K JPG PBR maps for Level 1 concrete materials."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
REQUEST_PATH = ROOT / "tools" / "assets" / "level1-concrete-materials-request.json"
API_ROOT = "https://api.polyhaven.com"
LICENSE_URL = "https://polyhaven.com/license"
USER_AGENT = "BackroomsFanGameAssetPipeline/1.0 (https://github.com/RamProjector/Backrooms-Fan-game; Level 1 PBR material acquisition)"
MAX_FILE_BYTES = 96 * 1024 * 1024
MAX_TOTAL_BYTES = 384 * 1024 * 1024
EXPECTED_MAPS = {"ao", "arm", "diff", "disp", "nor_gl", "rough"}
API_MAP_ALIASES = {
    "ao": ("AO", "ao"),
    "arm": ("arm", "ARM", "AO/Rough/Metal"),
    "diff": ("Diffuse", "diff"),
    "disp": ("Displacement", "disp"),
    "nor_gl": ("nor_gl", "Normal (GL)"),
    "rough": ("Rough", "rough"),
}


def safe_relative_path(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        raise ValueError(f"Unsafe asset path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"Unsafe asset path: {name!r}")
    if ":" in path.parts[0]:
        raise ValueError(f"Drive-qualified asset path is not allowed: {name!r}")
    return path


def ensure_polyhaven_https(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    allowed = (
        host in {"polyhaven.com", "polyhaven.org"}
        or host.endswith(".polyhaven.com")
        or host.endswith(".polyhaven.org")
    )
    if parsed.scheme != "https" or not allowed:
        raise ValueError(f"Unexpected or insecure Poly Haven URL: {url!r}")


def fetch_bytes(url: str, max_bytes: int, accept: str = "*/*") -> bytes:
    ensure_polyhaven_https(url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(request, timeout=60) as response:
        ensure_polyhaven_https(response.geturl())
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise ValueError(f"Response exceeds size limit: {length} bytes.")
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("Response exceeded download size limit.")
    return data


def fetch_json(url: str) -> dict:
    raw = fetch_bytes(url, 8 * 1024 * 1024, "application/json")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid JSON from Poly Haven API: {url}") from exc
    if not isinstance(value, dict):
        raise ValueError("Poly Haven API response must be a JSON object.")
    return value


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def load_request(path: Path = REQUEST_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 1 or data.get("resolution") != "2K" or data.get("format") != "jpg":
        raise ValueError("Unsupported material acquisition request. Only reviewed 2K JPG requests are allowed.")
    assets = data.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("Request must contain a non-empty assets list.")
    ids = set()
    targets = set()
    for asset in assets:
        if not isinstance(asset, dict):
            raise ValueError("Each requested asset must be an object.")
        required = ("manifestId", "providerAssetId", "name", "sourcePage", "targetDirectory", "license", "requiredMaps", "intendedUse")
        missing = [key for key in required if not asset.get(key)]
        if missing:
            raise ValueError(f"Asset request is missing fields: {', '.join(missing)}")
        if asset["manifestId"] in ids or asset["providerAssetId"] in ids:
            raise ValueError("Duplicate asset identifier in request.")
        ids.update({asset["manifestId"], asset["providerAssetId"]})
        target = str(safe_relative_path(asset["targetDirectory"]))
        if target in targets:
            raise ValueError(f"Duplicate target directory: {target}")
        targets.add(target)
        if asset["license"] != "CC0 1.0":
            raise ValueError(f"{asset['manifestId']}: unexpected or unreviewed license.")
        if asset["requiredMaps"] != sorted(set(asset["requiredMaps"])) or set(asset["requiredMaps"]) != EXPECTED_MAPS:
            raise ValueError(f"{asset['manifestId']}: requiredMaps must be exactly {sorted(EXPECTED_MAPS)}.")
        if asset["sourcePage"] != f"https://polyhaven.com/a/{asset['providerAssetId']}":
            raise ValueError(f"{asset['manifestId']}: sourcePage does not match the Poly Haven asset ID.")
    return data


def select_2k_jpg_maps(file_tree: dict, required_maps: list[str]) -> list[dict]:
    if not isinstance(file_tree, dict):
        raise ValueError("Poly Haven texture file tree must be an object.")
    plan = []
    for map_name in required_maps:
        api_key = next((key for key in API_MAP_ALIASES.get(map_name, (map_name,)) if key in file_tree), None)
        if api_key is None:
            raise ValueError(
                f"Required 2K JPG map {map_name!r} is unavailable; "
                f"API map keys returned: {sorted(file_tree.keys())}"
            )
        branch = file_tree.get(api_key, {})
        try:
            record = branch["2k"]["jpg"]
        except (KeyError, TypeError) as exc:
            resolution = branch.get("2k", {}) if isinstance(branch, dict) else {}
            available = sorted(resolution.keys()) if isinstance(resolution, dict) else []
            raise ValueError(
                f"Required 2K JPG map {map_name!r} (API key {api_key!r}) is unavailable; "
                f"formats found: {available}"
            ) from exc
        if not isinstance(record, dict) or not isinstance(record.get("url"), str):
            raise ValueError(f"Malformed Poly Haven map record: {map_name} (API key {api_key})")
        ensure_polyhaven_https(record["url"])
        url_path = urllib.parse.urlparse(record["url"]).path
        file_name = urllib.parse.unquote(url_path.rsplit("/", 1)[-1])
        rel = safe_relative_path(file_name)
        if rel.suffix.lower() not in {".jpg", ".jpeg"}:
            raise ValueError(f"2K JPG endpoint returned an unexpected file: {file_name}")
        plan.append({"map": map_name, "apiMap": api_key, "path": str(rel), "metadata": record})
    if len({item["path"] for item in plan}) != len(plan):
        raise ValueError("Poly Haven returned duplicate map filenames.")
    return plan


def download_map_record(metadata: dict, fetch_fn=fetch_bytes) -> bytes:
    url = metadata.get("url")
    if not isinstance(url, str):
        raise ValueError("Poly Haven map record is missing its URL.")
    expected_size = metadata.get("size")
    if expected_size is not None and (
        not isinstance(expected_size, int) or expected_size <= 0 or expected_size > MAX_FILE_BYTES
    ):
        raise ValueError(f"Invalid or excessive file size: {expected_size!r}")
    limit = min(MAX_FILE_BYTES, expected_size if expected_size else MAX_FILE_BYTES)
    data = fetch_fn(url, limit, "image/jpeg,*/*")
    if expected_size is not None and len(data) != expected_size:
        raise ValueError(f"Size mismatch for {url}: expected {expected_size}, received {len(data)}.")
    if not data.startswith(b"\xff\xd8\xff"):
        raise ValueError(f"Downloaded map is not a valid JPEG: {url}")
    expected_md5 = metadata.get("md5")
    if expected_md5 and md5_bytes(data).lower() != expected_md5.lower():
        raise ValueError(f"Poly Haven MD5 mismatch for {url}.")
    return data


def acquire_one(info: dict, file_tree: dict, asset: dict, download_fn=download_map_record, root: Path = ROOT) -> dict:
    asset_id = asset["providerAssetId"]
    if info.get("type") != 1 or info.get("name") != asset["name"]:
        raise ValueError(
            f"Poly Haven metadata mismatch for {asset_id}: name={info.get('name')!r}, type={info.get('type')!r}"
        )
    if not isinstance(info.get("authors") or {}, dict):
        raise ValueError(f"{asset_id}: malformed author credits.")
    plan = select_2k_jpg_maps(file_tree, asset["requiredMaps"])
    expected_total = sum(item["metadata"].get("size", 0) or 0 for item in plan)
    if expected_total > MAX_TOTAL_BYTES:
        raise ValueError(f"{asset_id}: package exceeds total size limit: {expected_total} bytes.")

    target = root.joinpath(*safe_relative_path(asset["targetDirectory"]).parts)
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing asset directory: {target}")
    stage = target.with_name(target.name + ".staging")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    records = []
    total = 0
    try:
        for item in plan:
            data = download_fn(item["metadata"])
            total += len(data)
            if total > MAX_TOTAL_BYTES:
                raise ValueError(f"{asset_id}: downloaded package exceeded total size limit.")
            rel = safe_relative_path(item["path"])
            output = stage.joinpath(*rel.parts)
            output.write_bytes(data)
            records.append({
                "path": str(rel),
                "map": item["map"],
                "sizeBytes": len(data),
                "providerSizeBytes": item["metadata"].get("size"),
                "providerMd5": item["metadata"].get("md5"),
                "md5": md5_bytes(data),
                "sha256": sha256_bytes(data),
                "sourceUrl": item["metadata"]["url"],
            })

        retrieved = datetime.now(timezone.utc).isoformat()
        authors = info.get("authors") or {}
        metadata = {
            "assetId": asset_id,
            "manifestId": asset["manifestId"],
            "name": info.get("name"),
            "description": info.get("description"),
            "provider": "Poly Haven",
            "providerAssetId": asset_id,
            "sourcePage": asset["sourcePage"],
            "apiInfoEndpoint": f"{API_ROOT}/info/{asset_id}",
            "apiFilesEndpoint": f"{API_ROOT}/files/{asset_id}",
            "license": "CC0 1.0",
            "licenseUrl": LICENSE_URL,
            "authorCredits": authors,
            "category": info.get("category"),
            "tags": info.get("tags", []),
            "dimensions": info.get("dimensions"),
            "retrievedAtUtc": retrieved,
            "format": "2K JPG PBR maps",
            "totalBytes": total,
            "fileCount": len(records),
            "files": records,
        }
        (stage / "asset-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

        credit_text = ", ".join(f"{name}: {role}" for name, role in authors.items()) or "Creator credits not supplied by API"
        lines = [
            f"{asset['name']} - license and integrity record",
            "",
            "Provider: Poly Haven",
            f"Source: {asset['sourcePage']}",
            "License: CC0 1.0",
            f"License details: {LICENSE_URL}",
            f"Creator credits: {credit_text}",
            f"API metadata: {API_ROOT}/info/{asset_id}",
            f"API files: {API_ROOT}/files/{asset_id}",
            f"Retrieved: {retrieved}",
            "Format: 2K JPG PBR maps",
            "",
            "Downloaded files and SHA-256:",
        ]
        for item in records:
            lines.append(f"{item['map']} | {item['path']} | {item['sizeBytes']:,} bytes | {item['sha256']}")
        lines.extend(["", asset["intendedUse"], "Production approval remains pending until in-engine scale, tiling, lighting, material response and performance review.", ""])
        (stage / "ASSET_LICENSES.md").write_text("\n".join(lines), encoding="utf-8")

        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage, target)
        return metadata
    except Exception:
        if stage.exists():
            shutil.rmtree(stage)
        raise


def acquire(request: dict, only_ids: set[str] | None = None, info_fn=fetch_json, files_fn=fetch_json, download_fn=download_map_record, root: Path = ROOT) -> list[dict]:
    if only_ids:
        available = {asset["manifestId"] for asset in request["assets"]}
        missing = only_ids - available
        if missing:
            raise ValueError(f"Requested asset IDs not present in request: {sorted(missing)}")
    results = []
    for asset in request["assets"]:
        if only_ids and asset["manifestId"] not in only_ids:
            continue
        asset_id = asset["providerAssetId"]
        info = info_fn(f"{API_ROOT}/info/{asset_id}")
        file_tree = files_fn(f"{API_ROOT}/files/{asset_id}")
        results.append(acquire_one(info, file_tree, asset, download_fn=download_fn, root=root))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, default=REQUEST_PATH)
    parser.add_argument("--asset-id", action="append", default=[], help="Manifest asset ID to acquire; may be repeated.")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    request = load_request(args.request)
    requested = set(args.asset_id)

    if args.dry_run:
        selected = [asset for asset in request["assets"] if not requested or asset["manifestId"] in requested]
        if requested and {asset["manifestId"] for asset in selected} != requested:
            raise ValueError("Unknown --asset-id supplied.")
        print(json.dumps({
            "provider": "Poly Haven",
            "resolution": request["resolution"],
            "format": request["format"],
            "assets": [{
                "manifestId": asset["manifestId"],
                "providerAssetId": asset["providerAssetId"],
                "infoEndpoint": f"{API_ROOT}/info/{asset['providerAssetId']}",
                "filesEndpoint": f"{API_ROOT}/files/{asset['providerAssetId']}",
                "targetDirectory": asset["targetDirectory"],
                "requiredMaps": asset["requiredMaps"],
            } for asset in selected],
        }, indent=2))
        return 0

    print(json.dumps(acquire(request, requested or None), indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Poly Haven Level 1 concrete material acquisition failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
