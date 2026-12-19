---
name: deterministic-simulation
description: >
  Makes a game simulation bit-exact across runs and machines: fixed timestep, ordered
  iteration, one seeded random stream per system, fixed-point or controlled floating point, no
  wall-clock or frame-rate input, per-tick state checksums and a script that finds the first
  diverging tick between two logs and scans code for common hazards. Use for lockstep RTS,
  rollback, replays from inputs, "desync", "replay drifts" or "the same seed gives different
  results". Not for the network session itself (use rollback-netcode or
  netcode-authoritative) or general physics tuning (use physics-tuning).
---

# Deterministic simulation

Delivers a simulation that produces the same state from the same inputs, tick after tick, on
every supported machine: a fixed step, a determinism checklist applied to the code, a checksum
log per tick, a replay test that compares two runs with `scripts/desync_check.py`, and a
written list of what is outside the deterministic core.

## When to use

- Lockstep multiplayer (RTS, many units), rollback netcode, input-only replays, ghosts, or
  daily seeded challenges that must match for everyone.
- "Desync", "the replay goes wrong after a minute", "same seed, different map on Mac".
- Before `rollback-netcode` or a lockstep `strategy-rts`.

**Not this skill:** the network session and its buffers (`rollback-netcode`,
`netcode-authoritative`); jitter, tunnelling and solver settings (`physics-tuning`); seeded
content generation itself (`procedural-gen`).

## Inputs

1. `docs/multiplayer.md` or the replay plan: which systems must be deterministic and on which
   platforms (same build only, or cross-platform and cross-compiler).
2. The simulation code and its update order.
3. `.forjia/decisions.json`. Decide number format, RNG and the checksum method yourself and
   say what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and run the two-machine check of step 8 as
two CI jobs on different runners instead of asking a person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Must it match across different computers and consoles? | Same build on the same platform family only (floats allowed with care) / Every platform, cross-play (fixed-point core, more work) / Replays on one machine only | At step 1 |

## Workflow

1. **Draw the boundary**: list the systems inside the deterministic core (movement, combat,
   economy, AI decisions) and outside (rendering, audio, particles, camera, UI). The outside
   reads the core and never writes to it.
2. **Fixed step**: the core advances by whole ticks with a constant `dt`; rendering
   interpolates. Inputs are tagged with the tick they apply to.
3. **Numbers**: same-platform → floats with strict compiler settings (no fast-math, same
   instruction set, no fused multiply-add differences); cross-platform → fixed point (for
   example Q16.16 or 64-bit Q32.32) and lookup or polynomial trig in the core.
4. **Order**: iterate entities in a stable order (by id, never by hash or pointer address);
   no unordered containers in the core; parallel jobs write to per-entity slots and merge in
   order.
5. **Randomness**: one seeded generator per system with its state in the saved state; never
   the engine's global random, never time-based seeds.
6. **Scan for hazards**: `python scripts/desync_check.py --scan src/` lists calls that read
   time, global random, frame delta or unordered iteration. Fix or move each outside the core.
7. **Checksum each tick**: hash the core state (positions, health, RNG state, counters) into a
   64-bit value; write `tick,checksum[,system]` per tick in test builds. Per-system checksums
   point at the culprit.
8. **Compare runs**: replay the same input log twice (and on two machines when cross-platform
   is required), then `python scripts/desync_check.py run-a.csv run-b.csv`. The first
   diverging tick and system tell where to dump full state.
9. **Keep it**: run the replay comparison in CI on every change to the core.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Tick | 30 Hz for RTS lockstep, 60 Hz for action and rollback | Common practice |
| Fixed point | Q16.16 in 32 bits for small worlds, Q32.32 in 64 bits otherwise | Common practice |
| RNG | Small, fast, fully specified generator (PCG32, xoshiro128**, SplitMix64) | Published algorithms (O'Neill; Blackman and Vigna) |
| Checksum | 64-bit FNV-1a or xxHash over the serialised core state | Common practice |
| Compiler floats | IEEE 754 strict: `-ffp-contract=off`, no `-ffast-math`; MSVC `/fp:precise` or `/fp:strict` | Compiler documentation |
| Checksum cadence | Every tick in tests, every 10 to 60 ticks in release | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Seeded RNG and fixed step for replays or a daily seed; one replay comparison. |
| indie | Boundary, hazard scan clean, per-tick checksums, replay comparison in CI. |
| aa | Per-system checksums, desync dumps from players, two-platform comparison in CI. |
| aaa | Fixed-point core or a vetted deterministic physics library, cross-compiler tests, determinism budget reviewed for every new system. |

## Review gate

- **Hazard scan** (always): `python scripts/desync_check.py --scan src/ --json` lists no hazard
  inside the core folders (hazards in presentation code are expected; name them in
  `docs/determinism.md`).
- **Replay** (always): two runs of a recorded input log of at least 5 minutes;
  `python scripts/desync_check.py a.csv b.csv --json` exits 0.
- **Cross-platform** (when chosen): the same comparison between logs from two platforms
  exits 0.

## Gotchas

- Desync only between Windows and Mac → different float results from compilers, libraries
  (`sin`, `pow`) or instruction sets → fixed point or own math functions in the core.
- Desync after an entity is destroyed → iteration over a hash set or dictionary → stable order
  by id.
- Same seed, different map after an update → another system now draws from the shared
  generator → one generator per system.
- Replays drift slowly → frame delta (`Time.deltaTime`, `delta`) leaked into the core → fixed
  `dt` only.
- Engine physics in the core → most engine solvers are not deterministic across machines
  (Unity PhysX, Godot physics); Unity Physics for Entities is deterministic on the same build;
  Jolt has a cross-platform determinism option → check the engine's guarantee before relying on
  it.
- Checksums differ but states look equal → padding bytes or uninitialised memory hashed →
  hash fields, not raw struct memory.

## Explain to the user

"Your game now plays out exactly the same every time it gets the same inputs, on every
machine we support. That is what lets replays, lockstep multiplayer and rollback work. A test
replays a recorded match twice and a script compares a fingerprint of the game state at every
step; the first mismatch points straight at the cause."

## Resources

- `scripts/desync_check.py`: compares two checksum logs and scans code for hazards; run after
  any change to the core.
- `assets/checksums-a.csv`, `assets/checksums-b.csv`: the log format; the second diverges at
  tick 4 in the `ai` system.
- `references/determinism-checklist.md`: read when writing fixed-point maths, choosing an RNG
  or checking an engine's physics guarantee.

## Related skills

- `rollback-netcode`, `netcode-authoritative`: the network layers on top.
- `strategy-rts`: lockstep for many units.
- `procedural-gen`: seeded generation that must match for everyone.
- `physics-tuning`, `vehicle-physics`: physics that may live inside the core.
- `ecs-architecture`: ordered systems and flat state.
- `decision-cards`: how every question here is asked.

## Sources

- Glenn Fiedler, "Floating Point Determinism" and "Deterministic Lockstep":
  https://gafferongames.com/
- Paul Bettner and Mark Terrano, "1500 Archers on a 28.8: Network Programming in Age of
  Empires and Beyond", GDC 2001.
- Unity Physics package manual (deterministic on the same build):
  https://docs.unity3d.com/Packages/com.unity.physics@latest
- Jolt Physics, "Deterministic Simulation" section of the documentation:
  https://jrouwe.github.io/JoltPhysics/
- Melissa O'Neill, PCG random number generators: https://www.pcg-random.org/
- Last verified: 2026-12-19. `desync_check.py` is tested on fixtures.
