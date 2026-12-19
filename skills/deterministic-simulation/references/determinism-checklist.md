# Determinism checklist

Contents: core rules, fixed point, random generators, engine guarantees, desync dumps.

## Core rules

- [ ] Constant `dt`; the core never reads frame time or wall-clock time.
- [ ] Inputs are the only external data, tagged with their tick.
- [ ] Stable iteration order (sorted ids, arrays); no hash containers iterated in the core.
- [ ] One seeded RNG per system, its state saved with the core.
- [ ] No reads from presentation (animation poses, physics engine queries, UI state) unless that
      source is also deterministic.
- [ ] Threads write to separate slots; results merged in a fixed order.
- [ ] Floats: same build, strict flags, or fixed point for cross-platform.
- [ ] No uninitialised fields; all state reset on match start.
- [ ] Checksums hash fields, not raw memory with padding.

## Fixed point

- Q16.16: 32-bit integer, 16 fractional bits; range about ±32,768, precision about 0.000015.
  Multiplication needs a 64-bit intermediate: `(a * b) >> 16`.
- Q32.32 in 64 bits for larger worlds; multiplication needs 128-bit intermediates or split
  multiplies.
- Trig and square root: lookup tables or integer algorithms written once in the codebase;
  never the platform maths library inside the core.
- Convert to float only for rendering.

## Random generators

| Generator | State | Notes |
|---|---|---|
| PCG32 | 64-bit | Small, well tested, easy to save |
| xoshiro128** | 128-bit | Fast; seed it with SplitMix64 |
| SplitMix64 | 64-bit | Good for seeding other generators |

Draw counts must not depend on presentation (for example, a particle system using the same
generator changes the core's sequence).

## Engine guarantees (check the current documentation)

| Engine | Deterministic option |
|---|---|
| Unity | Unity Physics (Entities) is deterministic for the same build on the same platform; PhysX (GameObjects) is not guaranteed |
| Unreal | Chaos is not deterministic across machines by default; keep the core in game code |
| Godot | Godot Physics and Jolt integration make no cross-machine guarantee by default; Jolt itself offers a cross-platform determinism build option |
| Bevy | Physics crates such as Avian and Rapier offer enhanced-determinism features; check the crate's flag |
| Web | JavaScript numbers are IEEE doubles; `Math.sin` and friends may differ across browsers |

## Desync dumps

On a checksum mismatch, both peers write the full core state of the last matching tick and the
first diverging tick as text (one field per line, sorted). A diff of the two dumps names the
field; per-system checksums narrow it before the dump.
