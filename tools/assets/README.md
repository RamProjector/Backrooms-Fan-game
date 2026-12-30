# Asset acquisition

## Acquired — Level 0 materials

Two real ambientCG CC0 1.0 PBR packs have been downloaded, SHA-256 verified, and committed:

- **Carpet 016:** `public/assets/level-0/carpet016/` — color, ambient occlusion, displacement, OpenGL normal, and roughness.
- **Wallpaper 001 A:** `public/assets/level-0/wallpaper001a/` — color, displacement, OpenGL normal, and roughness.

Together they contain nine 2K PBR maps. Each folder includes `asset-metadata.json` and `ASSET_LICENSES.md` with the source, license, archive hash, retrieval timestamp, and per-map hashes.

Wallpaper 001 A is a neutral woodchip substrate candidate intended for runtime sickly-yellow albedo tinting. Neither material is production-approved until scale, tiling, maps, memory, and Level 0 lighting are tested in the actual game.

## Remaining candidates

Yellow Plaster, Beige Wall 002, and Decrepit Wallpaper remain comparison-only. Modular Industrial Pipes 01 and Modular Electric Cables are reserved for lore-appropriate later levels and have not been downloaded.

## Validate

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```
