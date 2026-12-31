# Asset Acquisition Pipeline

## Verified Level 0 asset acquisitions

The Level 0 structural generation rules are documented in [LEVEL0_STRUCTURAL_GRAMMAR_SPEC.md](LEVEL0_STRUCTURAL_GRAMMAR_SPEC.md). It records the canon-backed arches, pillar rooms, grouped holes, blackout zones, red rooms and Peripheral Shift behaviours, while labeling the game's rarity budgets and dimensions as project tuning. The pillar-grid cell, grouped pit cluster and arch-transition modules have now been generated and structurally validated as static evaluation candidates; they are not a completed level or runtime gameplay integration.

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




## Level 0 — structural anomaly geometry candidates

The first static geometry pass is generated from \`LEVEL0_STRUCTURAL_GRAMMAR_SPEC.md\`:

- One reusable 8 m pillar-grid cell with shallow carpet and one centered wallpapered column.
- One 3 × 3 grouped pit cluster with nine actual openings and no modeled bottom.
- One pale arch transition wall with a real walk-through opening and deeper carpet.
- Surface maps reuse the repository's CC0 ambientCG Carpet 016 and Wallpaper 001 A packs.
- Generator: \`tools/blender/create_level0_structural_anomalies.py\`; validator: \`tools/blender/validate_level0_structural_anomalies.py\`.
- Output directory: \`public/assets/level-0/generated/structural-anomalies/\`.

These models are static evaluation candidates. Dimensions and opening radii are project art direction, not canon specifications. The meshes do not implement rarity, spawning, Peripheral Shift, blackout behavior, fall handling or player collision integration. Production approval requires hosted Blender generation, GLB/collider validation and visual review.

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

## Level 1 surface candidates (acquired, pending in-engine approval)

- **Concrete Floor Worn 001** — Poly Haven, CC0; a grey worn slab with scratches, chips and stains, tagged for indoor use. Candidate for Level 1 floors; verify tile repetition, scale and appearance under the halls' lighting: https://polyhaven.com/a/concrete_floor_worn_001.
- **Concrete Wall 008** — Poly Haven, CC0; weathered concrete/plaster with chipped plaster, cracks, bolt holes and stains. Candidate for wall/pillar variation, not the only wall material: https://polyhaven.com/a/concrete_wall_008.

These remain comparison candidates until their 2K maps are acquired, hash-verified and evaluated in-engine. Avoid carrying the Level 0 mono-yellow palette into the Level 1 concrete environment.

## License policy

CC0 permits broad reuse, but it does not establish lore accuracy, scale, realism, visual fit, or performance. Preserve source/license records and verify the actual files before accepting any future download.


## Level 1 — The Habitable Zone: acquired pipe and concrete materials

The Backrooms Wikidot Level 1 article distinguishes broad halls from narrow, more navigable concrete corridors. In the Aquila Sector it describes grey walls and flooring, large pillars, and small ceiling pipes that can leak damp water. Keep halls and corridors as separate generation grammars; do not reuse the Level 0 mono-yellow palette throughout Level 1.

### Modular Pipes — Poly Haven (acquired, pending in-engine approval)

- Source: https://polyhaven.com/a/modular_pipes
- Creator: Kuutti Siitonen (API credit: All).
- License: CC0 1.0; https://polyhaven.com/license.
- Format: official 2K glTF plus all 7 API-listed dependencies.
- Location: `public/assets/level-1/modular_pipes/`.
- Total: 8 files, 18,486,725 bytes.
- Dimensions: approximately 4,187 × 458 × 2,435 mm.
- glTF inspection: 106 nodes/meshes, 2 materials, 6 images, no animations, approximately 94,856 triangles.
- Binary asset commit: `ec35cece92a6e570f4bc7fa32225b71d105ab55fd8ea738e73bb0ad1d8ee1b4d`.
- Per-file provider MD5 and SHA-256 values are stored in `asset-metadata.json`.

The kit contains metal and PVC parts, fittings and valves. Select only individual small ceiling-run components that fit the Aquila Sector description; do not place the complete model as one monolithic prop. Inspect pipe diameters, supports, bends, UV scale, material response and draw calls in-engine. The pack does not provide leaking water, puddles, pipe audio or wet-floor simulation.

### Concrete Floor Worn 001 — Poly Haven (acquired, pending in-engine approval)

- Source: https://polyhaven.com/a/concrete_floor_worn_001
- Official API: `https://api.polyhaven.com/info/concrete_floor_worn_001` and `https://api.polyhaven.com/files/concrete_floor_worn_001`.
- License: CC0 1.0.
- Location: `public/assets/level-1/concrete_floor_worn_001/`.
- Acquired: 6 files, 4,094,383 bytes. Binary commit: `5f67238acc9aff2ddadaa013a600f28cc802cfd5cf4e480cb57fb530f4580f2c`.
- Per-file SHA-256 and provider MD5 values are recorded in `asset-metadata.json` and the asset manifest.
- Required maps: 2K JPG AO, ARM, diffuse, displacement, OpenGL normal and roughness.
- Intended use: worn grey floor candidate for Level 1 halls; actual puddles and water behavior remain separate systems.

### Concrete Wall 008 — Poly Haven (acquired, pending in-engine approval)

- Source: https://polyhaven.com/a/concrete_wall_008
- Official API: `https://api.polyhaven.com/info/concrete_wall_008` and `https://api.polyhaven.com/files/concrete_wall_008`.
- License: CC0 1.0.
- Location: `public/assets/level-1/concrete_wall_008/`.
- Acquired: 6 files, 12,563,216 bytes. Binary commit: `5f67238acc9aff2ddadaa013a600f28cc802cfd5cf4e480cb57fb530f4580f2c`.
- Per-file SHA-256 and provider MD5 values are recorded in `asset-metadata.json` and the asset manifest.
- Required maps: 2K JPG AO, ARM, diffuse, displacement, OpenGL normal and roughness.
- Intended use: selected grey concrete wall and pillar surfaces with worn/chipped variation.

The material workflow in `.github/workflows/download-level1-concrete-materials.yml` acquires only the reviewed 2K JPG map set, refuses missing maps or other formats, writes per-file hashes and license metadata, commits the binary files, then records that exact binary commit in the asset manifest. It subsequently runs manifest validation, post-commit SHA-256/provenance verification and the complete offline test suite. These two materials are acquired and SHA-256 verified. Their production approval remains pending until visual, scale, tiling, lighting and performance checks are completed in-engine.

## Level 1 anomalous crates — Plywood material acquired

The current Level 1 article describes the objects as **featureless wooden boxes**, commonly found on shelves or directly on the floor. It also notes that visible labels/markings in the reference photograph were added by collectors for sorting. The base static mesh therefore remains unmarked. Appearance behind the wanderer, Flickering-triggered appearance, disappearance when unobserved, contents and searching are separate runtime systems; they are not baked into the mesh.

### Plywood — Poly Haven (acquired, pending in-engine approval)

- Source: https://polyhaven.com/a/plywood
- Creator: Rob Tuytel.
- License: CC0 1.0; https://polyhaven.com/license.
- Format: official 2K JPG PBR maps: AO, ARM, diffuse, displacement, OpenGL normal and roughness.
- Source surface dimensions: nominally 0.5 m × 0.5 m; Poly Haven lists 41 px/cm at 2K.
- Location: public/assets/level-1/plywood/.
- Acquired: 6 files, 19,466,861 bytes. Binary commit: a83cc5a6e694679c5d7f9a189c318eef6fcaef667bddb0965dd9061215f0dce1.
- Per-file provider MD5, SHA-256, byte counts and download URLs are preserved in asset-metadata.json and tools/assets/asset-manifest.json.
- Intended use: broad, continuous plywood faces on the plain crate body and removable lid. The model uses this smooth, low-sheen surface at its nominal physical UV tile scale.
- The texture is a material only. It is not a finished crate model.

Workflow: .github/workflows/download-level1-crate-plywood.yml. Request: tools/assets/level1-crate-plywood-request.json. The workflow requests only the official 2K JPG maps, verifies the exact map set and CC0 provenance, records the binary commit in the asset manifest, and runs the post-acquisition hash and test gates.

### Wooden Planks — Poly Haven (acquired, not used on the current crate faces)

- Source: https://polyhaven.com/a/wooden_planks
- Creator credits: Charlotte Baglioni (Photography), Dario Barresi (Processing).
- License: CC0 1.0.
- Format: official 2K JPG PBR maps.
- Location: public/assets/level-1/wooden_planks/.
- Acquired: 6 files, 10,946,096 bytes. Binary commit: df2fa36eaab7ed38499d187bc56d4270350b32944d56bdfe7f053aa5f740a7dc.
- Review result: its visible plank seams made the first crate prototype read as stacked boards rather than broad continuous box faces. It remains an acquired material candidate but is not assigned to the current plywood-panel crate.

Source-lore reference: https://backrooms-wiki.wikidot.com/level-1. Keep the crate geometry visually plain; do not add agent-applied labels, red numbering, logos, rope handles, locks, decorative metal corners or unsupported branding.
## Level 1 storage shelf candidate — queued for evaluation

### Steel Frame Shelves 01 — Poly Haven

- Source: https://polyhaven.com/a/steel_frame_shelves_01
- Author: James Ray Cock.
- License: CC0 1.0.
- Source page lists 2.1 m height, approximately 4K triangles, and 2K glTF/texture options.
- Intended use: optional Halls storage anchor for crates. The model includes a steel frame and five wooden planks.
- Visual risk: the source is explicitly tagged clean/modern and described for commercial or home interiors. It may look too new for Level 1's worn warehouse atmosphere. This entry is evaluation-only, not canon-required.
- Planned location: `public/assets/level-1/steel_frame_shelves_01/`.
- Required format: official 2K glTF with every API-listed dependency. The workflow will fail rather than fall back to 4K, 8K or another format.
- Binary files remain queued until the separate GitHub Actions workflow commits and verifies them.

Do not place this model in the final level merely because it downloads successfully. Inspect the metal finish, timber, bolts, shelf spacing, dimensions, material response, and fit against the Level 1 architecture. Reject or rework it if its contemporary styling conflicts with the abandoned setting. The acquired model should only be treated as an optional shelf reference until reviewed in-engine.

Workflow: `.github/workflows/download-level1-steel-frame-shelves.yml`.

## Level 1 — Aquila Sector ceiling pipework (project-authored candidate)

A small overhead pipework module has been authored in Blender as a structural candidate for the Aquila Sector. The Level 1 Wikidot describes small ceiling pipes that can leak damp water; it does not specify their exact route, dimensions, fitting design, support spacing or material finish. Those details remain art-direction choices, not canon claims.

- Editable source: `tools/blender/create_level1_aquila_ceiling_pipework.py`.
- Native Blender project: `public/assets/level-1/generated/aquila-ceiling-pipework/level1_aquila_ceiling_pipework.blend`.
- Runtime interchange candidate: `public/assets/level-1/generated/aquila-ceiling-pipework/level1_aquila_ceiling_pipework.glb`.
- Geometry report: 32,888 triangles, 6 glTF nodes, 4 material-merged pipework meshes and 4 material slots.
- Physics reference: 7 conservative collider proxies in `level1_aquila_ceiling_pipework_colliders.json`; the named leak anchor is disabled by default and is not a water simulation.
- Blender verification: hosted Blender 4.5.17 build succeeded; export validation checks the GLB object nodes, PBR material slots, triangle geometry, collider bounds, leak-anchor default state, and 1600 × 1200 inspection renders.
- Local/CI validator tests: 5 offline contract tests pass.
- Provenance and per-file SHA-256 records are stored beside the generated outputs in `ASSET_PROVENANCE.md` and `sha256.json`.

**Quality status: C-candidate / evaluation-only.** The first inspection renders look like a clean structural prototype, not a photoreal final asset. It has no dedicated high-resolution weathering/roughness/normal texture set, and it has not been integrated into a running Three.js scene. Do not mark it production-approved or use the presence of a Blender file as proof of in-game visual quality. Next art pass should refine metal response, accumulated grime, joint variation, scale and attachment detail against the separately acquired Poly Haven Modular Pipes source kit, then compare them in the actual Level 1 lighting. The procedural damp-water effect, puddles, dripping audio and wet-floor behavior remain separate runtime systems.

## Level 1 — Aquila Sector ceiling pipework: sourced assembly candidate

A second Aquila pipework model has been generated from selected components in the repository's already-acquired Poly Haven Modular Pipes kit. It keeps the source kit's weathered metal PBR maps and adds a project-authored pipe arrangement, ceiling supports, clamps and physics reference data.

- **Lore boundary:** the Level 1 article describes grey walls and flooring, huge concrete pillars, and small ceiling pipes that leak damp water in the Aquila Sector. It does not prescribe this assembly's exact route, pipe diameter, material finish, fittings, support spacing or leak position. Those remain art-direction choices.
- **Source kit:** `public/assets/level-1/modular_pipes/`.
- **Original source:** https://polyhaven.com/a/modular_pipes.
- **Creator / license:** Kuutti Siitonen; CC0 1.0. Source provenance is preserved in `ASSET_PROVENANCE.md`.
- **Geometry:** two parallel 3.2 m small-diameter runs; the main run has one T fitting and a short vertical ceiling riser. The lower parallel run now spans the complete support grid. Five paired hanger stations use project-authored clamps, rods, anchor plates and fasteners.
- **Source components:** thin metal 200 cm, 100 cm, 60 cm, 40 cm, 20 cm and 10 cm pipe sections; a thin T fitting; and a small support component.
- **PBR payload:** one material with three embedded 2K metal maps in the GLB (diffuse, OpenGL normal, and packed ambient-occlusion/roughness/metallic). The packed ARM image is referenced by both glTF `occlusionTexture` and `metallicRoughnessTexture`: red carries AO, green roughness, and blue metallic. The source kit's PVC maps are not included in this metal-only assembly.
- **Generated output:** `public/assets/level-1/generated/aquila-ceiling-pipework-polyhaven/`.
- **Editable Blender source:** `level1_aquila_ceiling_pipework_polyhaven.blend`; deterministic generator: `tools/blender/create_level1_aquila_ceiling_pipework_polyhaven.py`.
- **Runtime interchange:** `level1_aquila_ceiling_pipework_polyhaven.glb` (GLB 2.0, approximately 9.65 MB).
- **Measured geometry:** 46 glTF nodes, 43 meshes, 17,342 triangles, 1 PBR material, 3 embedded images/textures.
- **Physics reference:** 8 fixed cuboid proxies in glTF Y-up meters: two complete pipe runs, one vertical T-riser proxy, and five support-station proxies. The sidecar is conservative broad-phase data and still requires checking against the real ceiling and Rapier integration.
- **Leak point:** `LeakAnchor_Aquila_01` is an attachment marker disabled by default. It does not implement water, droplets, puddles, audio, wet-floor behavior or gameplay.
- **Build verification:** pinned Blender 4.5.17 LTS; generation, 1600 × 1200 overview/detail PNG checks, GLB/PBR checks, collider checks and SHA-256 publication passed in GitHub Actions. Thirteen offline contract tests cover embedded textures, packed AO/MR texture sharing, node placement, support count/clearance, collider orientation and the disabled leak anchor.

**Quality status: B-candidate / evaluation-only.** The inspection renders now show a continuous T junction, ceiling riser and five support stations with the lower pipe extending beneath every hanger. This is a structurally validated source-kit assembly, not a photoreal final asset or a canon-exact installation. It has not been placed in the live Three.js level or tested for player scale, in-engine lighting, draw calls, GPU memory, Rapier contact behavior or collision clearance. Production approval remains pending those checks.

Keep this assembly scoped to Aquila-like areas where ceiling pipework is supported by the article. Do not reuse it as generic decoration throughout the Level 1 Halls or Corridors.
