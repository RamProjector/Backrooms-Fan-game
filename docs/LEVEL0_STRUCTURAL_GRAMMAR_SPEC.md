# Level 0 — Structural and Environmental Grammar

## Purpose and source boundary

This document defines the game's procedural architecture rules for Level 0: **Threshold**. It translates the current Backrooms Wiki article into mesh-generation, streaming, lighting, audio and encounter constraints. It is an implementation specification, not a claim that the Wiki publishes numeric spawn rates or engineering dimensions.

Primary lore reference: https://backrooms-wiki.wikidot.com/level-0

The article describes an immense, shifting office/retail-like maze with yellowish-beige wallpaper, damp continuous carpet and irregular fluorescent lighting. Its named structural abnormalities are arches, pillar rooms, grouped floor holes, blackout zones, red rooms and layout changes. The article does **not** define named "sectors" as separate canon regions. The game may divide the world into streaming sectors internally, but those sector IDs must remain technical partitions rather than diegetic sublevels.

The rules below separate two things:

- **Lore anchors:** features the current article actually describes. These should not be contradicted.
- **Project tuning:** dimensions, distance thresholds and rarity budgets selected for this game's desired pacing. These are provisional gameplay values, not canon facts.

## 1. Baseline Level 0

The baseline environment must remain the dominant experience. Structural anomalies are rare interruptions, not a theme park of set pieces.

### Architecture

- Use irregularly segmented rooms, hallways and occasional stairs. Do not build one repeating office corridor and tile it indefinitely.
- Keep an office/retail back-room vocabulary: plain wall runs, corners, dead ends, transition rooms, occasional outlets or wall damage, and fluorescent fixtures.
- Make rooms similar in broad character but not identical in proportions or layout. Vary corridor lengths, junction spacing, ceiling heights, wall returns and room footprints within restrained ranges.
- Starting art-direction ranges: ceiling height 2.4–3.3 m; corridor clear width 1.8–4.0 m; common room spans 4–14 m. These are production dimensions, not lore specifications.
- Preserve the feeling of mundane construction. No ornate gothic trim, industrial concrete halls, science-fiction panels or decorative architectural language unless a specific anomaly calls for it.
- The walls should read as pale yellow-beige under neutral viewing, with the familiar sickly-yellow appearance emerging under the fluorescent lighting. Avoid saturating the albedo into flat mustard yellow.
- The floor is one continuous carpet system across normal rooms. Avoid visible tile seams, modular carpet squares or hard floor strips used merely to hide chunk boundaries.

### Surface and fixture use

The repository already contains candidate assets for this environment:

- `public/assets/level-0/carpet016/` — ambientCG Carpet 016 scan candidate, CC0 1.0, with color, AO, displacement, OpenGL normal and roughness maps. Start near its reported physical scan size rather than stretching it arbitrarily.
- `public/assets/level-0/wallpaper001a/` — ambientCG Wallpaper 001 A, CC0 1.0. It is a neutral woodchip substrate; apply a restrained sickly-yellow color grade while retaining the normal and roughness detail. Do not claim the exact wallpaper print is canon.
- `public/assets/level-0/mounted_fluorescent_lights/` — Poly Haven fixture candidate, CC0 1.0. Inspect the individual mounting variants; do not assume every chain or hook arrangement fits the low ceiling.

These are acquired material/fixture candidates, not proof of final visual approval. Confirm physical scale, texture tiling, normal orientation, roughness response, UV continuity and draw-call/memory cost in the running scene before production use.

### Moisture and audio

- Carpet is damp by default, but moisture should be spatially varied: darkened fibers, shallow pooling and occasional denser wet patches rather than a uniformly glossy floor.
- The article reports a wide range of contaminated fluids in the carpet. Never imply carpet moisture is safe drinking water. Do not label generic puddles as safe Almond Water.
- Fluorescent buzzing is a major ambient layer. Its volume can fluctuate; occasional extreme peaks are a hazard, not a constant loud drone.
- Whispering, familiar voices and scratching behind walls are ambiguous reports. Use them as uncertain sound events; do not turn them into confirmation that a visible monster exists.
- Level 0 has no confirmed entity population. Do not add routine enemy patrols or combat encounters. The article mentions unverified dark figures, not a confirmed bestiary.

## 2. Rarity and distance model

Pillar rooms and pit clusters must share the same rarity budget. Both should be uncommon enough that a wanderer can travel a long time without seeing either. Arches are rarer still by project direction. Their placement should respond to explored distance, not to how many chunks happened to load.

Use cumulative **route distance walked** rather than straight-line distance from spawn. Level 0 is non-Euclidean; Euclidean radius is not a reliable measure of exploration depth. The generator must use deterministic, seeded event rolls so revisiting or reloading a region cannot create a different anomaly.

The following are starting gameplay targets. They are deliberately explicit for implementation and must remain configurable:

| Feature | Earliest eligible route depth | Target encounter interval after eligibility | Relative rarity |
|---|---:|---:|---|
| Massive pillar room | 2.0 km | 10–18 km of further route travel | Very rare |
| Grouped pit cluster | 2.0 km | 10–18 km of further route travel | Very rare; same budget as pillars |
| Arch transition room | 1.0 km | 20–32 km of further route travel | Extremely rare |
| Blackout zone | 1.5 km | 8–15 km of further route travel | Rare |
| Red-room proximity | 3.0 km | 30–55 km of further route travel | Extremely rare |

Implementation guidance:

- Convert the intervals into a distance-based hazard rate (for example, an exponential/Poisson arrival process) rather than a fixed chance per generated chunk. This keeps rarity stable when chunk dimensions or streaming distance change.
- Give each anomaly family its own deterministic random stream derived from world seed and anomaly family. Store event decisions with the generated region so save/reload does not reroll them.
- Do not force an anomaly at the exact eligibility threshold. The threshold only makes it possible; the event may occur much later.
- Do not stack multiple major abnormalities into one small room. A pillar room should not also contain a dense pit grid and an arch gallery unless a specific authored set piece calls for it.
- Use the ranges as the default tuning envelope. Any later change to rarity must be described as a gameplay adjustment, not as newly discovered canon.

## 3. Structural abnormalities

### 3.1 Pillar rooms

**Lore anchors:** Massive pillar rooms occur occasionally, can stretch for miles and always use a lattice/grid arrangement. Carpet is shallower in these sections. Paths behind the wanderer may shift, creating asymmetrically placed pillars and confusing routes.

**Project implementation:**

- Make the column field a true regular lattice across the currently visible region. Do not scatter columns randomly.
- Give columns a restrained office-structure appearance: broad square or rectangular supports with plain painted/papered surfaces matching the Level 0 palette. Do not turn them into grey concrete parking-garage pillars.
- Use a repeating mesh/instancing grid and stream it in chunks. A room may continue for multiple kilometres; do not attempt to build one monolithic mesh covering the entire anomaly.
- Initial art-direction ranges: 0.8–1.8 m column width, 3.2–5.0 m height, 8–14 m grid spacing. These are tuneable construction values, not values supplied by the article.
- Preserve shallower carpet coverage or reduced pile depth relative to the baseline.
- Keep the grid regular in the visible forward field. Apply any post-observation path distortion behind the player only, by changing corridor connections or selected column relationships after they leave view. Never slide or warp a column in the player's current sightline.
- The room's long axis should plausibly continue beyond the loaded horizon. It should feel like the player has entered a much larger architectural system, not a decorated 30 m chamber.

### 3.2 Grouped pit clusters

**Lore anchors:** Holes lead deep into the floor, are pitch black, and light penetrates only a few feet. They appear in close groups and grid patterns; some clusters are large or dense. The destination and outcome of a fall are unknown.

**Project implementation:**

- Pits must arrive as a cluster, not isolated random holes sprinkled throughout normal corridors.
- Use a legible grid or partial grid with small positional irregularities. Some groups can be dense or large, but leave bypass routes where the lore says clusters are usually simple to avoid.
- Initial art-direction range: 4–16 openings per cluster, with varied openings around 1.0–2.6 m across and roughly 1.5–4.0 m between centers. Vary the opening sizes and group footprint without abandoning the grouped-grid character.
- Construct real floor openings and rim geometry. Do not place a black circular decal over a solid floor and pretend it is a hole.
- The interior must have no visible bottom. Do not add a glowing floor, visible liquid surface, cable ladder, stairwell or invented destination. The article explicitly leaves the fate of someone who falls unknown.
- Use an unlit/dark interior with very rapid light falloff; the beam should reveal only the near lip and a short depth, not the pit's full height.
- Provide collision on the floor around the opening and an accurate rim boundary, but no walkable collider spanning the void. Keep the fall trigger separate from the render mesh.
- Fatigue/dehydration can make the traversal more dangerous, but the geometry should remain dangerous even when the player is rested.

### 3.3 Arch transition rooms

**Lore anchors:** Pale walls with archway openings generally appear at dead ends or transition rooms. Carpet is deeper in these sections. Some openings are only large enough for a small person to rest briefly. Arch rooms tend to remain stable and do not shift behind the wanderer as readily as baseline rooms.

**Project implementation:**

- Treat an arch room as a rare transition/dead-end geometry, not a long decorative arcade or a new architectural style.
- Use pale, slightly desaturated wall surfaces. Make openings physically cut through the wall; do not fake them with a dark texture painted on a rectangular wall.
- Most arches should lead to a short recess, dead end or adjoining transition space. Only some should be comfortably walkable; a few can be narrow resting alcoves.
- Increase carpet pile depth and visible dampness compared with baseline rooms. Avoid turning the carpet into a plush clean rug.
- Reduce the local layout-shift probability. Once the player has passed through, the room should be a comparatively reliable spatial reference.
- Keep arch construction plain. No stone voussoirs, gothic ribs, ornate columns or monumental cathedral scale.

### 3.4 Blackout zones

**Lore anchors:** A blackout zone is an entire section with no lighting, not merely a hallway where one or two fixtures happen to be broken. Traversal is very difficult, the layout shifts behind the low-visibility field, walls are rougher, the environment is intensely quiet, and floors may be recessed and filled with ankle-deep fluid.

**Project implementation:**

- Generate a contiguous zone volume covering multiple connected rooms/hallways. It must have no functioning fluorescent fixtures or local emissive light sources.
- Remove the ordinary fluorescent buzz inside the zone. The absence of the sound is part of the transition; do not substitute an arbitrary monster roar.
- Use rougher wall material/geometry than baseline, while preserving the basic Level 0 construction vocabulary.
- Recess the floor in selected areas and use an ankle-deep unknown-fluid surface. Do not identify the fluid as a particular substance without authored evidence.
- Make layout changes behind the player more frequent than in ordinary rooms, but keep the currently visible area and immediate footing stable. Use the first visible light or a distant fluorescent buzz as a possible navigation cue.
- Do not simulate the zone by simply setting exposure to zero or placing a black fog cube around the camera. Geometry, lighting, acoustics and streaming state must all agree.

### 3.5 Red rooms

**Lore anchors:** Red rooms are disconnected sections that form closed loops and become effectively unbreachable once fully entered. Proximity can cause claustrophobia and paranoia. Carpet becomes thick, sticky and coarse; wallpaper may peel to reveal crimson underneath.

**Project implementation:**

- Treat a red room as a serious avoidance hazard, not a regular red-tinted office variant.
- Seed warning cues before full entry: color shift, peeling wallpaper and increasingly coarse/sticky carpet.
- The route graph must close into a loop with no reliable exit after the player fully crosses the threshold. Do not provide a convenient back door or a scripted guaranteed escape.
- Psychological pressure should rise with proximity and enclosure. Do not add a confirmed monster merely to make the room threatening.
- Keep the event extremely rare. The red material treatment belongs to the anomaly and should not bleed into baseline Level 0.

## 4. Peripheral Shift, isolation and non-Euclidean continuity

- Peripheral Shift is not a constant random reshuffle. The article describes layout warping when areas are no longer directly observed, and notes that some areas are less likely to shift.
- Use a visibility/observation envelope: protect visible geometry, the current room's floor, active collision contacts and the player's immediate escape space. Schedule topology changes behind the player or outside the visible field.
- Apply changes as deterministic topology transactions. Never teleport a visible wall through the player, move a pillar in front of them, or alter the floor collider under their feet.
- Arches are a lower-shift exception. Pillar rooms may retain a regular forward grid while paths behind the player become asymmetrical. Blackout zones may use stronger rear-field changes.
- The Isolation Effect is persistent: people who enter together cannot find one another, and shouting, notes and path marks do not solve the separation. Do not make Level 0 a co-op meeting level. The article mentions one improbable room where people can see one another; treat that as a separate ultra-rare exception if implemented.
- Keep Level 0's entity status unconfirmed. Shadow-figure reports are ambiguous. Do not populate it with routine hostile AI.

## 5. Geometry, materials and streaming requirements

- Use smooth polygonal meshes and real openings, not voxel terrain or painted-on geometry.
- Keep mesh modules independently instanced/disposable. Long pillar lattices and baseline corridors must stream in and out without duplicating thousands of unique meshes.
- Preserve one continuous carpet visual system across chunk boundaries. UVs and texture scale must not reset visibly at every cell.
- Use actual PBR maps from the acquired CC0 packs. Maintain the correct normal convention and channel packing; do not flatten roughness or bump detail to achieve a stronger yellow tint.
- Use a restrained Level 0 palette: brownish-beige/yellow wallpaper, damp beige carpet, aged white/off-white ceiling fixtures, and localized anomaly materials. Never inherit Level 1's grey concrete palette.
- Keep anomaly geometry and environmental state separate: a pit opening is geometry/collision; the darkness is lighting/material; the fall is a gameplay trigger. A blackout is a zone state plus material/lighting/audio treatment, not a post-process effect alone.
- Seed all generated geometry and topology. Reopening a save or regenerating a known region must reproduce the same structure.

## 6. Acceptance checklist

A Level 0 build is not ready for gameplay review until all of the following are true:

1. Baseline halls remain visually dominant; anomaly events do not appear as a repeating set-piece sequence.
2. Pillar rooms and pit clusters use the same rarity budget and only become eligible after substantial route exploration.
3. Pillar rooms visibly use a regular column lattice and can continue for kilometre-scale distances through streaming.
4. Pit openings form close grid groups, have no visible bottom, and have no walkable collider over the void.
5. Arch rooms are very rare, pale, placed at dead ends/transitions, have deeper carpet and remain locally stable.
6. Blackout zones span connected spaces with no functioning lights or fluorescent hum, rougher walls and selected recessed wet floor areas.
7. Red rooms have readable warning cues and a closed-loop topology after full entry.
8. Peripheral Shift changes unseen topology without moving visible geometry or breaking current player footing.
9. Isolation Effect remains intact; Level 0 has no routine confirmed entity encounters.
10. Physical scale, PBR response, carpet continuity, streaming memory and collision bounds are checked in the actual game runtime.

## Lore and license notes

This spec paraphrases structural details from the current Level 0 article: https://backrooms-wiki.wikidot.com/level-0. The article's listed anomalies and their behaviours are lore anchors; all numeric dimensions, distance budgets, geometry construction values and probability tuning in this document are project-authored gameplay decisions. Preserve the source attribution and CC BY-SA 3.0 terms when redistributing adapted textual material. Do not copy the article's prose into in-game signage or dialogue.


## 7. Static geometry candidate modules

The first Blender geometry pass is separated into three independently exportable assets:

- **Pillar-grid cell:** one 8 m × 8 m cell with a centered 1.10 m × 1.10 m, 3.20 m-tall column and shallow-pile carpet. The streamer instances the cell on a regular grid; the preview shows a 4 × 4 field. These are project-tuning dimensions.
- **Grouped pit cluster:** one 7.2 m × 7.2 m patch with nine openings in a 3 × 3 grid. Opening diameters vary from roughly 1.1 m to 1.9 m. Carpet ring geometry surrounds each hole; dark shaft walls have no bottom cap. The fall destination remains unknown.
- **Arch transition:** one 8 m-wide pale wallpaper wall with a genuine 1.8 m-wide semicircular opening and deeper carpet. It is a plain transition/dead-end module, not a gothic arch or decorative arcade.

The hosted build uses Blender 4.5.17 and exports three GLB 2.0 modules with Rapier reference sidecars in glTF Y-up meters. The pillar cell has two fixed cuboid proxies. The pit cluster uses four non-overlapping floor plates per opening; validation rejects plates intruding into the void. The arch uses lower jamb/pier colliders, a header and 24 rotated cuboids approximating the curved band; validation protects walk-through clearance.

**Status:** static evaluation candidates only. The actual game still needs in-level checks for scale, visual repetition, carpet continuity, lighting, player collision, streaming memory and performance. The meshes do not implement rarity, spawning, route graph changes, non-Euclidean topology, Peripheral Shift, blackout lighting/audio or pit-fall gameplay.
