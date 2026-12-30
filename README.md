# Backrooms Fan Game

A lore-conscious browser survival-horror game project centered on Three.js, TypeScript, and Rapier 3D.

## Repository bootstrap status

This repository is being initialized from the verified project archive. The previously inspected game-source ZIP is not available in the current session, so the existing game source has not yet been imported here. This repository bootstrap is not a playable game release and does not claim that earlier game tasks are present.

## Asset acquisition

The first curated, license-aware asset acquisition pipeline is under tools/assets/, with selection rationale in docs/ASSET_ACQUISITION.md. It supports:
- ambientCG material archive downloads.
- Poly Haven PBR map downloads and glTF model downloads with API-listed dependencies.
- SHA-256 and provider MD5 verification where supplied.
- Safe ZIP extraction and a JSON download report.

The manifest includes material candidates for Level 0 and industrial model candidates reserved for lore-appropriate later levels.

Binary assets have not yet been downloaded or committed. The source package contains the downloader and manifest only; binary assets must be acquired in a network-enabled environment, verified, inspected, and then deliberately committed.

## Development principles

- Preserve the existing project architecture when the source archive is restored.
- Keep level generation lore-specific; do not recycle one generic hallway layout across levels.
- Use real collision geometry and Rapier physics for physical interactions.
- Do not mark tasks complete without tests against the exact commit.
- Keep source/license/scale/hash metadata for every external asset.
