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

These measurements and construction choices are art direction, not Wikidot canon. The automated Blender build and visual inspection renders exist; the asset remains pending in-engine style, lighting, material-scale, collision and interaction review.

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
    CRATE_CONTEXT_PREVIEW_OUTPUT=public/assets/level-1/generated/level1_featureless_crate_floor_context.png
    CRATE_COLLIDER_OUTPUT=public/assets/level-1/generated/level1_featureless_crate_colliders.json
    CRATE_TEXTURE_DIR=public/assets/level-1/wooden_planks
    CRATE_CONCRETE_TEXTURE_DIR=public/assets/level-1/concrete_floor_worn_001
    CRATE_CONCRETE_WALL_TEXTURE_DIR=public/assets/level-1/concrete_wall_008
    CRATE_WIDTH=0.60
    CRATE_DEPTH=0.45
    CRATE_HEIGHT=0.40

The script saves an editable .blend source file, a GLB export, three 1200 × 1200 inspection renders (closed studio, lid removed, and a Level 1 concrete floor/wall context), and a Rapier collider JSON sidecar. The context preview uses the repository's CC0 Concrete Floor Worn 001 and Concrete Wall 008 PBR candidates, plus a cool overhead key with restrained front-side fill so vertical timber remains readable without flattening the shadows. Its floor, wall and light are preview-only staging and are never included in the crate GLB. The wood albedo is darkened and warmed for a less freshly manufactured appearance; the in-game color still requires review under the real level lighting. The `Blender crate build and render validation` workflow executes the generator in headless Blender, validates the GLB scene graph, mesh attributes, embedded PBR maps and lid contact plane, checks all preview dimensions, and verifies the collider sidecar against the exported mesh bounds. It uploads the generated model, editable source, previews, collider sidecar and machine-readable validation report as a GitHub Actions artifact. Generated binary outputs are deliberately not committed to the source branch until visual review approves them.

### Automated GLB and collider validation

Run the exported-asset validator independently with:

    python tools/blender/validate_crate_glb.py --input path/to/level1_featureless_crate.glb --colliders path/to/level1_featureless_crate_colliders.json --report path/to/validation.json

The validator checks the GLB 2.0 container, embedded buffers and images, exact body/lid nodes and meshes, required vertex attributes, triangle topology, shared PBR maps, baked PNG albedo and the body/lid contact plane after the glTF Y-up export transform. It also validates the sidecar's coordinate system, units, five compound body panels, separate lid cuboid, positive Rapier half-extents and exact bounds against the exported body/lid meshes.

### Rapier collider sidecar

The sidecar is expressed in **glTF Y-up meters**, matching the GLB export coordinate system. Each cuboid uses half-extents in X/Y/Z order, suitable for `ColliderDesc.cuboid(hx, hy, hz)`. The body uses five separate boxes (base and four walls) so the crate's interior remains empty; the removable lid has its own cuboid centered on the lid node origin. The sidecar is not a running physics integration: runtime code must create the corresponding Rapier colliders and attach the lid collider to the lid's own rigid body.

### Required review before game integration

1. Inspect all three automated PNGs (closed studio, lid-removed and concrete floor/wall context), then open the .blend source or import the GLB into Blender and inspect the body/lid separation.
2. Verify dimensions and floor placement using the metric scene units. The generator checks body bounds, lid bounds and the wall/lid contact plane before export; a separate standard-library validator checks the exported GLB node graph and contact plane.
3. Inspect UV islands and wood grain direction; avoid obvious repeated or stretched grain.
4. Confirm the PBR maps are assigned correctly. The studio preview should show restrained, low-saturation worn timber; reject a pale, glossy, varnished, ornate or freshly manufactured appearance.
5. Inspect the concrete floor/wall context view under the cool overhead key and restrained front fill as a material sanity check, then inspect the crate in actual Level 1 lighting rather than treating either preview as final in-game approval.
6. Measure triangle count, draw calls, texture memory and collider cost in the target runtime.
7. Use the generated Rapier sidecar to create five body panel colliders and one separate lid collider. Preserve the glTF Y-up coordinate convention and the empty crate interior; do not use one solid box collider that fills the interior or render-mesh collision by default.
8. Confirm lid interaction and physical behavior in the actual game before production approval.

### What this does not implement

This model source does not implement crate spawning, appearance behind the player, Flickering-triggered appearances, observation-based disappearance, contents generation, searching, inventory, physics interactions, or the Level 1 runtime. Those remain separate gameplay systems described in docs/LEVEL1_CRATE_SYSTEM_SPEC.md.

## Asset quality gate

Reject an asset if it contains melted or intersecting geometry, implausible dimensions, decorative details unsupported by the lore, noisy damage applied everywhere, stretched UVs, incorrect normal-map convention, excessive polygon density, or unverified external dependencies.

A model is not production-approved merely because Blender exports it successfully. Approval requires an in-engine visual, scale, material, lighting, performance and interaction review.
