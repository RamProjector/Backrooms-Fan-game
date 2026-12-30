# Backrooms Fan Game

A lore-conscious, highly realistic browser survival-horror project inspired by the Backrooms Wikidot canon. The intended game stack is TypeScript, Three.js, Rapier 3D, glTF/GLB assets, and deterministic procedural generation where the source level lore permits it.

## Repository state

This GitHub repository is being populated from the prior project workspace in verified stages. The previously inspected game-source archive is not available in the current session, so the historical game implementation has **not yet been imported into this repository**. This repository is not yet a playable game release.

## Current verified work

- A thirteen-entry curated asset manifest and offline validator are tracked under `tools/assets/`.
- GitHub Actions validates the manifest and runs acquisition tests.
- **Carpet 016** is downloaded from ambientCG and committed under `public/assets/level-0/carpet016/`.
- **Wallpaper 001 A** is downloaded from ambientCG and committed under `public/assets/level-0/wallpaper001a/`.
- **Mounted Fluorescent Lights** is downloaded from Poly Haven as 2K glTF plus all API-listed dependencies under `public/assets/level-0/mounted_fluorescent_lights/`.
- **Modular Pipes** is downloaded from Poly Haven as 2K glTF plus all API-listed dependencies under `public/assets/level-1/modular_pipes/`, as a candidate source kit for the small overhead pipes described in Level 1's Aquila Sector.
- **Concrete Floor Worn 001** and **Concrete Wall 008** are acquired as distinct Level 1 2K PBR floor/wall candidates; in-engine approval remains pending.
- All eight acquired packages have source/license records and per-file SHA-256 checksums.
- CI re-hashes every acquired file from the committed repository tree and cross-checks the manifest, metadata, and license records.
- All assets remain pending in-engine approval for scale, tiling, material response, lighting, geometry, and performance.

See [Asset Acquisition](docs/ASSET_ACQUISITION.md) for exact provenance, checksums, licenses, and remaining candidates. See [Level 1 Crate System Specification](docs/LEVEL1_CRATE_SYSTEM_SPEC.md) for the lore boundary and future acceptance tests. See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for procedural model authoring and review requirements.

- **Wooden Planks — Level 1 crates** is acquired as a subdued CC0 wood material for future plain, featureless crate geometry. It is not a finished crate model; out-of-sight disappearance and flicker-linked appearance are separate gameplay behaviors.
- **Steel Frame Shelves 01** is acquired as an optional CC0 Level 1 shelving candidate; the source is tagged clean/modern, so it remains evaluation-only and may be rejected.
- A Blender Python source generator now defines a plain Level 1 crate body and separate removable lid, with UVs and optional use of the acquired wood PBR maps. It is source code only; no rendered or production-approved model is claimed.

## Blender-authored crate candidate

- `tools/blender/create_level1_featureless_crate.py` builds a lore-constrained Level 1 wooden crate body and separately removable lid.
- The Blender 4.5.17 LTS workflow generates the GLB, editable .blend source, closed/open studio previews and a Level 1 concrete-floor context render, then validates GLB geometry/materials and body-lid contact.
- Generated files are available as the GitHub Actions artifact `level1-crate-blender-build`; they are not marked production-approved until visual inspection and in-engine review.
- See [Blender Asset Pipeline](docs/BLENDER_ASSET_PIPELINE.md) for dimensions, material review, collision metadata and acceptance criteria.

## Development principles

1. Preserve the previous Three.js/Rapier/Next.js game architecture when importing the original source workspace; do not replace it with a mock project.
2. Keep levels lore-specific. Do not reuse one generic hallway generator as the environment for every level.
3. Use real collision geometry and Rapier physics for physical player/object interactions.
4. Treat an asset as acquired only when its binary files, provenance, license, and checksums are present in Git.
5. Treat an acquired asset as production-approved only after inspection in the actual game for scale, UV tiling, materials, lighting, memory, and visual fit.
6. Use feature branches, reviewable commits, and checks against the exact branch head. Do not merge incomplete or failing work.
