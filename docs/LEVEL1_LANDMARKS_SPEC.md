# Level 1 landmark assets

## Source-backed navigation context

Source: [Level 1 — "Habitable Zone" (Backrooms Wikidot)](https://backrooms-wiki.wikidot.com/level-1)

The current article describes the Halls as wide, open areas with bland, discolored walls and occasional concrete pillars. Its Navigation section names an electric panel as one possible landmark alongside a table, colored pillar or crate. It explains that perceived distance is unreliable and advises keeping a selected landmark in view while approaching it.

The page does **not** specify a particular electrical-panel model, manufacturer, enclosure dimensions, door style, switch count, labels, warning decals, wiring arrangement or whether a given panel is powered. Those details must not be presented as canon.

## Scratch-authored electrical-panel candidate

Source generator: `tools/blender/create_level1_electrical_panel.py`

This model is an art-direction interpretation of the electric-panel landmark, authored from scratch in Blender. It is intentionally a generic industrial wall-mounted enclosure rather than a replica of a named real-world product.

### Proposed design decisions (not canon facts)

- Approximate outer dimensions: 0.48 m wide × 0.62 m high × 0.18 m deep.
- Muted grey-green painted sheet-metal cabinet with restrained bevels, separate fasteners, sparse localized edge chips and a subdued dark gasket seam.
- Independent front door with a true hinge-axis origin and a simple mechanical quarter-turn latch.
- Interior mounting plate, upper and lower DIN rails, generic unmarked breakers, two terminal rows, compression cable glands, routed insulated conductors and two low-profile door stiffening ribs, visible only when the door is opened.
- No manufacturer name, logos, written labels, warning triangle, numeric markings, glowing indicators, animated sparks or decorative lights.
- Cabinet and door are separate GLB nodes so future runtime interaction can rotate the door about its hinge pivot.

The dimensions, cabinet finish, internal components, wire colors and latch mechanism are design choices. They are not claimed as Wikidot descriptions. The panel's intended role is to act as a readable Halls navigation landmark, not a source of power, puzzle or electrical gameplay by default.

### Files and generation

- Blender source: `tools/blender/create_level1_electrical_panel.py`
- GLB validator: `tools/blender/validate_level1_electrical_panel.py`
- CI workflow: `.github/workflows/blender-electrical-panel-validation.yml`
- Preview-only wall: the repository's CC0 Poly Haven Concrete Wall 008 PBR material. It is used for the studio renders only and is excluded from the panel GLB.
- Blender version: pinned to 4.5.17 LTS.

The Blender workflow generates:
- editable `.blend` source,
- closed-door GLB,
- closed and open-door 1200 × 1200 inspection renders (the open view frames both the cabinet and the full door swing),
- a Rapier collider JSON sidecar, and
- a machine-readable GLB/sidecar validation report.

The generated files are uploaded as the GitHub Actions artifact `level1-electrical-panel-blender-build`. They are not automatically committed as production assets.

### Collision metadata

The collider sidecar is expressed in glTF Y-up meters and uses Rapier cuboid half-extents. The moving door collider must disable contact against its owning cabinet body to avoid self-collision at the hinge while retaining contact with the environment:

- Cabinet: one conservative enclosure cuboid.
- Door: a separate local cuboid centered relative to the left hinge-axis origin.

This is collision metadata only. The playable runtime still needs to create the corresponding Rapier colliders and implement hinge constraints, door interaction, blocking and collision filtering. No runtime behavior is implied by the model.

### Acceptance gate

Before approving this landmark for placement:
1. Inspect both renders and the editable Blender file.
2. Confirm the door pivot actually rotates around the three visible hinge barrels.
3. Confirm the breaker modules, wiring and mounting plate remain inside the cabinet volume.
4. Check the panel's visual scale against a player, wall and pillar in the actual Level 1 environment.
5. Inspect the muted painted-metal response under Level 1 lighting; reject plastic-looking, overly glossy or futuristic finishes.
6. Validate collision placement and door clearance in the game physics scene.
7. Revisit the design against the source page and remove invented visual details that distract from the simple landmark role.

The panel remains an authored candidate until that in-engine review is completed.
