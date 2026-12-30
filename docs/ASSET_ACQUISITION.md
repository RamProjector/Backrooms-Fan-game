# Asset Acquisition Pipeline

## Current state

This is the repository's first curated acquisition pipeline, not a completed asset import. The toolset and manifest are supplied in `tools/assets/backrooms-asset-acquisition-kit.zip`. Extract that archive to review its complete source, tests, and manifest.

The manifest contains one priority Level 0 carpet candidate, three comparison wall materials, and two industrial models reserved for levels where the lore supports them. A CC0 license does not automatically mean an asset is lore-accurate, photorealistic enough, properly scaled, or performant.

## Candidates

| Candidate | Provider | Intended use | Selection status |
|---|---|---|---|
| Carpet 016 | ambientCG | Level 0 beige carpet | Priority download; visual approval pending |
| Yellow Plaster | Poly Haven | Surface comparison | Evaluation only; not confirmed wallpaper |
| Beige Wall 002 | Poly Haven | Surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damaged-wall comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Later pack |
| Modular Electric Cables | Poly Haven | Lore-appropriate utility/industrial levels | Later pack |

## Running the downloader

```bash
python -m unittest discover -s tests -v
python tools/assets/download_assets.py --list
python tools/assets/download_assets.py --dry-run
python tools/assets/download_assets.py --asset ambientcg-carpet-016
```

Full commands and verification rules are in the kit's `docs/ASSET_ACQUISITION.md`.

## Important acquisition details

- ambientCG material downloads use its official ZIP endpoint.
- Poly Haven material maps are downloaded individually through its official API. Models are acquired as glTF plus API-listed dependencies; do not assume a generic ZIP download exists.
- The downloader verifies provider MD5 values when present and computes SHA-256 for acquired files.
- ZIP extraction rejects traversal and symbolic links and applies an expanded-size limit.
- Raw downloads are stored in `asset-library/`, outside the client-served public directory.
- Every download must be followed by a visual and technical inspection before it can be accepted into a game level.

## Binary asset status

No texture or model binaries are included in this commit. The current execution environment could not resolve the provider download hosts, so downloads have not been verified. Do not mark these assets as acquired until the actual files, checksums, maps, dimensions, formats, and licenses are recorded.

## Git policy

Commit only assets that are actually downloaded and verified. For larger files, consider Git LFS only after reviewing repository storage and bandwidth limits. Do not commit temporary `.part` files, raw archives, caches, or unreviewed bulk asset collections.