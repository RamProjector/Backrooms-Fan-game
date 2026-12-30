# Asset Acquisition Pipeline

## Verified Level 0 asset acquisitions

Three external asset packages have now been downloaded from their official providers, SHA-256 verified, and committed. All are CC0 1.0 Universal. Their exact sources, licenses, retrieval timestamps, and per-file hashes are preserved beside the binaries.

### Carpet 016 — ambientCG

- Source: https://ambientcg.com/view?id=Carpet016
- Download package: https://ambientcg.com/get?file=Carpet016_2K-JPG.zip
- Technique: surface photogrammetry; reported scan dimensions approximately 1.7 m × 1.7 m.
- Included maps: color, ambient occlusion, displacement, OpenGL normal, roughness.
- Location: `public/assets/level-0/carpet016/`.
- Asset commit: `6023caf008278f35840c7c46c378a51d6f2e2b8127eff01c5b38490be00cc2ef`.

### Wallpaper 001 A — ambientCG

- Source: https://ambientcg.com/view?id=Wallpaper001A
- Download package: https://ambientcg.com/get?file=Wallpaper001A_2K-JPG.zip
- Technique: procedural neutral woodchip wallpaper with subtle fibrous relief.
- Intended use: candidate wallpaper substrate with runtime sickly-yellow albedo grading; the Wikidot specifies yellow wallpaper but not a precise print.
- Included maps: color, displacement, OpenGL normal, roughness.
- Location: `public/assets/level-0/wallpaper001a/`.
- Asset commit: `f97e735e3573f827351f499573fc8e873b312779d590537e365ebaad47f8e07f`.

### Mounted Fluorescent Lights — Poly Haven

- Source: https://polyhaven.com/a/mounted_fluorescent_lights
- Official API: `https://api.polyhaven.com/info/mounted_fluorescent_lights` and `https://api.polyhaven.com/files/mounted_fluorescent_lights`.
- Creator: Ulan Cabanilla (API attribution: All).
- License: CC0 1.0; https://polyhaven.com/license.
- Format: official 2K glTF plus all API-listed dependencies.
- Downloaded package size: 5,168,388 bytes across 6 files.
- Dimensions from API: 912.18 × 645.44 × 35.35 mm.
- glTF inspection: 1 scene, 7 nodes, 7 meshes, 2 materials, 4 images, 0 animations, approximately 17,820 triangles.
- Location: `public/assets/level-0/mounted_fluorescent_lights/`.
- Asset commit: `b44ae39d7246111c5a4900ebec274f88e54a2aec4c569b32d3884ffafd4e1cdd`.

The fixture is a candidate because the lore describes fluorescent lighting, not a specific fixture housing. Preserve the full source scene for inspection. Do not automatically place all variants or assume the hooks/chain mounting are correct for Level 0.

## Production approval status

All three packs are **acquired and SHA-256 verified**, but none is marked production-approved yet. They still need in-engine inspection for:

- physical world scale and real-world UV tile dimensions;
- visible repetition over long corridors and large wall/floor surfaces;
- appearance under the intended Level 0 fluorescent lighting;
- OpenGL normal-map orientation and intensity;
- roughness and displacement strength;
- texture/model memory, GPU upload, draw calls, and LOD behavior;
- fixture mounting, variant selection, emissive response, and ceiling clearance.

Carpet 016 should be initially tested at its reported ~1.7 m scan dimensions. Wallpaper 001 A should receive a restrained sickly-yellow albedo grade without flattening the normal/roughness/height variation. The light collection must be inspected variant-by-variant before selecting a production fixture.

## Remaining candidates

| Candidate | Provider | Intended use | Status |
|---|---|---|---|
| Yellow Plaster | Poly Haven | Surface comparison only | Evaluation; not accepted as wallpaper |
| Beige Wall 002 | Poly Haven | Secondary surface comparison | Evaluation only |
| Decrepit Wallpaper | Poly Haven | Localized damage comparison | Evaluation only |
| Modular Industrial Pipes 01 | Poly Haven | Lore-appropriate industrial levels | Not downloaded |
| Modular Electric Cables | Poly Haven | Lore-appropriate industrial levels | Not downloaded |

## Acquisition workflows and validation

- `.github/workflows/asset-acquisition.yml` validates the manifest and runs the offline test suite.
- `.github/workflows/download-level0-carpet.yml` acquires Carpet 016 from ambientCG.
- `.github/workflows/download-level0-wallpaper.yml` acquires Wallpaper 001 A from ambientCG.
- `.github/workflows/download-level0-fluorescent-fixture.yml` acquires the official Poly Haven 2K glTF and API-listed dependencies.

Run offline checks from the repository root:

```bash
python tools/assets/validate_manifest.py
python -m unittest discover -s tools/assets -p 'test_*.py' -v
```

The hosted fixture workflow passed 9 offline unit tests, verified the glTF dependencies and geometry, checked MD5 and SHA-256 values, wrote CC0 provenance, and committed the 6-file package.

## Post-commit integrity gate

`tools/assets/verify_acquired_assets.py` re-verifies the actual repository files rather than relying only on checks performed immediately after download. For every acquired manifest entry it checks safe relative paths, file existence, file size, SHA-256, matching metadata records, source/license consistency, and the presence of a provenance record. It deliberately leaves production approval pending until each asset is inspected inside the game. The manifest workflow runs this check on relevant pull requests and pushes, including changes to `public/assets/**`.

Run the verifier from the repository root:

```bash
python tools/assets/verify_acquired_assets.py
```

## License policy

CC0 permits broad reuse, but it does not establish lore accuracy, scale, realism, visual fit, or performance. Preserve source/license records and verify the actual files before accepting any future download.
