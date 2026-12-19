---
name: ecs-architecture
description: >
  Designs entity component system and data-oriented game code outside Bevy: when ECS pays off
  and when plain objects are better, archetype versus sparse-set storage, small components
  with hot and cold data split, systems ordered by explicit phases, structural changes through
  command buffers, events and relations, jobs and parallelism, with Unity Entities, flecs,
  EnTT and Godot server patterns. A script checks component sizes and finds systems that write
  the same data in the same phase without an order. Use for ECS, DOTS, "thousands of
  entities", data-oriented design, cache misses. Not for Bevy (use bevy-ecs) or code style in
  general (use game-code-quality).
---

# ECS architecture

Delivers a data-oriented core for the parts of the game that need it: the decision of what
goes in ECS, a component and system table in `docs/ecs.json` checked by
`scripts/ecs_layout_check.py`, the framework choice and setup, phase ordering, structural
change rules, and a benchmark that proves the gain.

## When to use

- Thousands of similar things updated every frame: units, bullets, crowds, particles with
  gameplay, simulation games.
- Unity DOTS (Entities), flecs, EnTT or a custom engine; "should we use ECS", "the update loop
  is slow with many objects", "systems fight over the same data".

**Not this skill:** Bevy (`bevy-ecs`); general code structure, file size and naming
(`game-code-quality`); data tables for design values (`data-driven-design`); determinism of the
simulation (`deterministic-simulation`).

## Inputs

1. The entity counts and per-frame work from a profile (`performance-optimization`).
2. `game.yaml`: engine and language; the team's familiarity with the framework.
3. Existing code: which systems are hot (movement, AI, combat, projectiles).
4. `.forjia/decisions.json`. Choose storage, phases and libraries yourself and say what you
   chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let a reviewer agent check the benchmark
of step 9.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much of the game goes into ECS? | Only the hot parts with many entities, the rest stays as normal objects (least risk) / The whole simulation in ECS, engine objects for presentation / Stay with objects and arrays of structs, no framework | *Always*, at step 1 |

## Workflow

1. **Decide the boundary**: ECS where there are many entities with the same data and update;
   objects for unique things (UI, the player's camera, menus, level scripting).
2. **Pick the framework** (`references/ecs-frameworks.md`): Unity Entities in Unity; flecs or
   EnTT in C and C++ engines and custom engines; in Godot, servers (`PhysicsServer3D`,
   `RenderingServer`) driven from packed arrays or a GDExtension with flecs or EnTT.
3. **Write `docs/ecs.json`** from `assets/ecs.json`: components with fields and types, systems
   with phase, reads, writes and explicit `after` orderings.
4. **Check**: `python scripts/ecs_layout_check.py docs/ecs.json`. Fix write conflicts in the
   same phase and split components over 64 bytes into hot and cold parts.
5. **Components**: plain data, no methods with side effects; tags as empty components; split
   by access (position and velocity together, display name elsewhere).
6. **Systems**: one job each, reading and writing few components; fixed phase order (input →
   simulation → physics sync → presentation); no hidden calls to other systems.
7. **Structural changes** (spawn, destroy, add or remove components) go through command buffers
   applied at phase boundaries; never while iterating.
8. **Parallelism**: systems without conflicting writes run in parallel; within a system, split
   by chunks; collect results per thread and merge in order.
9. **Benchmark**: the same scene before and after with the entity count of the worst case;
   record update time per system.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Storage | Archetypes for iteration-heavy games; sparse sets when components change often | Common practice (Unity Entities and flecs use archetypes, EnTT sparse sets) |
| Component size | 64 bytes or less on hot paths (one cache line) | Common practice; x86 and most ARM cache lines are 64 bytes |
| Phases | Input, simulation, physics, late simulation, presentation | Common practice |
| Structural changes | Command buffer at phase end | Unity Entities `EntityCommandBuffer`; flecs deferred mode |
| When not to use ECS | Under a few hundred similar entities, or UI and scripting | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | No ECS; arrays of structs for bullets if needed. |
| indie | ECS for one hot area (projectiles, crowds), checked table, benchmark. |
| aa | Simulation in ECS with phases, jobs, command buffers, debug inspector. |
| aaa | Data-oriented engine core, streaming of entity data, tooling for designers on top of components. |

## Review gate

- **Table** (always): `python scripts/ecs_layout_check.py docs/ecs.json --json` exits 0.
- **Benchmark** (always): before and after timings at the worst-case count in
  `docs/performance.md`; ECS kept only if faster or required for scale.
- **Order** (indie and up): a test runs two frames with systems in parallel and single-threaded
  and compares the state; identical.

## Gotchas

- ECS slower than before → tiny entity counts, or components fetched one by one by entity id →
  iterate queries in bulk; keep objects for small counts.
- Random results between runs → two systems write the same component in one phase in an
  unspecified order → explicit order or merge them.
- Crash or skipped entities while spawning → structural change during iteration → command
  buffer.
- Cache misses remain → fat components mixing hot and cold fields → split them.
- Everything depends on everything → systems call each other → communicate through components
  and events only.
- Unity hybrid confusion → GameObjects and entities both own the same transform → one owner;
  baking converts authoring GameObjects to entities.

## Explain to the user

"The parts of the game with thousands of things moving now store their data in tight lists
that the processor reads in one sweep, and the rules that update them run in a fixed order,
some in parallel. A script checked that no two rules change the same data at the same time,
and a benchmark showed the speed-up."

## Resources

- `assets/ecs.json`: example component and system table.
- `scripts/ecs_layout_check.py`: component sizes, write conflicts in a phase, ordering cycles,
  unused writes; run after changing components or systems.
- `references/ecs-frameworks.md`: read when setting up Unity Entities, flecs, EnTT or Godot
  servers, or choosing storage.

## Related skills

- `bevy-ecs`: ECS in Bevy.
- `crowd-simulation`, `strategy-rts`: heavy users of ECS.
- `deterministic-simulation`: ordered systems for lockstep.
- `data-driven-design`: where component values come from.
- `game-code-quality`, `performance-optimization`: code health and profiling.
- `decision-cards`: how every question here is asked.

## Sources

- Unity Entities manual (archetypes, chunks, systems, `EntityCommandBuffer`, baking):
  https://docs.unity3d.com/Packages/com.unity.entities@latest
- Unity, "ECS Development Status – December 2025" (Entities becoming core packages in Unity
  6.4): https://discussions.unity.com/t/ecs-development-status-december-2025/1699284
- Sander Mertens, flecs documentation and "Building an ECS" series: https://www.flecs.dev/
- Michele Caini, EnTT wiki (sparse sets): https://github.com/skypjack/entt
- Richard Fabian, *Data-Oriented Design*, 2018: https://www.dataorienteddesign.com/dodbook/
- Last verified: 2026-12-19. `ecs_layout_check.py` is tested on fixtures.
