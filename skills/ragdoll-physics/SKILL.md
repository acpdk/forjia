---
name: ragdoll-physics
description: >
  Builds ragdolls and physics-driven characters: body shapes per bone, mass split by human
  segment data, joint limits per joint type, solver settings, blending from animation into
  ragdoll on death or hits, partial ragdolls, powered (active) ragdolls that follow animation
  with motors, and getting back up, in Godot, Unity, Unreal Physics Assets and three.js. A
  script checks masses, mass ratios and joint limits. Use for death falls, "ragdoll explodes
  or stretches", "bodies spin", hit reactions, active ragdolls or get-up. Not for IK on
  animation (use inverse-kinematics) or vehicle and prop physics (use physics-tuning).
---

# Ragdoll physics

Delivers a ragdoll that falls believably and stays stable: a body and joint table in
`docs/ragdoll/<character>.json` checked by `scripts/ragdoll_check.py`, the engine setup, the
transition from animation to physics and back, and a capture of drops from stairs and ledges.

## When to use

- Characters die, get knocked down, are thrown by explosions, or react physically to hits.
- "The ragdoll explodes", "limbs stretch", "bodies spin forever", "dead enemies jitter",
  "make them get back up", "physics-based character like a wobbly game".

**Not this skill:** IK on top of animation (`inverse-kinematics`); springs and procedural
secondary motion (`procedural-animation`); props, vehicles and solver settings in general
(`physics-tuning`, `vehicle-physics`).

## Inputs

1. The skeleton and its bone names; character height and mass.
2. `game.yaml`: engine and physics tick. `docs/performance.md`: physics budget.
3. `.forjia/decisions.json`. Choose shapes, masses, limits and solver settings yourself and
   say what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and have a reviewer agent judge the drop
captures of step 8.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How physical should characters be? | Ragdoll on death and big knockdowns only (stable, cheap) / Hit reactions blend partial ragdoll into animation / Fully powered ragdoll that tries to stand (wobbly, comic, costly) | *Always*, at step 1 |

## Workflow

1. **Write `docs/ragdoll/<character>.json`** from `assets/ragdoll.json`: one body per major
   bone (pelvis, spine or chest, head, upper arms, forearms, thighs, shins; hands and feet
   optional), its segment and mass, and each joint with its type and limits.
2. **Check**: `python scripts/ragdoll_check.py docs/ragdoll/<character>.json`. Fix mass ratios
   and missing or out-of-range limits first.
3. **Shapes**: capsules for limbs and spine, a sphere or capsule for the head, a box or capsule
   for the pelvis; slightly smaller than the mesh so neighbours do not overlap; disable
   collision between joined bodies.
4. **Joints**: hinge for knees and elbows (one axis, 0 to their flexion limit), cone-twist for
   hips, shoulders, spine and neck, with swing and twist limits from the table.
5. **Solver**: raise position iterations for the ragdoll bodies (8 to 16), continuous collision
   on the pelvis and head, sleep thresholds so corpses settle.
6. **Transition**: copy each bone's current pose and velocity into the bodies on the frame of
   death; add the hit impulse at the hit point; blend the skeleton to the bodies over 0.1 s.
7. **Partial and powered** (when chosen): motors or drives pull each joint toward the animated
   pose; lower the strength on hit and restore over 0.5 to 1 s; for get-up, wait until the
   pelvis is still, pick face-up or face-down get-up animation from the pelvis orientation,
   and blend from the ragdoll pose.
8. **Capture** drops off a ledge, down stairs and an explosion; check for stretching, spinning
   and jitter; time how long until bodies sleep.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Mass split | Head and neck 8.1 %, trunk 49.7 %, upper arm 2.8 %, forearm 1.6 %, hand 0.6 %, thigh 10 %, shank 4.65 %, foot 1.45 % of body mass | Winter, *Biomechanics and Motor Control of Human Movement* (Dempster's data) |
| Mass ratio between joined bodies | 10:1 or less | Common practice for iterative solvers |
| Knee and elbow | Hinge 0 to 140 and 0 to 150 degrees | Human range of motion, common practice |
| Hip and shoulder | Swing up to 90 degrees, twist up to 45 | Common practice for stability |
| Neck | Swing up to 45 degrees, twist up to 60 | Common practice |
| Solver iterations | 8 to 16 position iterations for ragdoll bodies | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine ragdoll generator on death, corpses removed after 10 s. |
| indie | Checked table, tuned limits, pose and velocity hand-off, sleep, drop captures. |
| aa | Partial ragdoll hit reactions, get-up, ragdoll LOD (corpses freeze into a pose after settling). |
| aaa | Powered ragdolls with balance, physical animation on every character, network-synced corpse poses where they matter. |

## Review gate

- **Table** (always): `python scripts/ragdoll_check.py docs/ragdoll/<character>.json --json`
  exits 0.
- **Drops** (always): captures from step 8 show no stretched limbs and no spinning; judged by a
  reviewer agent or the person.
- **Settle** (indie and up): a log shows every ragdoll asleep within 5 s of landing.

## Gotchas

- Ragdoll explodes on spawn → overlapping shapes on joined bodies collide → disable collision
  between joined bodies, shrink shapes.
- Limbs stretch → mass ratio too large or too few iterations → keep 10:1 or less, more
  iterations.
- Body spins forever → angular damping 0 and no sleep → small angular damping, sleep
  thresholds.
- Ragdoll starts frozen in a T-pose → bodies not set from the current animated pose → copy
  pose and velocity on the switch frame.
- Corpse jitters on stairs → bodies never sleep on uneven contact → raise sleep thresholds;
  freeze after a few seconds.
- Character flies off at death → the death impulse is in the wrong units or applied to every
  body → apply one impulse at the hit body, sized to mass.

## Explain to the user

"Characters now go limp and fall with real weight when they die, then settle instead of
twitching. Their weight is split like a real body and each joint bends only as far as a real one
does; a script checks those numbers and I recorded falls down stairs and off ledges."

## Resources

- `assets/ragdoll.json`: example humanoid ragdoll table.
- `scripts/ragdoll_check.py`: masses, ratios, joint limits and a connected tree; run after
  changing the ragdoll.
- `references/ragdoll-engines.md`: read when building the ragdoll in Godot, Unity, Unreal or
  three.js, or setting up powered ragdolls.

## Related skills

- `inverse-kinematics`: IK on animated characters.
- `procedural-animation`: springs and procedural motion.
- `physics-tuning`: solver and timestep.
- `combat-design`, `game-feel`: hit reactions and their timing.
- `decision-cards`: how every question here is asked.

## Sources

- David A. Winter, *Biomechanics and Motor Control of Human Movement*, 4th ed., Wiley, 2009,
  Table 4.1 (segment masses from Dempster).
- Unreal Engine documentation, "Physics Asset Editor" and "Physical Animation Component".
- Unity manual, "Ragdoll Wizard" and "Character Joint"; Godot documentation, "Ragdoll system"
  (`PhysicalBoneSimulator3D` and `PhysicalBone3D`).
- Joint ranges, ratios and iteration counts are common practice.
- Last verified: 2026-12-19. `ragdoll_check.py` is tested on fixtures.
