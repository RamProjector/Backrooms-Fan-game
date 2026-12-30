# Blender procedural asset pipeline

## First authored source asset: Level 1 featureless crate

Source generator: tools/blender/create_level1_featureless_crate.py

This is a Blender Python source generator, not a claim that a rendered or validated GLB is already committed. It creates a plain wooden box body and a separate removable lid, applies UVs and a PBR material from the repository's acquired Wooden Planks maps when those maps are present, and exports a GLB.

### Lore boundary

The current Level 1 article describes featureless wooden boxes found on shelves or floors. It does not define exact dimensions, board count, lid construction, joinery, or hardware. The generator therefore uses a restrained proposed construction:

- Default closed dimensions: 0.60 m wide × 0.45 m deep × 0.40 m high.
- Body assembled from a base and four butt-fitted walls; the front/back panels fit between the side panels.
- Separate, plain removable lid with a small inset fit tolerance; it seats directly on the wall tops.
- UV cube projection is applied to each board to preserve face proportions and orientation.
- Body origin is set at the bottom center; the lid has an independent center pivot.
- No handles, rope, metal corners, labels, locks, stencils, logos, or decorative trim.
- Small edge breaks only; no exaggerated bevels or artificial damage.

These measurements and construction choices are art direction, not Wikidot canon. The asset is a first-pass modeling source and remains pending visual inspection.

### Requirements

- Blender 4.5 LTS or later. The automated build pins Blender 4.5.17 LTS.
- Blender's bundled glTF 2.0 exporter.
- The repository's Wooden Planks 2K PBR maps for textured export. If the maps are unavailable, the script creates a neutral fallback material.

### Generate

Run from the repository root:

    blender --background --python tools/blender/create_level1_featureless_crate.py

Optional environment variables:

    CRATE_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.glb
    CRATE_BLEND_OUTPUT=public/assets/level-1/generated/level1_featureless_crate.blend
    CRATE_PREVIEW_OUTPUT=public/assets/level-1/generated/level1_featureless_crate_preview.png
    CRATE_OPEN_PREVIEW_OUTPUT=public/assets/level-1/generated/level1_featureless_crate_open_preview.png
    CRATE_TEXTURE_DIR=public/assets/level-1/wooden_planks
    CRATE_WIDTH=0.60
    CRATE_DEPTH=0.45
    CRATE_HEIGHT=0.40

The script saves an editable .blend source file, a GLB export, a 1200 × 1200 closed-crate studio preview and a second open-lid inspection view. The `Blender crate build and render validation` workflow executes the generator in headless Blender, checks the GLB header and both preview dimensions, and uploads all four outputs as a downloadable GitHub Actions artifact. Generated binary outputs are deliberately not committed to the source branch until visual review approves them.

### Required review before game integration

1. Inspect both automated studio PNGs (closed and lid-removed views), then open the .blend source or import the GLB into Blender and inspect the body/lid separation.
2. Verify dimensions and floor placement using the metric scene units. The generator checks body bounds, lid bounds and the wall/lid contact plane before export.
3. Inspect UV islands and wood grain direction; avoid obvious repeated or stretched grain.
4. Confirm the PBR maps are assigned correctly. The studio preview should show restrained, low-saturation worn timber; reject a pale, glossy, varnished, ornate or freshly manufactured appearance.
5. Inspect the crate in Level 1 lighting, not only in a neutral studio render.
6. Measure triangle count, draw calls, texture memory and collider cost in the target runtime.
7. The Blender source writes compound collider panel dimensions and local positions into body metadata; translate those into separate Rapier colliders and a lid collider. Do not use one solid box collider that fills the crate interior or use render-mesh collision by default.
8. Confirm lid interaction and physical behavior in the actual game before production approval.

### What this does not implement

This model source does not implement crate spawning, appearance behind the player, Flickering-triggered appearances, observation-based disappearance, contents generation, searching, inventory, physics interactions, or the Level 1 runtime. Those remain separate gameplay systems described in docs/LEVEL1_CRATE_SYSTEM_SPEC.md.

## Asset quality gate

Reject an asset if it contains melted or intersecting geometry, implausible dimensions, decorative details unsupported by the lore, noisy damage applied everywhere, stretched UVs, incorrect normal-map convention, excessive polygon density, or unverified external dependencies.

A model is not production-approved merely because Blender exports it successfully. Approval requires an in-engine visual, scale, material, lighting, performance and interaction review.
