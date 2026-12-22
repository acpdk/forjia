---
name: game-math
description: >
  Gives gameplay code the maths a model gets wrong: directions, dot and cross products, angles and
  rotations without gimbal or wrap-around bugs, smoothing that is the same at every frame rate,
  curves followed at constant speed, projectile arcs and leading a moving target. A script solves
  each shot and flies it to prove it hits. Use for "the turret misses", "throw it so it lands
  there", "it spins the wrong way", "enemies aim behind me", turrets, grenades, homing shots,
  look-at, field of view or paths. Not for collisions and timestep (use physics-tuning), springs
  (use procedural-animation) or vehicle forces (use vehicle-physics).
---

# Game math

Delivers gameplay code whose directions, rotations, shots and paths are right by construction:
the engine's own function where one exists, a tested formula where none does, and for every shot
at a target a row in `docs/aim.json` that `scripts/aim_solver.py` solves and flies.

## When to use

- Anything shot, thrown, launched or dropped at a target, still or moving.
- Something turns to face a point, tracks it at a limited speed, or checks if it is in view.
- A value or position is smoothed towards another every frame.
- Something follows a path or a curve.
- "It misses", "it flips", "it takes the long way round", "it is faster at 144 fps".

**Not this skill:** jitter, tunnelling and the fixed step (`physics-tuning`); jump arcs
(`platformer`); springs that overshoot (`procedural-animation`); camera rigs (`camera-systems`);
recoil, spread and damage (`fps-shooter`); routes around obstacles (`pathfinding`).

## Inputs

1. `game.yaml`: the engine and the dimensions, which set the axes and the up direction.
2. `docs/mechanics.json`: every action that aims, throws, turns or follows.
3. The project's physics tick rate and gravity.
4. `.forjia/decisions.json`. The formulas and functions are technical: choose them yourself.

## Decision points

Ask as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask nothing: take the recommended
option, record it with `"auto": true`, and let the bot runs of step 6 show whether it is fair.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How well should enemies aim? | They lead you but with a small error, so moving helps / They aim where you are, so moving always saves you / They almost never miss | At step 3, when enemies shoot and the mechanics do not say |

## Workflow

1. **List the maths the game needs** from the mechanics: aims, turns, smoothed values, paths.
2. **Use the engine's function first.** The table in `references/vectors-and-rotations.md` names
   it per engine, with the axis that points forward. Write your own only when the row is empty.
3. **Solve every shot.** Copy `assets/aim.json` to `docs/aim.json`, give one row per weapon or
   throw at its worst case (farthest, fastest target), and run
   `python scripts/aim_solver.py docs/aim.json`. When a row is out of reach, raise the speed to
   the figure it prints or shorten the range. In code, use `assets/aim.gd` in Godot or port it
   (`references/projectiles-and-aiming.md`).
4. **Smooth and turn by time, never by frame**: `1 - exp(-k dt)` to approach, a speed times `dt`
   to turn (`references/curves-and-smoothing.md`).
5. **Follow curves by distance**, not by the curve's own parameter.
6. **Test it**: a unit test for each function with the cases in Review gate, then a bot run where
   each weapon fires at a target that stands, crosses and runs away.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Store a facing | Quaternion or basis in 3D, one angle in 2D; angles only for input limits such as pitch | common practice |
| Smoothing rate `k` in `1 - exp(-k dt)` | 5 to 50 per second; the value moves closer by a factor of e every `1/k` s | lisyarus, "Exponential smoothing" |
| Arc | Low for direct shots; high for mortars and shots over cover | common practice |
| Enemy aim error | An offset added to the aim point, 1 to 3 target widths, smaller at close range | common practice |
| Field of view test | `dot(forward, to_target) > cos(half angle)`, both unit length | definition of the dot product |
| Compare floats | A tolerance (`is_equal_approx`, `Mathf.Approximately`), never `==` | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine functions, exponential smoothing, straight shots with lead. |
| indie | `docs/aim.json` for every weapon, unit tests for each function. |
| aa | Aim error by difficulty, curves followed by distance, homing with a turn limit. |
| aaa | Same maths, with shots checked at the server's tick rate (`netcode-authoritative`). |

## Review gate

- **Shots** (when anything is aimed): `python scripts/aim_solver.py docs/aim.json --json` exits
  0. Pass: every shot passes inside its hit radius at the game's tick rate.
- **In the engine** (when anything is aimed): a bot log where each weapon hits a target that
  moves at constant speed, with the aim error set to 0.
- **Turning** (when anything turns): a unit test turns from 350 to 10 degrees and passes only when
  it moves 20 degrees, not 340.
- **Frame rate** (when anything is smoothed): the same value after 1 s at 30 and 144 steps per
  second, within 1 %.
- **Edges** (always): a unit test with a zero-length direction returns a finite result.

## Gotchas

- Shots pass behind a moving target → aimed at where it is → aim at `target + velocity * time`,
  with the time solved together with the shot.
- An arc lands slightly short → the engine adds gravity before it moves the body, so it falls
  `g t (t + dt) / 2`, not `g t^2 / 2` → pass the physics step to the solver.
- An arc lands far short → the body has drag; Godot applies `physics/3d/default_linear_damp`
  (0.1) to every rigid body → set the shot's damping to 0.
- The model faces backwards or sideways → another forward axis (Godot and three.js cameras -Z,
  Unity and three.js objects +Z, Unreal +X) → use the table, never a 180-degree patch.
- It spins the long way round → angles subtracted without wrapping → `angle_difference`,
  `Mathf.DeltaAngle`, or quaternions.
- The view flips when looking straight up → up is parallel to forward → limit pitch to 89
  degrees or pick another up.
- NaN spreads through the scene → a zero vector was normalised, or `acos` got 1.0000001 → check
  the length first and clamp to -1..1.
- Smoothing is faster at a high frame rate → `lerp(a, b, 0.1)` every frame → `1 - exp(-k dt)`.
- It speeds up and slows down along a path → equal steps of the curve parameter → sample by
  length (`sample_baked`, `getPointAt`).
- Diagonal movement is 41 % faster → two inputs of length 1 added → limit the length to 1.

## Explain to the user

"I worked out the aiming with real maths instead of trial and error: enemies shoot where you are
going to be, thrown things land where they should, and it behaves the same on a slow computer and
a fast one. A script fired every weapon at a moving target to prove it hits."

## Resources

- `scripts/aim_solver.py`: solves each shot and flies it; run it at step 3 and after changing a
  weapon's speed, gravity or the tick rate.
- `assets/aim.json`: example with a straight shot, a mortar and a throw.
- `assets/aim.gd`: the same solver for Godot, ready to call.
- `references/vectors-and-rotations.md`: read at step 2, or when something faces or turns wrong.
- `references/projectiles-and-aiming.md`: read when anything is shot, thrown or homes in.
- `references/curves-and-smoothing.md`: read when a value is smoothed or a path is followed.

## Related skills

- `physics-tuning`: the fixed step, and fast shots that pass through walls.
- `fps-shooter`: hitscan or projectile, spread and recoil.
- `game-ai`, `combat-design`: when an enemy shoots, and how fair it is.
- `procedural-animation`: springs, when the motion should overshoot.
- `vehicle-physics`: forces on wheels.
- `decision-cards`: how the question here is asked.

## Sources

- lisyarus, "Exponential smoothing" (the formula and useful rates):
  https://lisyarus.github.io/blog/posts/exponential-smoothing.html
- The shot equation is Newton's motion under constant acceleration; the step term comes from
  summing semi-implicit Euler steps, and the script checks it by flying each shot.
- Last verified: 2026-12-22. `aim.gd`, the angle functions, `looking_at` and `sample_baked` were
  run on Godot 4.7.2 headless; `damp`, `lookAt` and `getPointAt` on three.js r188. The Unity and
  Unreal names come from their API and were not run.
