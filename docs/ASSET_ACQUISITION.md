# Asset Acquisition Pipeline

## Current asset status

The first external binary asset has been successfully downloaded, verified, and committed to this repository.

**Carpet 016 — ambientCG, CC0 1.0**
- Intended use: candidate Level 0 beige carpet surface.
- Source technique: surface photogrammetry.
- Reported source dimensions: approximately 1.7 m × 1.7 m.
- Download package: official 2K JPG archive; 31,205,527 bytes.
- Archive SHA-256: `a57bceafe6f2e37ed931b02f7310f6df1f7bbef5653cc5811e04f57048bc533f`.
- Acquisition commit: [`6023caf00827`](https://github.com/RamProjector/Backrooms-Fan-game/commit/6023caf008278f35840c7c46c378a51d6f2e2b8127eff01c5b38490be00cc2ef).

Committed maps under `public/assets/level-0/carpet016/`:

| Map | Size |
|---|---:|
| `Carpet016_2K-JPG_AmbientOcclusion.jpg` | 2,841,478 bytes |
| `Carpet016_2K-JPG_Color.jpg` | 4,452,422 bytes |
| `Carpet016_2K-JPG_Displacement.jpg` | 2,443,288 bytes |
| `Carpet016_2K-JPG_NormalGL.jpg` | 8,658,884 bytes |
| `Carpet016_2K-JPG_Roughness.jpg` | 2,492,596 bytes |

The set contains base color, ambient occlusion, displacement, OpenGL normal, and roughness maps. The DirectX normal variant was intentionally excluded because the game renderer uses the OpenGL convention.

Per-file SHA-256 checksums, exact source URL, retrieval timestamp, and CC0 license are recorded in `asset-metadata.json` and `ASSET_LICENSES.md` beside the maps.

**Approval status:** acquired and integrity-verified, but not yet production-approved. The maps still require in-engine inspection for physical scale, UV tiling, normal-map orientation, roughness response, displacement strength, memory cost, and appearance under Level 0 lighting.

## Remaining candidates

| Candidate | Provider | Intended use | Status |
|---|---|---|---|
| Yellow Plaster | Poly Haven | Surface comparison | Evaluation only; not accepted as wallpaper |
| Beige Wall 002 | Poly Haven | Surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Not downloaded |
| Modular Electric Cables | Poly Haven | Lore-appropriate utility/industrial levels | Not downloaded |

## Reproducible acquisition

The Carpet016 download request is recorded in `tools/assets/download-request.json`. The dedicated GitHub Actions workflow runs on the repository's SHA-256 Git format, downloads the official ambientCG package, checks ZIP integrity and paths, selects only the intended 2K JPEG maps, calculates SHA-256, writes license provenance, and commits files only after all checks pass.

Offline checks:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

## Licensing and Git policy

Carpet 016 is distributed under CC0 1.0 Universal. The exact source and license link are preserved beside the binaries. Future assets must be individually reviewed for license, source authenticity, scale, materials, geometry, performance, and lore suitability before commitment.
