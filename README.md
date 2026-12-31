# Backrooms Fan Game

A lore-conscious, highly realistic browser survival-horror project inspired by the Backrooms Wikidot canon. The intended game stack is TypeScript, Three.js, Rapier 3D, glTF/GLB assets, and deterministic procedural generation where the source level lore permits it.

## Repository state

This GitHub repository is being populated from the prior project workspace in verified stages. The previously inspected game-source archive is not available in the current session, so the historical game implementation has **not yet been imported into this repository**. This repository is not yet a playable game release.

## Current verified work

- A fourteen-entry curated asset manifest and offline validator are tracked under `tools/assets/`.
- GitHub Actions validates the manifest and runs acquisition tests.
- **Carpet 016** is downloaded from ambientCG and committed under `public/assets/level-0/carpet016/`.
- **Wallpaper 001 A** is downloaded from ambientCG and committed under `public/assets/level-0/wallpaper001a/`.
- **Mounted Fluorescent Lights** is downloaded from Poly Haven as 2K glTF plus all API-listed dependencies under `public/assets/level-0/mounted_fluorescent_lights/`.
- **Modular Pipes** is downloaded from Poly Haven as 2K glTF plus all API-listed dependencies under `public/assets/level-1/modular_pipes/`, as a candidate source kit for the small overhead pipes described in Level 1's Aquila Sector.
- **Level 0 structural anomaly candidates** are generated as separate Blender/GLB modules: a reusable pillar-grid cell, a grouped 3 × 3 pit cluster with no bottom, and a pale arch-transition opening. They reuse acquired CC0 Carpet 016 and Wallpaper 001 A PBR maps. Static evaluation-only assets; not implemented gameplay.
- A sourced **Aquila ceiling-pipework assembly candidate** is generated from the CC0 kit under `public/assets/level-1/generated/aquila-ceiling-pipework-polyhaven/`: two full-span 3.2 m runs, a T/riser, five paired hanger stations, 46 glTF nodes, 43 meshes, 17,342 triangles and eight fixed collider proxies. It is still evaluation-only; the leak anchor is inactive and no runtime, water or Rapier gameplay integration is claimed.
- **Concrete Floor Worn 001** and **Concrete Wall 008** are acquired as distinct Level 1 2K PBR floor/wall candidates; in-engine approval remains pending.
- All nine acquired packages have source/license records and per-file SHA-256 checksums.
- CI re-hashes every acquired file from the committed repository tree and cross-checks the manifest, metadata, and license records.
- All assets remain pending in-engine approval for scale, tiling, material response, lighting, geometry, and performance.

See [Asset Acquisition](docs/ASSET_ACQUISITION.md) for exact provenance, checksums, licenses, and remaining candidates. See [Level 1 Crate System Specification](docs/LEVEL1_CRATE_SYSTEM_SPEC.md) for the lore boundary and future acceptance tests. See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for procedural model authoring and review requirements.

- **Plywood — Level 1 crates** is now the primary CC0 surface material for the broad, continuous faces of the crate candidate. The six official 2K PBR maps are SHA-256 verified. **Wooden Planks** remains acquired but is not used on the current crate face model because its visible plank seams made the first prototype look like stacked slats.
- **Steel Frame Shelves 01** is acquired as an optional CC0 Level 1 shelving candidate; the source is tagged clean/modern, so it remains evaluation-only and may be rejected.
- A Blender-authored Level 1 crate candidate now uses broad inset plywood panels, four corner posts, perimeter rails and a separately removable framed lid. Its generated GLB, editable `.blend`, collider sidecar, validation report, metadata and license record are committed under `public/assets/level-1/generated/featureless-crate/`.
- A scratch-authored Level 1 electrical-panel landmark is committed under `public/assets/level-1/generated/electrical-panel/`, including its GLB, editable `.blend`, separate door/cabinet collider sidecar, validation report, metadata and license record.
- A scratch-authored retail-backroom metal shelving rack for Level 1 is committed under `public/assets/level-1/generated/metal-storage-shelf/`, with its `.blend`, GLB, eight-collider Rapier sidecar, validation report, metadata and license record. It is designed around the repository's crate dimensions and remains pending in-engine approval.
- Both models were generated with Blender 4.5.17 LTS and passed GLB structure, PBR embedding, collider and SHA-256 package validation. They remain art-direction candidates pending actual game integration, Level 1 lighting/style review, and runtime performance/interaction testing.

## Blender-authored crate candidate

- `tools/blender/create_level1_featureless_crate.py` builds a lore-constrained Level 1 wooden crate body and separately removable lid.
- The Blender 4.5.17 LTS workflow generates and commits the GLB, editable `.blend`, Rapier collider sidecar, validation report, metadata and license record under `public/assets/level-1/generated/featureless-crate/`.
- The GLB contains 2 meshes / 2 nodes, 4,752 vertices and 2,376 triangles, with embedded tinted plywood albedo, normal and metallic/roughness maps. The closed dimensions are 0.60 × 0.45 × 0.40 m; exported body/lid contact error is approximately 1.77 × 10⁻⁸ m.
- The sidecar specifies five non-overlapping body cuboids (one bottom assembly and four upper wall shells) plus a separate lid cuboid in glTF Y-up meters. The validator checks layout and mesh bounds; this remains a build-validated asset, not a completed runtime integration or production approval.
- See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for dimensions, material review, collision metadata and acceptance criteria.

## Blender-authored Level 1 electrical-panel landmark

- The current Level 1 Wikidot page names an electric panel as one possible Halls navigation landmark; it does not define a specific model or appearance.
- `tools/blender/create_level1_electrical_panel.py` creates a generic industrial cabinet and independently hinged door entirely from Blender geometry.
- The Blender 4.5.17 LTS workflow generates and commits an editable `.blend`, GLB, validation report, metadata, license record and Rapier sidecar under `public/assets/level-1/generated/electrical-panel/`.
- The GLB contains 2 meshes, 16 primitives, 31,043 vertices and 26,616 triangles. Its sidecar provides one cabinet cuboid and one hinged-door cuboid in glTF Y-up meters, with a documented self-contact filter.
- The model is an art-direction interpretation, not a canon-specific replica. It remains pending in-engine style, scale, lighting, physics and interaction review.
- See [Level 1 Landmark Specification](docs/LEVEL1_LANDMARKS_SPEC.md) for source boundaries and acceptance criteria.

## Blender-authored Level 1 retail-backroom metal shelving

- The Level 1 Wikidot describes a large corridor lined with metal shelves resembling retail-store back rooms, stocked with wooden crates. It does not prescribe a rack manufacturer, dimensions, tier count, finish or construction method.
- `tools/blender/create_level1_metal_storage_shelf.py` creates an original four-tier rack from Blender geometry: formed C-channel uprights, sheet-metal decks, support beams, retaining lips, underside stiffeners, a rear X-brace, top ties, fasteners and sparse localized handling scuffs.
- Proposed dimensions are 1.40 m wide × 2.40 m high × 0.60 m deep. Deck surfaces are at 0.12, 0.70, 1.28 and 1.86 m. Two 0.60 × 0.45 × 0.40 m crate candidates fit side-by-side on each tier, with about 0.14 m clearance above a crate on the top tier. These are art-direction choices, not Wikidot specifications.
- The Blender 4.5.17 LTS workflow generates and commits the editable `.blend`, GLB, Rapier sidecar, validation report, metadata and source/license record under `public/assets/level-1/generated/metal-storage-shelf/`.
- The GLB contains 5 mesh nodes / 5 material groups, 42,480 vertices and 21,272 triangles. The five authored materials are Principled PBR color/metallic/roughness values; the GLB currently contains no embedded image textures.
- The Rapier sidecar defines four upright cuboids and four deck cuboids in glTF Y-up meters. Validation confirmed the 1.40 × 2.40 × 0.60 m envelope, complete collider bounds and zero positive-volume collider overlaps.
- Inspection renders include both a loaded rack with the project's crate model and an empty rack. The preview wall, floor, lighting and crates are excluded from the shelf GLB.
- This remains a build-validated art-direction candidate. It is not yet connected to the playable Three.js/Rapier runtime or approved for final Level 1 placement, lighting, physics, performance or interaction.

See [Level 1 Metal Shelving Specification](docs/LEVEL1_METAL_SHELVING_SPEC.md) for lore boundaries, geometry choices, collider rules and the acceptance gate.

## Development principles

1. Preserve the previous Three.js/Rapier/Next.js game architecture when importing the original source workspace; do not replace it with a mock project.
2. Keep levels lore-specific. Do not reuse one generic hallway generator as the environment for every level.
3. Use real collision geometry and Rapier physics for physical player/object interactions.
4. Treat an asset as acquired only when its binary files, provenance, license, and checksums are present in Git.
5. Treat an acquired asset as production-approved only after inspection in the actual game for scale, UV tiling, materials, lighting, memory, and visual fit.
6. Use feature branches, reviewable commits, and checks against the exact branch head. Do not merge incomplete or failing work.
