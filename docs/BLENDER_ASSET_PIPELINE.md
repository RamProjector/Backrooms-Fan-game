# Blender procedural asset pipeline

## First authored source asset: Level 1 featureless crate

Source generator: tools/blender/create_level1_featureless_crate.py

This is a Blender Python source generator that produces an editable .blend, a GLB, inspection renders and a Rapier collider sidecar. The current geometry is built from broad plywood panels, perimeter rails and corner posts; it uses the repository's acquired Poly Haven Plywood 2K PBR maps. The body and removable lid export as two separate game nodes.

### Lore boundary

The current Level 1 article describes featureless wooden boxes found on shelves or floors. It does not define exact dimensions, board count, lid construction, joinery, or hardware. The current reference image shows broad, continuous wooden faces with simple perimeter framing. The generator uses that visual direction without copying agent-applied labels or markings:

- Default closed dimensions: 0.60 m wide × 0.45 m deep × 0.40 m high.
- Broad, recessed plywood panels form the base and four sides.
- Four square-section corner posts and top/bottom perimeter rails frame the walls.
- The removable lid is a broad plywood insert with four flush perimeter battens; it seats on the wall/frame tops.
- Plywood panel thickness: 12 mm. Frame member width: 24 mm.
- The body origin is at the bottom center; the lid has an independent center pivot.
- No agent markings, red numbering, labels, logos, rope, locks, handles, metal corners or decorative trim.
- Small edge breaks only; no exaggerated bevels or artificial damage.

The Wikidot calls the objects featureless wooden boxes but does not prescribe these dimensions, material species, joinery or lid construction. The frame/panel layout is an art-direction interpretation of the reference image, not a canon construction blueprint. The automated Blender build and renders exist; in-engine style, lighting, material-scale, collision and interaction review remains pending.

### Requirements

- Blender 4.5 LTS or later. The automated build pins Blender 4.5.17 LTS.
- Blender's bundled glTF 2.0 exporter.
- The repository's Plywood 2K PBR maps at `public/assets/level-1/plywood/`. The generator deliberately fails if the diffuse, ARM, OpenGL normal or roughness maps are missing. Poly Haven describes the source surface as continuous, even and low-sheen, with a nominal 0.5 m × 0.5 m tile. The older Wooden Planks material remains acquired for evaluation but is not used on the current broad crate faces.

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
    CRATE_TEXTURE_DIR=public/assets/level-1/plywood
    CRATE_CONCRETE_TEXTURE_DIR=public/assets/level-1/concrete_floor_worn_001
    CRATE_CONCRETE_WALL_TEXTURE_DIR=public/assets/level-1/concrete_wall_008
    CRATE_WIDTH=0.60
    CRATE_DEPTH=0.45
    CRATE_HEIGHT=0.40

The script saves an editable .blend, a GLB, three 1200 × 1200 renders (closed studio, lid removed, and a Level 1 concrete floor/wall context), and a Rapier collider JSON sidecar. The context render uses the repository's CC0 Concrete Floor Worn 001 and Concrete Wall 008 materials with a cool overhead key and restrained front-side fill. The floor, wall and lights are preview-only staging and are excluded from the game GLB. The Plywood albedo receives a subtle warm/aged color correction, while its continuous linear grain is mapped at the source's 0.5 m physical tile scale. Actual in-game response still needs review under the real Level 1 lighting. The `Blender crate build and render validation` workflow runs the generator in headless Blender, validates GLB structure, mesh attributes, embedded PBR maps, body/lid contact and collider bounds, then uploads the model, editable source, previews, sidecar and report as a GitHub Actions artifact. The `publish-level1-blender-assets` workflow repeats the build and validation before packaging the source, GLB, collider metadata, checksums and license record into the branch. Publication to the branch does not confer production approval.

### Automated GLB and collider validation

Run the exported-asset validator independently with:

    python tools/blender/validate_crate_glb.py --input path/to/level1_featureless_crate.glb --colliders path/to/level1_featureless_crate_colliders.json --report path/to/validation.json

The validator checks the GLB 2.0 container, embedded buffers and images, exact body/lid nodes and meshes, required vertex attributes, triangle topology, shared PBR maps, baked PNG albedo and the body/lid contact plane after the glTF Y-up export transform. It also validates the sidecar's coordinate system, units, one bottom-assembly cuboid, four upper-wall cuboids, a separate lid cuboid, positive Rapier half-extents, exact bounds and pairwise non-overlap of all five body colliders.

### Rapier collider sidecar

The sidecar is expressed in **glTF Y-up meters**, matching the GLB export coordinate system. Each cuboid uses half-extents in X/Y/Z order, suitable for `ColliderDesc.cuboid(hx, hy, hz)`. The body uses five face-to-face boxes: one thin bottom assembly collider covering the lower perimeter rails and plywood floor, plus four upper wall shells. Each upper wall shell spans the combined thickness of the 24 mm perimeter frame and 12 mm recessed plywood panel. Front/back shells own the full width; left/right shells are trimmed between them. The bottom shell ends exactly where the upper wall shells begin, and all four wall shells meet at the corners without volumetric overlap. The boxes cover the visible structural surfaces while preserving the empty crate interior. The removable lid has its own cuboid centered on the lid node origin. The exported-GLB validator checks exact centers and half-extents for each collider and rejects any pair with positive-volume intersection. The sidecar is not a running physics integration: runtime code must create the corresponding Rapier colliders and attach the lid collider to the lid's own rigid body.

### Required review before game integration

1. Inspect all three automated PNGs (closed studio, lid-removed and concrete floor/wall context), then open the .blend source or import the GLB into Blender. Confirm that the faces read as broad continuous plywood panels with a restrained structural frame, not stacked horizontal slats.
2. Verify dimensions and floor placement using the metric scene units. The generator checks body bounds, lid bounds and the wall/lid contact plane before export; a separate standard-library validator checks the exported GLB node graph and contact plane.
3. Inspect UV scale and grain direction on the main panels and frame rails. The broad faces should have continuous, legible grain with no stretched seams or obvious texture repetition.
4. Confirm the Plywood diffuse, ARM, OpenGL normal and roughness maps are assigned correctly. Keep the surface low-sheen and naturally aged; reject plastic-looking gloss, exaggerated grain, fake dirt overlays or freshly varnished appearance.
5. Inspect the concrete floor/wall context view under the cool overhead key and restrained front fill as a material sanity check, then inspect the crate in actual Level 1 lighting. The preview is not the final in-game approval.
6. Measure triangle count, draw calls, texture memory and collider cost in the target runtime.
7. Use the generated Rapier sidecar to create one bottom-assembly collider, four upper-wall colliders and one separate lid collider. Preserve glTF Y-up meters and the empty interior; do not use one solid crate-sized collider or render-mesh collision by default.
8. Confirm lid interaction and physical behavior in the actual game before production approval.

### What this does not implement

This model source does not implement crate spawning, appearance behind the player, Flickering-triggered appearances, observation-based disappearance, contents generation, searching, inventory, physics interactions, or the Level 1 runtime. Those remain separate gameplay systems described in docs/LEVEL1_CRATE_SYSTEM_SPEC.md.

## Asset quality gate

Reject an asset if it contains melted or intersecting geometry, implausible dimensions, decorative details unsupported by the lore, noisy damage applied everywhere, stretched UVs, incorrect normal-map convention, excessive polygon density, or unverified external dependencies.

A model is not production-approved merely because Blender exports it successfully. Approval requires an in-engine visual, scale, material, lighting, performance and interaction review.


## Level 0 structural anomaly modules

Generator: \`tools/blender/create_level0_structural_anomalies.py\`.

The hosted Blender 4.5.17 build exports three separate GLBs and one editable Blender project: a reusable 8 m pillar-grid cell, a grouped 3 × 3 open-pit cluster without a bottom, and a pale arch-transition module with a genuine opening. Materials reuse the acquired ambientCG Carpet 016 and Wallpaper 001 A maps.

Run from the repository root:

\`\`\`bash
blender --background --python tools/blender/create_level0_structural_anomalies.py
python tools/blender/validate_level0_structural_anomalies.py --input-dir artifacts --report-dir artifacts
python -m unittest discover -s tools/blender -p 'test_level0_structural_anomalies.py' -v
\`\`\`

The validator checks required GLB node sets, embedded PBR textures, triangle topology, glTF Y-up sidecars, open-pit clearance and arch jamb/curve collision coverage. The hosted workflow renders 1600 × 1200 previews, creates SHA-256 records and publishes the models as evaluation-only. Static geometry does not implement Level 0 rarity, Peripheral Shift, blackout state, fall handling or runtime integration.
