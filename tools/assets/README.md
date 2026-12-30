# Asset acquisition

The curated six-asset candidate list is tracked in `asset-manifest.json`. It covers the Level 0 carpet candidate, comparison wall materials, and two industrial models reserved for lore-appropriate later levels.

## Validate the manifest

Run from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

## Acquire Carpet016

The reviewed first binary-asset request is recorded in `download-request.json`. Pushing a change to that request file on `assets/acquisition-pipeline` triggers `.github/workflows/download-level0-carpet.yml`.

The workflow:
1. validates the exact asset ID and resolution;
2. runs offline unit tests;
3. downloads the official ambientCG package on a hosted runner;
4. verifies ZIP CRCs, safe member paths, JPEG signatures, and file hashes;
5. stages only the Carpet016 2K JPEG maps;
6. writes `asset-metadata.json` and `ASSET_LICENSES.md`;
7. commits the verified maps to this same branch.

The workflow uses the explicit CC0 record from the asset manifest. It does not fetch third-party models or silently add unrelated assets.

## Binary asset policy

An asset is not acquired until actual files, hashes, provider provenance, license, and validation evidence are present in the repository. A successful download does not mean the material has passed in-engine visual or scale approval.
