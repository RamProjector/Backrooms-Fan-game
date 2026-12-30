# Level 1 crate system specification

**Status:** Lore-backed design specification. This is not yet implemented in the playable runtime.

**Scope:** Level 1 Halls. Do not treat the wooden material as a complete prop or as a substitute for the anomalous crate lifecycle and contents systems.

## 1. Canonical observations

Source: https://backrooms-wiki.wikidot.com/level-1

The current article states:

- Crates are featureless wooden boxes.
- They are commonly found on shelves or directly on the floor.
- They can appear behind the wanderer or after a Flickering event.
- They can disappear once they are no longer being looked at.
- They are a resource source. Their contents can be useful, nonsensical, or dangerous.
- The article describes the corridors as barren and lacking resource presence. The primary crate-discovery loop therefore belongs in the Halls, not as random loot scattered through every corridor.

These are the lore constraints. The article does not specify exact crate dimensions, a universal lid design, a fixed loot probability table, or a single construction method.

## 2. Visual asset boundary

The current authored crate candidate uses a **broad plywood panel** material with restrained perimeter framing:

- Primary material: Poly Haven Plywood (CC0 1.0).
- Repository path: public/assets/level-1/plywood/.
- Format: six official 2K JPG PBR maps (AO, ARM, diffuse, displacement, OpenGL normal and roughness).
- Source: https://polyhaven.com/a/plywood; creator Rob Tuytel.
- Nominal source tile: 0.5 m × 0.5 m.
- Acquired package: 19,466,861 bytes; binary commit a83cc5a6e694679c5d7f9a189c318eef6fcaef667bddb0965dd9061215f0dce1.
- Per-file SHA-256, provider MD5, byte counts and URLs are stored in asset-metadata.json and the asset manifest.

The earlier Poly Haven Wooden Planks material is also acquired at public/assets/level-1/wooden_planks/, CC0 1.0, but it is not used on the current crate faces: its strong visible plank seams made the first model read as stacked slats. Keep it as an unused candidate unless a later review establishes a suitable use.

The current model is an art-direction interpretation of the Wikidot reference image: broad recessed plywood faces, four simple corner posts, top/bottom perimeter rails and a separately removable framed lid. The article does not define exact dimensions, materials, joinery or lid construction. The static asset remains unmarked. The reference image's collector-applied labels and markings are not intrinsic crate details and must not be baked into the base model.

Keep it visually plain: no rope handles, locks, logos, manufacturer marks, red numbers, labels, decorative metal corners or ornate fittings. Appearance/disappearance, contents, opening interaction, resource generation and out-of-sight behavior remain separate gameplay systems.

Production approval remains pending until the material and geometry are inspected in actual Level 1 lighting, with correct physical UV scale, material response, memory use, collider behavior and draw calls.
## 3. Proposed implementation architecture

The following are implementation choices, not additional canon claims:

| System | Responsibility |
|---|---|
| CrateDefinition | Serializable dimensions, material reference, lid style, contents seed and stable ID. Keep dimensions configurable because canon gives no fixed size. |
| CrateGeometryFactory | Creates broad plywood faces, a simple perimeter frame/corner-post system, an interior volume and a separately removable lid with minimal reusable geometry. |
| CratePlacementService | Validates shelf/floor anchors, clearance, collision and accessible interaction space. |
| CrateSpawnDirector | Schedules rare Halls-only appearances; can use behind-player placement or a Flickering event as triggers. |
| CrateObservationTracker | Tracks whether the player is looking at a crate and whether it is visually observable. |
| CrateLifecycle | Owns present, observed, opened, emptied, unobserved, disappeared and eligible-to-reappear states. |
| CrateInteractionController | Handles focus, opening, searching, taking items and closing/abandoning the container. |
| CrateContentsGenerator | Creates useful, nonsensical and dangerous contents from a seeded, validated item catalogue. |
| CrateAudit/Telemetry | Development-only event logging for spawns, despawns, search outcomes and test reproducibility. |

Keep these modules independent from the renderer where possible. The mesh displays state; it must not own the anomaly, spawn rules or loot logic.

## 4. Lifecycle and observation behavior

### 4.1 Spawn conditions

- Spawn crates in the Level 1 Halls. Do not routinely generate resource crates in the resource-poor Corridors.
- Supported canon cues are an appearance behind the wanderer or following a Flickering event.
- Use safe, reachable shelf/floor placement anchors. Reject spawn points that intersect walls, props, navigation blockers or the player capsule.
- Do not spawn directly in the player's body, inside a closed wall, or at an impossible unreachable location.
- Avoid a visible pop-in. The player should not see a crate materialize in front of them as an ordinary scripted effect unless a deliberate anomaly sequence has been designed.

### 4.2 Being observed

The article's phrase "disappear once not looked at" is stronger than a simple distance despawn.

**Proposed implementation interpretation:**

- Determine whether the crate is within the player's view direction and has an unobstructed line of sight.
- Use a short configurable observation grace interval to avoid flicker when the camera jitters at the edge of the box.
- When the crate becomes unobserved, make it eligible to disappear according to the level's anomaly state.
- Do not use distance alone as the disappearance rule.
- Do not despawn a crate during an active search animation, while the player is holding an item taken from it, or while the player is physically interacting with its lid. These are interaction-safety choices, not explicit lore requirements.
- Make all timing tunable and deterministic from the world seed for reproducible tests.

The exact field-of-view threshold, grace interval and whether opened/emptied crates disappear immediately are balancing decisions; do not claim that the article defines them.

## 5. Contents and searching

- The container should be searched; contents must not be auto-granted when the player looks at or touches the box.
- Contents should support useful supplies, nonsensical objects and dangerous items.
- Keep resource categories data-driven: food, water, batteries, clothing, medical supplies, tools, entertainment and miscellaneous objects are examples described by the article.
- Potentially harmful contents require inspection feedback; do not make every crate a guaranteed reward.
- Respect inventory capacity and carry weight. The article warns that collecting too much can make movement and escape difficult.
- Loot distribution and hazard weights are game-balance choices, not fixed canon probabilities. Store the random seed and test the generator with deterministic fixtures.

## 6. Physical opening and interaction

The article describes opening crates and tools that can help open some crates or doors; it does not require every crate to share one exact lid construction.

**Proposed initial interaction:**

- A simple removable or hinged top panel, with a small number of reusable board meshes.
- Physical collision on the crate body and lid while the object is being handled.
- A basic search animation and readable interaction prompt.
- Optional tool-assisted opening for a subset of crates, balanced against tool durability and noise later.
- Avoid elaborate lock/key hardware or decorative labels.

The player animation, sound and lid mechanics must match the actual box geometry. Do not fake opening by moving the whole box or clipping the camera through the lid.

## 7. Acceptance tests for future runtime implementation

1. Crates spawn only in eligible Level 1 Hall regions by default.
2. Placement works on valid shelves and floors and rejects blocked/unreachable anchors.
3. Flickering-triggered and behind-player spawns are deterministic for a known seed.
4. A crate does not disappear merely because the player moves far away while still looking at it.
5. A crate can become unobserved when the player turns away or an occluder blocks line of sight.
6. Observation grace prevents unstable frame-to-frame disappearance.
7. Active search and item-taking interactions cannot be interrupted by a despawn.
8. Crate contents are generated from a seed and can include useful, nonsensical and hazardous items.
9. Contents respect inventory capacity and carry weight.
10. Corridor generation does not inherit the Halls' ordinary crate spawn rate.
11. All geometry has matching physics colliders; lid and body collision do not allow tunneling or self-intersection.
12. Repeated spawn/search/disappear cycles do not leak Three.js geometry, textures, colliders or listeners.

## 8. Not yet implemented

This repository currently tracks the acquisition pipeline and the verified asset packages. The original game-source archive has not yet been imported into this repository, so this document does not claim that the crate runtime, procedural crate geometry, player observation test, loot generator, or physics interactions are implemented.
