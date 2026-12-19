---
name: destruction
description: >
  Designs and builds destructible objects and environments: pre-fractured meshes (Voronoi,
  slices, authored pieces), damage thresholds and clustering, debris lifetime and pooling,
  sleeping, cheap cosmetic debris versus gameplay destruction, network authority, and Unreal
  Chaos Geometry Collections, Unity, Godot and web paths. A script checks the worst-case active
  bodies, triangles and physics time against a budget. Use for breakable walls, crates,
  "everything explodes", collapsing buildings or "destruction kills the frame rate". Not for
  explosion visuals (use vfx) or vehicle handling (use vehicle-physics).
---

# Destruction

Delivers destruction that reads well and stays inside the frame: a table of destructibles in
`docs/destruction.json` checked by `scripts/destruction_budget.py`, fractured assets made
offline, damage rules, debris cleanup, and a stress test where the worst case happens at once.

## When to use

- The game has breakable props, walls, cover or buildings, or crash damage.
- "Make the walls breakable", "the frame rate dies when things explode", "debris floats",
  "pieces fall through the floor", "destruction desyncs online".

**Not this skill:** explosion and dust effects (`vfx`); vehicle handling and crash forces
(`vehicle-physics`); general solver and timestep settings (`physics-tuning`); the meaning of
destruction in level flow and cover (`level-design`, `combat-design`).

## Inputs

1. `docs/game-sheet.md` and `.forjia/decisions.json`: is destruction cosmetic or does it change
   play (open new paths, remove cover)?
2. `game.yaml`: engine, devices, multiplayer.
3. `docs/performance.md`: physics budget per frame (`performance-budgets`).
4. Choose fracture method, chunk counts and cleanup yourself and say what you chose; ask only the
   card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let a bot run the stress test in step 7.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What can players break? | Props and marked walls that open paths (readable, budgetable) / Most of the environment, cosmetic only / Whole buildings that collapse (heavy, design-defining) | *Always*, at step 1 |

## Workflow

1. **List destructibles** in `docs/destruction.json` from `assets/destruction.json`: id, chunk
   count, triangles per chunk, how many can break at once, debris lifetime, gameplay or
   cosmetic, and the frame budget for physics.
2. **Check**: `python scripts/destruction_budget.py docs/destruction.json`. Reduce chunks,
   simultaneous breaks or lifetimes until it passes.
3. **Fracture offline**: Voronoi or slices in Blender (Cell Fracture add-on) or the engine's
   fracture tool; interior faces get their own material. Keep a whole, unbroken mesh for the
   intact state (one draw call).
4. **Damage rules**: health or strain threshold per object; clusters break into big pieces
   first, then small ones (Chaos damage thresholds per cluster level); anchors keep a wall's base
   fixed.
5. **Swap on break**: hide the intact mesh, spawn chunks from a pool with the impact impulse;
   small chunks become non-colliding or particle debris.
6. **Cleanup**: chunks sleep on settle, lose collision after a few seconds, fade or sink after
   their lifetime; a global cap removes the oldest debris first.
7. **Stress test**: break the worst case at once (every destructible in the busiest view) and
   record physics time and frame time; it must stay within the budget.
8. **Network**: gameplay destruction is decided by the server or lockstep core and sent as an
   event (object id, fracture seed or pre-fractured state, impulse); debris stays local and
   cosmetic.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Chunks per prop | 8 to 30; walls 20 to 60 | Common practice |
| Debris lifetime | 5 to 15 s, then fade or sink | Common practice |
| Collision on small chunks | Off below about 0.2 m | Common practice |
| Active rigid bodies on PC | 200 to 500 in the worst frame; half on consoles, a quarter on phones | Common practice |
| Interior material | Separate material slot for inside faces | Common practice (Blender Cell Fracture, Chaos) |
| Gameplay vs cosmetic | Only gameplay pieces replicate | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | A few pre-broken props swapped on hit, debris fades in 5 s. |
| indie | Checked budget, pooled chunks, sleep and cleanup, stress test. |
| aa | Cluster levels, anchors, gameplay destruction replicated as events, LOD for debris. |
| aaa | Chaos or equivalent with caching for set pieces, streaming of destroyed states, server-side structure simulation. |

## Review gate

- **Budget** (always): `python scripts/destruction_budget.py docs/destruction.json --json`
  exits 0.
- **Stress test** (indie and up): a frame-time log of step 7 on the weakest device holds the
  frame budget.
- **Cleanup** (always): 60 s after the stress test, the active body count is back to the
  scene's resting count (logged).

## Gotchas

- Frame rate collapses on a big explosion → every chunk simulated with collision → fewer
  chunks, no collision for small ones, sleep thresholds, global cap.
- Debris jitters forever → sleep disabled or thresholds too low → enable sleep, raise
  linear and angular sleep thresholds.
- Chunks fall through the floor → small fast pieces tunnel → continuous collision for large
  pieces, kill small pieces below the world.
- Walls float after the base breaks → no structural check → anchors and a connectivity check
  that drops unsupported clusters.
- Different rubble on each client → physics run separately → replicate only gameplay results;
  debris may differ.
- Holes show nothing inside → interior faces without material → separate interior material.

## Explain to the user

"Things can now break apart in the places you chose. The pieces are cut ahead of time, so
breaking costs little, and they disappear after a few seconds so the game stays smooth. A
script checked the worst case against the frame budget and I blew everything up at once to
prove it."

## Resources

- `assets/destruction.json`: example table to copy to `docs/destruction.json`.
- `scripts/destruction_budget.py`: worst-case bodies, triangles and physics time; run after
  adding or changing a destructible.
- `references/destruction-recipes.md`: read when fracturing in Blender, setting up Chaos
  Geometry Collections or building chunk pools in Unity, Godot or the web.

## Related skills

- `vfx`: dust, sparks and explosion effects that hide the swap.
- `physics-tuning`: sleep, CCD and solver settings.
- `vehicle-physics`: crash damage.
- `netcode-authoritative`, `deterministic-simulation`: replicating gameplay destruction.
- `performance-budgets`: the physics budget.
- `decision-cards`: how every question here is asked.

## Sources

- Unreal Engine documentation, "Chaos Destruction" and "Geometry Collections" (fracture,
  clusters, damage thresholds, caching).
- Blender manual, Cell Fracture add-on (Voronoi fracture with interior material).
- Erin Catto, "Physics for Game Programmers" talks (sleeping, islands), GDC.
- Chunk counts, lifetimes and body caps are common practice.
- Last verified: 2026-12-19. `destruction_budget.py` is tested on fixtures.
