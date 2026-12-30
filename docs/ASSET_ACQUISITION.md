# Asset Acquisition Pipeline

## Verified Level 0 asset downloads

Two ambientCG material packs have now been acquired, integrity-verified, and committed. Both are CC0 1.0 Universal. Combined PBR map payload: **33,226,379 bytes** (33.23 MB; excludes license and metadata files).

### Carpet 016 — ambientCG

- Source page: https://ambientcg.com/view?id=Carpet016
- Download: https://ambientcg.com/get?file=Carpet016_2K-JPG.zip
- License: CC0 1.0 Universal
- Technique: surface photogrammetry
- Reported scan dimensions: approximately 1.7 × 1.7 m
- Source archive: 31,205,527 bytes
- Source archive SHA-256: `a57bceafe6f2e37ed931b02f7310f6df1f7bbef5653cc5811e04f57048bc533f`
- Binary asset commit: [`6023caf008278f35840c7c46c378a51d6f2e2b8127eff01c5b38490be00cc2ef`](https://github.com/RamProjector/Backrooms-Fan-game/commit/6023caf008278f35840c7c46c378a51d6f2e2b8127eff01c5b38490be00cc2ef)

Committed files under `public/assets/level-0/carpet016/`:

| File | Bytes | SHA-256 |
|---|---:|---|
| `Carpet016_2K-JPG_AmbientOcclusion.jpg` | 2,841,478 | `cefb82c369d7abca801b2836bf0d4be1965606b21d916d24dd1efd20e7bf36a0` |
| `Carpet016_2K-JPG_Color.jpg` | 4,452,422 | `3b22ad51cc1d4a081959e71f50b53f1a353a48252cbd6e3a7461b7a30fec001e` |
| `Carpet016_2K-JPG_Displacement.jpg` | 2,443,288 | `0977dece0f4e837749a980be378cdc2ff8878f1710acd35db399cf4aea99921c` |
| `Carpet016_2K-JPG_NormalGL.jpg` | 8,658,884 | `03d722fdddeec83dfd53c9d5df5a6ba83a11d406dec38c6bcbd856e840e86b8c` |
| `Carpet016_2K-JPG_Roughness.jpg` | 2,492,596 | `90e161ca5512cff21caea08e891f242feb926ec82a0e38f3f176aa49d63ed31a` |

The DirectX normal map was excluded. The OpenGL normal map is selected for the intended Three.js tangent-space convention.

### Wallpaper 001 A — ambientCG

- Source page: https://ambientcg.com/view?id=Wallpaper001A
- Download: https://ambientcg.com/get?file=Wallpaper001A_2K-JPG.zip
- License: CC0 1.0 Universal
- Technique: procedural woodchip wallpaper material
- Source archive: 20,346,947 bytes
- Source archive SHA-256: `23d7add92ef4d3498ec1fb08ad1a0af71f93d9118f8e23e35c9ea88f1dfb8cb4`
- Binary asset commit: [`f97e735e3573f827351f499573fc8e873b312779d590537e365ebaad47f8e07f`](https://github.com/RamProjector/Backrooms-Fan-game/commit/f97e735e3573f827351f499573fc8e873b312779d590537e365ebaad47f8e07f)

The current Level 0 Wikidot description specifies sickly-yellow wallpaper but does not prescribe a precise ornamental print. Wallpaper 001 A is treated as a neutral, fibrous woodchip substrate candidate. The intended game material will apply the sickly mono-yellow albedo tint at runtime while preserving the physical relief maps.

Committed files under `public/assets/level-0/wallpaper001a/`:

| File | Bytes | SHA-256 |
|---|---:|---|
| `Wallpaper001A_2K-JPG_Color.jpg` | 2,026,092 | `6eca101abcf312d9e4579c20ad07d9ce6c4e5e76cdc4f0abd5456d15fb996d6b` |
| `Wallpaper001A_2K-JPG_Displacement.jpg` | 2,148,006 | `638e8107bdc800ba17f870e07b5c9461372a53f0b7c1337f42056eb401178550` |
| `Wallpaper001A_2K-JPG_NormalGL.jpg` | 6,558,819 | `bb709a58fc41dbc31814358e098a66f0ad3a9e755879576eca62b0ae7b92070b` |
| `Wallpaper001A_2K-JPG_Roughness.jpg` | 1,604,794 | `0ca21e724a0a29c20505e6827fb667ab652db434bb9147399aaf1a1063461318` |

The DirectX normal variant was excluded; the OpenGL normal map is retained.

## Approval state

Both packs are **acquired and SHA-256 verified**, but are **not yet production-approved**. They still need to be connected to the actual game material system and evaluated for:
- physical world scale and real-world tile dimensions;
- UV tiling and visible repetition over long corridors;
- color response under Level 0 fluorescent lighting;
- OpenGL normal-map orientation and strength;
- roughness and displacement response;
- texture memory and GPU upload cost;
- overall photographic plausibility versus the target lore description.

The carpet should be tested at its reported scan dimensions before changing scale. The wallpaper's tiling scale must be calibrated against real wall dimensions; do not guess it from the preview sphere.

## Remaining candidates

| Candidate | Provider | Intended use | Status |
|---|---|---|---|
| Yellow Plaster | Poly Haven | Surface comparison only | Evaluation; not accepted as wallpaper |
| Beige Wall 002 | Poly Haven | Secondary surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Not downloaded |
| Modular Electric Cables | Poly Haven | Lore-appropriate industrial levels | Not downloaded |

## Acquisition and validation workflows

- `.github/workflows/asset-acquisition.yml` validates the seven-entry manifest and runs the offline test suite.
- `.github/workflows/download-level0-carpet.yml` downloads, verifies and commits the Carpet 016 2K package.
- `.github/workflows/download-level0-wallpaper.yml` downloads, verifies and commits the Wallpaper 001 A 2K package.

Run offline checks from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

The Wallpaper 001 A hosted workflow ran **15 unit tests successfully**, then verified all four staged maps and their license/provenance records before committing.

## License policy

Both acquired packs are CC0 1.0 Universal. Keep each asset's source page, license URL, retrieval timestamp, archive hash, and per-file SHA-256 records beside the binaries. A permissive license does not prove lore accuracy, physical scale, realism, or runtime suitability.
