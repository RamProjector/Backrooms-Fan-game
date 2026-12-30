# Asset acquisition toolkit

This repository tracks the curated manifest, offline validation script, and a ZIP containing the standalone acquisition tool and its seven tests.

## Validate the committed package

Run from the repository root:

```bash
python tools/assets/validate_asset_kit.py
```

The validator checks the ZIP CRC, safe archive paths, required members, embedded-versus-standalone manifest equality, license/source metadata, unique IDs, then runs the package's unit tests, Python compilation, manifest listing, and an offline dry run. It does not attempt network downloads.

## Run a real download

After validation, extract the kit to a temporary directory and use its downloader:

```bash
mkdir -p /tmp/backrooms-asset-kit
python -m zipfile -e tools/assets/backrooms-asset-acquisition-kit.zip /tmp/backrooms-asset-kit
cd /tmp/backrooms-asset-kit/backrooms-asset-acquisition-kit
python tools/assets/download_assets.py --asset ambientcg-carpet-016 --output /path/to/asset-library
```

Downloads require external network access. The tool records source/license metadata and checksums. Failed or blocked downloads remain failures; no asset is reported as acquired until the actual files are present and verified.

**No texture or model binaries are currently committed.**
