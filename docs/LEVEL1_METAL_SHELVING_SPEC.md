# Level 1 Gild-sector metal shelving candidate

## Canon observations

Source: [Level 1 — "Habitable Zone" (Backrooms Wikidot)](https://backrooms-wiki.wikidot.com/level-1)

The Level 1 narrative describes a large corridor lined with metal shelves resembling the back rooms of a retail store, with familiar wooden crates stocked on them. The Crates section separately says featureless wooden boxes are usually found on shelves or directly on the floor.

These establish that metal retail-backroom shelving is a lore-supported environmental prop, especially for a Gild-style Halls area. The page does **not** define a particular rack manufacturer, upright profile, shelf count, material finish, dimensions, slot pattern, load rating, or fabrication method.

Do not turn these art-direction decisions into canon facts. Do not distribute this prop throughout the barren Level 1 Corridors; the resource-and-crate loop belongs in the Halls.

## Scratch-authored candidate

Source generator: `tools/blender/create_level1_metal_storage_shelf.py`

The candidate is modeled from scratch in Blender rather than reusing the acquired clean/modern Steel Frame Shelves 01 model.

### Proposed art direction (not canon)

- Overall rack envelope: 1.40 m wide × 0.60 m deep × 2.40 m high.
- Four formed steel C-channel uprights with repeated recessed slot details.
- Four load-bearing sheet-metal deck pans with low folded retaining lips.
- Front/rear support beams, side supports, underside stiffeners, small fasteners and a rear X-brace.
- Muted dark matte powder-coated frame, duller galvanized deck sheets, and sparse localized bare-steel contact scuffs. No chrome/showroom finish or blanket grunge pass.
- No brand marks, labels, stencils, signage, decorative lights, colorful trim or ornate hardware.
- Four shelf surfaces at proposed heights 0.12 m, 0.70 m, 1.28 m and 1.86 m, leaving about 0.14 m above a 0.40 m crate on the top tier.
- The usable deck dimensions are designed to fit two of the repository's 0.60 × 0.45 × 0.40 m wooden crate candidates side by side, with clearance around the crates.

The two-crate arrangement, all dimensions, C-channel construction, shelf count, retaining lips, slot details, X-brace and paint choice are proposed modeling decisions. They are not specific descriptions from the Wikidot.

### Blender output

The pinned Blender 4.5.17 LTS workflow creates:

- editable `.blend` source,
- shelf-only GLB (preview wall, floor, camera, lights and crate props excluded),
- context and empty-rack 1200 × 1200 inspection renders,
- a Rapier static-collider sidecar, and
- a machine-readable geometry/collider validation report and SHA-256 metadata.

The preview context reuses the already acquired concrete PBR materials and the already modeled crate asset when Blender's glTF importer is available. A dimension-matched preview proxy is used only if the crate cannot be imported. None of those preview objects are included in the shelf GLB.

### Collision metadata

The sidecar is expressed in glTF Y-up meters and uses Rapier cuboid half-extents. It describes:

- four upright cuboids spanning the full frame height, and
- four thin deck cuboids for the actual crate-support surfaces.

Deck colliders stop 2 mm short of the upright collision envelopes on each side. The validator rejects positive-volume collider overlap, verifies every expected shelf tier, and confirms that the collider union matches the GLB bounds. Cross-braces, retaining lips, small fasteners and rails remain visual/static structural details; the deck cuboids provide the load-bearing shelf collision surfaces.

This is collision metadata only. The playable runtime must still create the Rapier static body and colliders, instance and position the rack, and implement any crate placement/interaction. No procedural Halls placement, crate spawning, inventory or shelf interaction is implemented by this Blender model.

### Required acceptance gate

1. Inspect the editable .blend and both renders. Check the uprights, shelf pans, braces and fasteners for intersections or implausible construction.
2. Confirm the rack envelope and shelf heights against a player and the actual Level 1 environment.
3. Confirm that two crate assets fit side by side on each shelf without clipping the uprights or retaining lips.
4. Inspect the steel response under the actual Level 1 lighting; reject overly clean, shiny, plastic-looking or futuristic results.
5. Validate static collider fit and shelf contact in the actual Rapier scene.
6. Measure triangles, draw calls, material count, texture memory and render cost in the game.
7. Use this prop in a Gild-style Halls zone only where crate shelves are appropriate; do not populate the resource-poor Corridors with it.

The rack remains a build-validated art-direction candidate until that in-engine review is complete.
