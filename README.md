# Backrooms Fan Game

A lore-conscious, highly realistic browser survival-horror project inspired by the Backrooms Wikidot canon. The intended game stack is TypeScript, Three.js, Rapier 3D, glTF/GLB assets, and deterministic procedural generation where the source level lore permits it.

## Repository state

This GitHub repository is being populated from the prior project workspace in verified stages. The previously inspected game-source archive is not available in the current session, so the historical game implementation has **not yet been imported into this repository**. This repository is not yet a playable game release.

## Current verified work

- A curated seven-entry asset manifest and offline validator are tracked under `tools/assets/`.
- GitHub Actions validates the manifest and runs the asset unit tests.
- **Carpet 016** has been downloaded from ambientCG, checksum-verified, and committed under `public/assets/level-0/carpet016/`.
- **Wallpaper 001 A** has been downloaded from ambientCG, checksum-verified, and committed under `public/assets/level-0/wallpaper001a/`.
- The two packs contain nine 2K PBR maps in total, with source, CC0 license, archive hashes, and per-file SHA-256 records.
- Both materials remain pending in-engine approval for real scale, tiling, PBR response, and appearance under Level 0 lighting.

See [Asset Acquisition](docs/ASSET_ACQUISITION.md) for complete provenance, checksums, licenses, and remaining candidates.

## Development principles

1. Preserve the previous Three.js/Rapier/Next.js game architecture when importing the original source workspace; do not replace it with a mock project.
2. Keep levels lore-specific. Do not reuse one generic hallway generator as the environment for every level.
3. Use real collision geometry and Rapier physics for physical player/object interactions.
4. Treat an asset as acquired only when its binary files, provenance, license, and checksums are present in Git.
5. Treat an acquired asset as production-approved only after inspection in the actual game for scale, UV tiling, materials, lighting, memory, and visual fit.
6. Use feature branches, reviewable commits, and checks against the exact branch head. Do not merge incomplete or failing work.
