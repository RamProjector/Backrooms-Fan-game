#!/usr/bin/env python3
"""Acquire Poly Haven Steel Frame Shelves 01 as official 2K glTF plus dependencies."""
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
REQUEST_PATH = ROOT / "tools" / "assets" / "level1-steel-frame-shelves-request.json"
ASSET_ID = "steel_frame_shelves_01"
MANIFEST_ID = "polyhaven-level1-steel-frame-shelves-01"
ASSET_NAME = "Steel Frame Shelves 01"
API_ROOT = "https://api.polyhaven.com"
LICENSE_URL = "https://polyhaven.com/license"
USER_AGENT = "BackroomsFanGameAssetPipeline/1.0 (https://github.com/RamProjector/Backrooms-Fan-game; CC0 asset acquisition)"
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024


def load_request(path: Path = REQUEST_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schemaVersion") != 1 or data.get("assetId") != MANIFEST_ID:
        raise ValueError("Unsupported or unexpected Poly Haven acquisition request.")
    if data.get("providerAssetId") != ASSET_ID or data.get("resolution") != "2K" or data.get("format") != "gltf":
        raise ValueError("Only the reviewed CC0 Level 1 Steel Frame Shelves 01 2K glTF candidate is enabled; production use remains unapproved.")
    if data.get("license") != "CC0 1.0":
        raise ValueError("Unexpected license in the acquisition request.")
    return data


def safe_relative_path(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        raise ValueError(f"Unsafe dependency path: {name!r}")
    path = PurePosixPath(name)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError(f"Unsafe dependency path: {name!r}")
    if ":" in path.parts[0]:
        raise ValueError(f"Drive-qualified dependency path is not allowed: {name!r}")
    return path


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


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
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": accept},
    )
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


def select_2k_gltf_package(file_tree: dict) -> dict:
    try:
        package = file_tree["gltf"]["2k"]["gltf"]
    except (KeyError, TypeError) as exc:
        branch = file_tree.get("gltf")
        available = sorted(branch) if isinstance(branch, dict) else []
        raise ValueError(f"No 2K glTF package; available glTF resolutions: {available}") from exc
    if not isinstance(package, dict) or not package.get("url"):
        raise ValueError("Poly Haven 2K glTF record has no URL.")
    if not isinstance(package.get("include", {}), dict):
        raise ValueError("Poly Haven dependency list is malformed.")
    return package


def make_file_plan(package: dict) -> list[dict]:
    root_name = urllib.parse.unquote(
        urllib.parse.urlparse(package["url"]).path.rsplit("/", 1)[-1]
    )
    safe_relative_path(root_name)
    if not root_name.lower().endswith(".gltf"):
        raise ValueError(f"Expected a glTF JSON root file, found {root_name!r}.")
    plan = [{"path": root_name, "metadata": package, "role": "gltf"}]
    for name, metadata in (package.get("include") or {}).items():
        safe_relative_path(name)
        if not isinstance(metadata, dict) or not metadata.get("url"):
            raise ValueError(f"Malformed dependency record: {name!r}")
        plan.append({"path": name, "metadata": metadata, "role": "dependency"})
    names = [item["path"] for item in plan]
    if len(names) != len(set(names)):
        raise ValueError("Poly Haven package contains duplicate paths.")
    return plan


def download_file_record(metadata: dict) -> bytes:
    url = metadata.get("url")
    if not isinstance(url, str):
        raise ValueError("Poly Haven file record is missing its URL.")
    expected_size = metadata.get("size")
    if expected_size is not None and (
        not isinstance(expected_size, int)
        or expected_size < 0
        or expected_size > MAX_FILE_BYTES
    ):
        raise ValueError(f"Invalid or excessive file size: {expected_size!r}")
    limit = min(MAX_FILE_BYTES, expected_size if expected_size else MAX_FILE_BYTES)
    data = fetch_bytes(url, limit, "application/octet-stream,*/*")
    if expected_size is not None and len(data) != expected_size:
        raise ValueError(
            f"Size mismatch for {url}: expected {expected_size}, received {len(data)}."
        )
    expected_md5 = metadata.get("md5")
    if expected_md5 and md5_bytes(data).lower() != expected_md5.lower():
        raise ValueError(f"Poly Haven MD5 mismatch for {url}.")
    return data


def validate_gltf(root_file: Path, asset_root: Path) -> dict:
    try:
        gltf = json.loads(root_file.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Downloaded glTF root is invalid JSON: {exc}") from exc

    version = str(gltf.get("asset", {}).get("version", ""))
    if not version.startswith("2."):
        raise ValueError(f"Expected glTF 2.x, found {version!r}.")

    dependencies = []
    for group in ("buffers", "images"):
        for record in gltf.get(group, []):
            uri = record.get("uri")
            if not uri or uri.startswith("data:"):
                continue
            rel = safe_relative_path(urllib.parse.unquote(uri))
            if not asset_root.joinpath(*rel.parts).is_file():
                raise ValueError(f"glTF dependency is missing: {uri}")
            dependencies.append(str(rel))

    accessors = gltf.get("accessors", [])
    triangles = 0
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            if primitive.get("mode", 4) != 4:
                continue
            if "indices" in primitive:
                count = accessors[primitive["indices"]].get("count", 0)
            else:
                position = primitive.get("attributes", {}).get("POSITION")
                count = accessors[position].get("count", 0) if position is not None else 0
            triangles += count // 3

    return {
        "gltfVersion": version,
        "generator": gltf.get("asset", {}).get("generator"),
        "sceneCount": len(gltf.get("scenes", [])),
        "nodeCount": len(gltf.get("nodes", [])),
        "meshCount": len(gltf.get("meshes", [])),
        "materialCount": len(gltf.get("materials", [])),
        "imageCount": len(gltf.get("images", [])),
        "animationCount": len(gltf.get("animations", [])),
        "triangleCountEstimate": triangles,
        "externalDependencies": dependencies,
    }


def verify_and_stage(info: dict, package: dict, target: Path, download_fn=download_file_record) -> dict:
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing asset directory: {target}")

    plan = make_file_plan(package)
    expected_total = sum(item["metadata"].get("size", 0) or 0 for item in plan)
    if expected_total > MAX_TOTAL_BYTES:
        raise ValueError(f"Package exceeds total size limit: {expected_total} bytes.")

    stage = target.with_name(target.name + ".staging")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    records = []
    actual_total = 0

    try:
        root_file = None
        for item in plan:
            data = download_fn(item["metadata"])
            actual_total += len(data)
            if actual_total > MAX_TOTAL_BYTES:
                raise ValueError("Downloaded package exceeded total size limit.")
            rel = safe_relative_path(item["path"])
            output = stage.joinpath(*rel.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
            if item["role"] == "gltf":
                root_file = output
            records.append({
                "path": str(rel),
                "role": item["role"],
                "sizeBytes": len(data),
                "providerSizeBytes": item["metadata"].get("size"),
                "providerMd5": item["metadata"].get("md5"),
                "md5": md5_bytes(data),
                "sha256": sha256_bytes(data),
                "sourceUrl": item["metadata"]["url"],
            })

        if root_file is None:
            raise ValueError("Poly Haven package did not include a glTF root.")

        inspection = validate_gltf(root_file, stage)
        retrieved = datetime.now(timezone.utc).isoformat()
        authors = info.get("authors") or {}
        metadata = {
            "assetId": ASSET_ID,
            "manifestId": MANIFEST_ID,
            "name": info.get("name"),
            "description": info.get("description"),
            "provider": "Poly Haven",
            "providerAssetId": ASSET_ID,
            "sourcePage": f"https://polyhaven.com/a/{ASSET_ID}",
            "apiInfoEndpoint": f"{API_ROOT}/info/{ASSET_ID}",
            "apiFilesEndpoint": f"{API_ROOT}/files/{ASSET_ID}",
            "license": "CC0 1.0",
            "licenseUrl": LICENSE_URL,
            "authorCredits": authors,
            "category": info.get("category"),
            "tags": info.get("tags", []),
            "dimensions": info.get("dimensions"),
            "retrievedAtUtc": retrieved,
            "format": "2K glTF",
            "totalBytes": actual_total,
            "fileCount": len(records),
            "files": records,
            "inspection": inspection,
        }
        (stage / "asset-metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )

        credit_text = ", ".join(
            f"{name}: {role}" for name, role in authors.items()
        ) or "Creator credits not supplied by API"
        lines = [
            "Steel Frame Shelves 01 - license and integrity record",
            "",
            "Provider: Poly Haven",
            f"Source: https://polyhaven.com/a/{ASSET_ID}",
            "License: CC0 1.0",
            f"License details: {LICENSE_URL}",
            f"Creator credits: {credit_text}",
            f"API metadata: {API_ROOT}/info/{ASSET_ID}",
            f"API files: {API_ROOT}/files/{ASSET_ID}",
            f"Retrieved: {retrieved}",
            "",
            "Downloaded files and SHA-256:",
        ]
        for item in records:
            lines.append(
                f"{item['path']} | {item['sizeBytes']:,} bytes | {item['sha256']}"
            )
        lines.extend([
            "",
            "This is a Level 1 ceiling-pipe candidate, not a confirmed complete Level 1 pipe layout. Inspect individual metal/PVC segments, valve pieces, scale, ceiling routing, leaks, support brackets, material maps and draw calls in the actual game. Use only the small pipe components that fit the Level 1 halls; do not place the whole kit as one set piece.",
            "",
        ])
        (stage / "ASSET_LICENSES.md").write_text(
            "\n".join(lines), encoding="utf-8"
        )

        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(stage, target)
        return metadata
    except Exception:
        if stage.exists():
            shutil.rmtree(stage)
        raise


def acquire(target: Path) -> dict:
    info = fetch_json(f"{API_ROOT}/info/{ASSET_ID}")
    if info.get("type") != 2 or info.get("name") != ASSET_NAME:
        raise ValueError(
            f"Poly Haven metadata mismatch: name={info.get('name')!r}, type={info.get('type')!r}"
        )
    file_tree = fetch_json(f"{API_ROOT}/files/{ASSET_ID}")
    package = select_2k_gltf_package(file_tree)
    return verify_and_stage(info, package, target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, default=REQUEST_PATH)
    parser.add_argument(
        "--target",
        type=Path,
        default=ROOT / "public" / "assets" / "level-1" / "steel_frame_shelves_01",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    request = load_request(args.request)

    if args.dry_run:
        print(json.dumps({
            "assetId": request["providerAssetId"],
            "infoEndpoint": f"{API_ROOT}/info/{ASSET_ID}",
            "filesEndpoint": f"{API_ROOT}/files/{ASSET_ID}",
            "resolution": request["resolution"],
            "format": request["format"],
            "target": str(args.target),
        }, indent=2))
        return 0

    print(json.dumps(acquire(args.target), indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Poly Haven Level 1 model acquisition failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
