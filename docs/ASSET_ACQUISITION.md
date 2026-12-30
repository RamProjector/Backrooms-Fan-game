# Asset Acquisition Pipeline

## Current state

This is the repository's first curated acquisition pipeline, not a completed asset import. The standalone downloader, its seven tests, and provider adapters are supplied in `tools/assets/backrooms-asset-acquisition-kit.zip`. The repository also contains a separately reviewable manifest and an offline CI validator.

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
python tools/assets/validate_asset_kit.py
```

This validates the checked-in ZIP and manifest, then runs the embedded seven-test suite, compiles the downloader, lists the manifest, and executes an offline dry run. GitHub Actions runs the same validator on relevant pull requests and pushes to `main`.

## Real download command

Run only on a machine or CI runner with external network access:

```bash
mkdir -p /tmp/backrooms-asset-kit
python -m zipfile -e tools/assets/backrooms-asset-acquisition-kit.zip /tmp/backrooms-asset-kit
cd /tmp/backrooms-asset-kit/backrooms-asset-acquisition-kit
python tools/assets/download_assets.py --asset ambientcg-carpet-016 --output /path/to/asset-library
```

Add `--asset` more than once to select several candidates. Industrial candidates are intentionally excluded unless specifically requested with the downloader's later-pack option.

## Acquisition rules

- ambientCG material downloads use its official ZIP endpoint.
- Poly Haven material maps are downloaded individually through its official API. Models are acquired as glTF plus API-listed dependencies; do not assume a generic ZIP download exists for Poly Haven models.
- The downloader verifies provider MD5 values when present and computes SHA-256 for acquired files.
- ZIP extraction rejects path traversal and symbolic links and applies an expanded-size limit.
- Raw downloads are stored in a separate asset library, outside the client-served `public/` directory.
- Every download must be followed by visual and technical inspection before acceptance into a game level.

## Binary asset status

No texture or model binaries are included in this PR. The current execution environment cannot resolve the provider download hosts, so actual downloads have not been verified. Do not mark these assets as acquired until the files, checksums, maps, dimensions, formats, and licenses are recorded.

## Git policy

Commit only assets that are actually downloaded and verified. For larger files, assess Git LFS storage and bandwidth limits first. Do not commit temporary `.part` files, raw unreviewed archives, caches, or bulk collections.
