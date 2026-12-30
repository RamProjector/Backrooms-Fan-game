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


## Level 1 — The Habitable Zone: Modular Pipes acquisition verified

The current Backrooms Wikidot article distinguishes the broad halls from the tighter, more navigable concrete corridors. The Aquila Sector is described with grey walls and flooring, large concrete pillars, and small ceiling pipes that leak damp water. The asset pack below is a source kit only; use a subset of components for plausible overhead pipe runs rather than placing the whole kit as one prop.

### Modular Pipes — Poly Haven (acquired, pending in-engine approval)

- Source: https://polyhaven.com/a/modular_pipes
- Creator: Kuutti Siitonen (API credit: All).
- License: CC0 1.0; https://polyhaven.com/license.
- Format: official 2K glTF plus all 7 API-listed dependencies.
- Location: `public/assets/level-1/modular_pipes/`.
- Total: 8 files, 18,486,725 bytes.
- Dimensions reported by the API: approximately 4,187 × 458 × 2,435 mm.
- glTF inspection: 106 nodes/meshes, 2 materials, 6 images, no animations, approximately 94,856 triangles.
- Asset commit: `ec35cece92a6e570f4bc7fa32225b71d105ab55fd8ea738e73bb0ad1d8ee1b4d`.
- Per-file MD5/SHA-256 values and download URLs are in `asset-metadata.json`; the human-readable license record is `ASSET_LICENSES.md`.

**Do not treat the asset as production-approved.** The source kit contains many pieces and both metal and PVC variants. Inspect individual mesh bounds, diameters, bends, fittings, valves, bracket/support parts, normal-map orientation, UV scale, draw calls and material response. Choose only small pipe components that fit the halls. Separate water-leak particles, puddle decals, pipe audio and wet-floor gameplay into their own systems; they are not included in this model.

## Level 1 surface candidates (not downloaded yet)

- **Concrete Floor Worn 001** — Poly Haven, CC0; a grey worn slab with scratches, chips and stains, tagged for indoor use. Candidate for Level 1 floors; verify tile repetition, scale and appearance under the halls' lighting: https://polyhaven.com/a/concrete_floor_worn_001.
- **Concrete Wall 008** — Poly Haven, CC0; weathered concrete/plaster with chipped plaster, cracks, bolt holes and stains. Candidate for wall/pillar variation, not the only wall material: https://polyhaven.com/a/concrete_wall_008.

These remain comparison candidates until their 2K maps are acquired, hash-verified and evaluated in-engine. Avoid carrying the Level 0 mono-yellow palette into the Level 1 concrete environment.

## License policy

CC0 permits broad reuse, but it does not establish lore accuracy, scale, realism, visual fit, or performance. Preserve source/license records and verify the actual files before accepting any future download.


## Level 1 — The Habitable Zone: next asset package

The current Backrooms Wikidot article describes the halls as broad, discolored concrete spaces with occasional structural pillars and a parking-structure/warehouse character. In the Aquila Sector it specifically describes grey walls and flooring, huge concrete pillars, and small ceiling pipes that leak damp water onto the floor. It also separates these halls from tighter, labyrinthine concrete corridors whose geometry is comparatively navigable. Preserve this distinction in level generation: halls use large structural spans and non-Euclidean spatial distortion; corridors use narrow, more stable concrete pathways. Crates are featureless wooden boxes that can appear in halls, may disappear when not watched, and hold resources; make this behavior in the simulation, not by assuming a static crate asset is canon.

Source: https://backrooms-wiki.wikidot.com/level-1

### Modular Pipes — Poly Haven (queued)

- Source: https://polyhaven.com/a/modular_pipes
- Provider API: `https://api.polyhaven.com/info/modular_pipes` and `https://api.polyhaven.com/files/modular_pipes`.
- License: CC0 1.0.
- Official 2K glTF plus API-listed dependencies; acquisition runs in `.github/workflows/download-level1-modular-pipes.yml`.
- Published source page describes a modular kit with metal and plastic pipe segments, fittings and valves; listed model is approximately 47K triangles and 4.2 m wide at source scale.
- Intended use is limited to small ceiling-run components appropriate to the article. The kit is not the entire Level 1 architecture, and the model itself does not implement leaking water, puddles, or audio.
- Status at this commit: acquisition requested, binary files not yet committed. If the official API does not provide a 2K glTF package, the workflow must fail rather than silently fall back to another resolution or format.

### Level 1 surface candidates (not downloaded yet)

- **Concrete Floor Worn 001** — Poly Haven, CC0; a grey worn slab with scratches, chips and stains, tagged for indoor use. Candidate for a Level 1 floor material, but verify tiling and dimensions before approval: https://polyhaven.com/a/concrete_floor_worn_001.
- **Concrete Wall 008** — Poly Haven, CC0; weathered concrete/plaster with small cracks, chipped plaster, bolt holes and stains. Candidate for wall/pillar surface variation, not the only wall material: https://polyhaven.com/a/concrete_wall_008.

These surfaces remain comparison candidates until their 2K maps are downloaded, hash-verified and tested against sector-specific lighting. Do not use the visibly yellowed Level 0 palette throughout Level 1.
