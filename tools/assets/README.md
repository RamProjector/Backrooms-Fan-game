# Asset acquisition

## Acquired Level 0 asset packages

Three real CC0 1.0 asset packages have been downloaded and committed:

1. **Carpet 016** — ambientCG, 5 PBR maps under `public/assets/level-0/carpet016/`.
2. **Wallpaper 001 A** — ambientCG, 4 PBR maps under `public/assets/level-0/wallpaper001a/`.
3. **Mounted Fluorescent Lights** — Poly Haven, 2K glTF plus 5 API-listed dependency files under `public/assets/level-0/mounted_fluorescent_lights/`.

Each asset directory contains source/license metadata and per-file SHA-256 hashes. The fixture also preserves the original glTF scene and API-provided creator attribution.

## Approval status

All three packages are acquired and integrity-verified. They are not production-approved until in-engine scale, tiling, material response, lighting fit, memory, and draw calls are checked. The fixture collection must be inspected variant-by-variant before selecting a ceiling-mounted model.

## Validate the asset registry

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

Industrial pipes and cables remain later-level candidates and have not been downloaded.
