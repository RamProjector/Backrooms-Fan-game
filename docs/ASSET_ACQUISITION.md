# Asset Acquisition Pipeline

## Current state

The curated manifest and offline validator are tracked in this repository. The standalone downloader package is supplied separately as a downloadable toolkit. No texture or model binaries are committed.

The manifest contains one priority Level 0 carpet candidate, three comparison wall materials, and two industrial models reserved for levels where the lore supports them. A CC0 license does not automatically mean an asset is lore-accurate, sufficiently realistic, correctly scaled, or performant.

## Candidates

| Candidate | Provider | Intended use | Selection status |
|---|---|---|---|
| Carpet 016 | ambientCG | Level 0 beige carpet | Priority download; visual approval pending |
| Yellow Plaster | Poly Haven | Surface comparison | Evaluation only; not confirmed wallpaper |
| Beige Wall 002 | Poly Haven | Surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Later pack |
| Modular Electric Cables | Poly Haven | Lore-appropriate utility/industrial levels | Later pack |

## Offline validation

Run from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

GitHub Actions runs these checks on relevant pull requests and pushes to `main`.

## Acquisition rules

- ambientCG material downloads use its official ZIP endpoint.
- Poly Haven material maps are downloaded individually through its official API. Models are acquired as glTF plus API-listed dependencies; do not assume a generic ZIP download exists for Poly Haven models.
- The separate downloader verifies provider MD5 values when present and computes SHA-256 for acquired files.
- ZIP extraction rejects path traversal and symbolic links and applies an expanded-size limit.
- Raw downloads should be stored in a separate asset library, outside the client-served `public/` directory.
- Every download must be followed by visual and technical inspection before acceptance into a game level.

## Binary asset status

No texture or model binaries are included. Actual downloads were not verified in this environment because provider DNS resolution failed. Do not mark assets as acquired until the files, checksums, maps, dimensions, formats, and licenses are recorded.

## Git policy

Commit only assets that are actually downloaded and verified. For larger files, assess Git LFS storage and bandwidth limits first. Do not commit temporary `.part` files, raw unreviewed archives, caches, or bulk collections.
