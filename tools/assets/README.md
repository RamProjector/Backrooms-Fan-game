# Asset acquisition

## Acquired — Carpet 016

**Carpet 016 (ambientCG, CC0 1.0)** is committed under `public/assets/level-0/carpet016/`. It includes 2K color, ambient occlusion, displacement, OpenGL normal, and roughness maps. The per-map SHA-256 checksums, source archive hash, source URL, retrieval timestamp, and license are stored beside the maps.

## Next candidate — Wallpaper 001 A

**Wallpaper 001 A (ambientCG, CC0 1.0)** is the next Level 0 material acquisition. It is a procedural neutral woodchip wallpaper with subtle fibrous relief. The source is intended to receive mono-yellow albedo grading in the game material while retaining its PBR surface maps.

The acquisition request is `wallpaper-download-request.json`. A push to `assets/acquisition-pipeline` touching that file triggers `.github/workflows/download-level0-wallpaper.yml`. The workflow downloads the official 2K JPG package, validates it, records SHA-256 and CC0 provenance, and commits verified maps.

**Not yet acquired or approved:** Wallpaper 001 A still requires in-engine review of scale, repetition, yellow tint, and PBR response.

## Validate

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```
