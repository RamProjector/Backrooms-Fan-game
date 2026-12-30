# Asset Acquisition Pipeline

## Acquired assets

### Carpet 016 — ambientCG (CC0 1.0)

The first external binary asset is downloaded, SHA-256 verified, and committed under `public/assets/level-0/carpet016/`.

Included 2K PBR maps:
- Color
- Ambient occlusion
- Displacement
- OpenGL normal
- Roughness

The original archive hash, per-map hashes, download timestamp, source page, and CC0 license are recorded in `asset-metadata.json` and `ASSET_LICENSES.md`.

**Production approval remains pending** until in-engine scale, tiling, normal orientation, roughness response, displacement strength, memory, and lighting are reviewed.

## Next Level 0 material candidate

### Wallpaper 001 A — ambientCG (CC0 1.0)

The current Level 0 article describes a sickly-yellow wallpaper but does not prescribe an exact printed pattern. Wallpaper 001 A is an ambientCG procedural woodchip wall-covering material with subtle fibrous relief. Its neutral base color is intended to receive a mono-yellow albedo treatment at runtime while retaining normal, roughness, and height information.

- Official page: https://ambientcg.com/view?id=Wallpaper001A
- Official 2K JPG package: https://ambientcg.com/get?file=Wallpaper001A_2K-JPG.zip
- License: CC0 1.0 Universal
- Reported 2K JPG archive: 19 MB
- Candidate status: queued for download; not yet acquired or production-approved.

The dedicated hosted-runner workflow selects only 2K JPG PBR maps, rejects the DirectX normal variant, calculates SHA-256 per file, records source/licensing, and commits only after verification.

## Remaining comparison candidates

| Candidate | Provider | Intended use | Status |
|---|---|---|---|
| Yellow Plaster | Poly Haven | Surface comparison only | Evaluation; not accepted as wallpaper |
| Beige Wall 002 | Poly Haven | Secondary surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Not downloaded |
| Modular Electric Cables | Poly Haven | Lore-appropriate industrial levels | Not downloaded |

## Validation

Run from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

GitHub Actions runs manifest and acquisition tests. The workflows are configured for this repository's SHA-256 Git object format.

## Licensing and approval

All tracked ambientCG assets use CC0 1.0 Universal. A valid license does not by itself establish lore accuracy, physical scale, visual realism, or runtime suitability. Every downloaded material must be inspected in the actual game under the corresponding level lighting before production approval.
