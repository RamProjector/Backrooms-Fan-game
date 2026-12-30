#!/usr/bin/env python3
"""Validate the curated Backrooms asset manifest without network access."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tools" / "assets" / "asset-manifest.json"
ALLOWED_PROVIDERS = {"ambientcg", "polyhaven", "project-authored"}
ALLOWED_KINDS = {"material", "model"}
ALLOWED_DECISIONS = {"priority-download", "evaluation-only", "later-pack"}


def require_https(value: str, field: str, asset_id: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{asset_id}: {field} must be an HTTPS URL")


def validate(data: dict) -> None:
    if data.get("schemaVersion") != 1:
        raise ValueError("unsupported or missing schemaVersion")
    records = data.get("assets")
    if not isinstance(records, list) or not records:
        raise ValueError("assets must be a non-empty list")

    identifiers: set[str] = set()
    for index, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f"assets[{index}] must be an object")
        asset_id = item.get("id", f"assets[{index}]")
        required = (
            "id", "name", "provider", "sourcePage", "license",
            "assetKind", "intendedLevels", "decision",
        )
        # External downloads must carry a verifiable provider license URL.
        # Original project-authored work can have a source reference while the
        # repository owner is still deciding the repository-wide distribution license.
        if item.get("provider") != "project-authored":
            required += ("licenseUrl",)
        missing = [key for key in required if not item.get(key)]
        if missing:
            raise ValueError(f"{asset_id}: missing required fields: {', '.join(missing)}")
        if asset_id in identifiers:
            raise ValueError(f"duplicate asset id: {asset_id}")
        identifiers.add(asset_id)

        if item["provider"] not in ALLOWED_PROVIDERS:
            raise ValueError(f"{asset_id}: unsupported provider {item['provider']!r}")
        if item["assetKind"] not in ALLOWED_KINDS:
            raise ValueError(f"{asset_id}: unsupported assetKind {item['assetKind']!r}")
        if item["decision"] not in ALLOWED_DECISIONS:
            raise ValueError(f"{asset_id}: unsupported decision {item['decision']!r}")
        if not isinstance(item["intendedLevels"], list) or not item["intendedLevels"]:
            raise ValueError(f"{asset_id}: intendedLevels must be a non-empty list")

        require_https(item["sourcePage"], "sourcePage", asset_id)
        if item.get("licenseUrl"):
            require_https(item["licenseUrl"], "licenseUrl", asset_id)
        elif item.get("provider") != "project-authored":
            raise ValueError(f"{asset_id}: external assets must provide licenseUrl")
        for url_field in ("downloadUrl",):
            if item.get(url_field):
                require_https(item[url_field], url_field, asset_id)

        if item["id"] == "ambientcg-carpet-016":
            if "Level 0" not in item["intendedLevels"]:
                raise ValueError("Carpet 016 must remain a Level 0 candidate")
        if item["id"].startswith("polyhaven-modular-") and any(
            level == "Level 0" for level in item["intendedLevels"]
        ):
            raise ValueError(f"{asset_id}: industrial kit must not be assigned to Level 0")

    print(f"Manifest valid: {len(records)} unique assets; HTTPS source and license links verified.")


def main() -> int:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    validate(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
