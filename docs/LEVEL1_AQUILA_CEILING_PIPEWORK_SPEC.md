# Level 1 Aquila Sector ceiling-pipework candidate

## Lore basis

Source: [Level 1 — "Habitable Zone" (Backrooms Wikidot)](https://backrooms-wiki.wikidot.com/level-1)

The repository's source review records that the Aquila Sector has grey walls and flooring, large concrete pillars, and small ceiling pipes that leak damp water. This supports a restrained overhead pipework candidate for that sector. It does **not** specify pipe materials, diameters, pressure systems, fittings, hanger design, route, leak positions, or exact dimensions.

Do not distribute this prop as generic Level 1 dressing. It is scoped to Aquila Sector-like areas where overhead service piping is supported by the article. Do not use it to turn the wider Halls or barren Corridors into a dense mechanical plant.

## Original geometry and art direction

Generator: `tools/blender/create_level1_aquila_ceiling_pipework.py`  
Validator: `tools/blender/validate_level1_aquila_ceiling_pipework.py`  
Workflow: `.github/workflows/blender-level1-aquila-ceiling-pipework.yml`

This module is authored from scratch in Blender. It is an original art-direction interpretation, not a reproduction of a named real-world installation or a canon-specific model.

Proposed dimensions and features (not canon facts):

- Approximately 3.2 m long, with two modest-diameter service runs and a compact return/drop at one end.
- Primary run: approximately 52 mm outside diameter; secondary run: approximately 36 mm outside diameter.
- Restrained galvanized and muted painted-steel materials with physically based metallic/roughness values and subtle surface micro-relief.
- Mechanical couplings, one shallow flange, small fasteners, five suspended support stations, threaded hanger rods, and ceiling anchor plates.
- One small downward take-off at a single location. A named `LeakAnchor_Aquila_01` node marks a possible future water-effect attachment point.
- No manufacturer logos, text, warning labels, gauges, glowing lights, animated water, procedural puddles, sparks, or invented machinery.

The exact pipe diameters, number of runs, bends, supports, materials, fittings, and leak location are proposed modeling choices. They are not prescribed by the Wikidot.

## Geometry and performance

- Four authored PBR material groups.
- Static mesh geometry is converted and merged by material to reduce object and draw-call overhead.
- The leak anchor remains a separate named node for future runtime attachment.
- The preview-only ceiling slab, camera, lights, and studio staging are excluded from the exported GLB.
- The editable `.blend` is retained alongside the GLB and previews.

## Collider sidecar

`level1_aquila_ceiling_pipework_colliders.json` uses glTF Y-up meters. It contains conservative fixed-body cuboid proxies for the two straight pipe runs and five support stations. These are broad static proxies, not detailed surface-fitting colliders. The runtime must review and, if necessary, replace them with capsules or compound shapes before gameplay integration.

The sidecar also identifies `LeakAnchor_Aquila_01` as a disabled-by-default `water_leak_emitter_anchor`. This is metadata only. It does not activate a leak, spawn particles, create puddles, damage the player, or implement any gameplay behavior.

## Acceptance gate

1. Inspect the full-module and close-up renders, then open the `.blend` source.
2. Check pipe bends, union spacing, flange bolts, clamp positions, hanger alignment, and the physical plausibility of the ceiling anchors.
3. Confirm the material response remains dull and aged rather than chrome, plastic, or uniformly rusted.
4. Check the complete module against a player, corridor ceiling, and pillar in the real Level 1 scene.
5. Import the GLB into the actual Three.js renderer and inspect tiling, lighting, scale, GPU memory, mesh/material count, and shadows.
6. Create and test the fixed Rapier body using the sidecar proxies; confirm the pipes do not create invisible oversized collision walls.
7. Attach leak VFX only after the runtime and Level 1 environmental simulation exist; keep it disabled by default.
8. Approve for placement only in lore-appropriate Aquila-style areas after in-engine review.

The asset remains a build-validated candidate until this in-game acceptance gate is completed. It is not a playable level integration.
