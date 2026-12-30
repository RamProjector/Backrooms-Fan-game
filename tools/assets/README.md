# Asset acquisition

## Current download

**Carpet 016 (ambientCG, CC0 1.0)** has been acquired and committed under:

`public/assets/level-0/carpet016/`

Included 2K maps: color, ambient occlusion, displacement, OpenGL normal, and roughness. The per-map SHA-256 checksums, source archive hash, source URL, retrieval timestamp, and license are recorded in `asset-metadata.json` and `ASSET_LICENSES.md`.

It is **not yet production-approved**. Inspect scale, tiling, normal orientation, displacement strength, roughness, memory, and appearance under the actual Level 0 lighting before using it as the final material.

## Validate the manifest

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

## Acquire flow

The reviewed request is in `download-request.json`. The hosted-runner workflow downloads the official ambientCG package, validates the archive and selected JPEG files, writes provenance/checksums, and commits verified outputs to the feature branch. It does not commit the raw ZIP.

## Remaining assets

The wall-material candidates remain evaluation-only; the industrial models are reserved for lore-appropriate later levels and have not yet been downloaded. Never treat a candidate manifest record as proof of acquisition.
