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
- **Concrete Floor Worn 001** and **Concrete Wall 008** are acquired as distinct Level 1 2K PBR floor/wall candidates; in-engine approval remains pending.
- All nine acquired packages have source/license records and per-file SHA-256 checksums.
- CI re-hashes every acquired file from the committed repository tree and cross-checks the manifest, metadata, and license records.
- All assets remain pending in-engine approval for scale, tiling, material response, lighting, geometry, and performance.

See [Asset Acquisition](docs/ASSET_ACQUISITION.md) for exact provenance, checksums, licenses, and remaining candidates. See [Level 1 Crate System Specification](docs/LEVEL1_CRATE_SYSTEM_SPEC.md) for the lore boundary and future acceptance tests. See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for procedural model authoring and review requirements.

- **Plywood — Level 1 crates** is now the primary CC0 surface material for the broad, continuous faces of the crate candidate. The six official 2K PBR maps are SHA-256 verified. **Wooden Planks** remains acquired but is not used on the current crate face model because its visible plank seams made the first prototype look like stacked slats.
- **Steel Frame Shelves 01** is acquired as an optional CC0 Level 1 shelving candidate; the source is tagged clean/modern, so it remains evaluation-only and may be rejected.
- A Blender-authored Level 1 crate candidate now uses broad inset plywood panels, four corner posts, perimeter rails and a separately removable framed lid. Its GLB, editable `.blend`, renders and Rapier collider sidecar are generated and structurally validated in Blender 4.5.17 LTS. It remains pending in-engine style, lighting, material and interaction review.

## Blender-authored crate candidate

- `tools/blender/create_level1_featureless_crate.py` builds a lore-constrained Level 1 wooden crate body and separately removable lid.
- The Blender 4.5.17 LTS workflow generates the GLB, editable .blend source, three inspection renders and a Rapier-ready collider sidecar; CI validates GLB geometry, embedded plywood PBR maps, body-lid contact and collider bounds.
- Generated files are available as the GitHub Actions artifact `level1-crate-blender-build`; the sidecar describes one thin bottom-assembly collider, four non-overlapping upper-wall colliders and a separate lid cuboid in glTF Y-up meters. These are source/build artifacts, not a completed runtime integration or production approval.
- See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for dimensions, material review, collision metadata and acceptance criteria.

## Blender-authored Level 1 electrical-panel landmark

- The current Level 1 Wikidot page names an electric panel as one possible Halls navigation landmark; it does not define a specific model or appearance.
- `tools/blender/create_level1_electrical_panel.py` creates a generic industrial cabinet and independently hinged door entirely from Blender geometry.
- The Blender 4.5.17 LTS workflow generates an editable `.blend`, GLB, closed/open renders and a Rapier collider sidecar, then validates the exported mesh/material structure and collider metadata.
- The model is an art-direction interpretation, not a canon-specific replica. It remains pending in-engine style, scale, lighting and interaction review.
- See [Level 1 Landmark Specification](docs/LEVEL1_LANDMARKS_SPEC.md) for source boundaries and acceptance criteria.

## Development principles

1. Preserve the previous Three.js/Rapier/Next.js game architecture when importing the original source workspace; do not replace it with a mock project.
2. Keep levels lore-specific. Do not reuse one generic hallway generator as the environment for every level.
3. Use real collision geometry and Rapier physics for physical player/object interactions.
4. Treat an asset as acquired only when its binary files, provenance, license, and checksums are present in Git.
5. Treat an acquired asset as production-approved only after inspection in the actual game for scale, UV tiling, materials, lighting, memory, and visual fit.
6. Use feature branches, reviewable commits, and checks against the exact branch head. Do not merge incomplete or failing work.
