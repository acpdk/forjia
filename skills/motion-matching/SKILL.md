---
name: motion-matching
description: >
  Builds motion-matching locomotion: a capture or animation set planned as dance cards, a pose
  database with feature vectors (foot and hip positions and velocities, future trajectory),
  weighted nearest-neighbour search on a fixed interval, inertial blending, trajectory
  prediction from input, and tags for states, in Unreal's Pose Search plugin or a hand-built
  matcher in Unity, Godot and other engines. A script checks clip coverage, database size,
  memory and search cost. Use for motion matching, "locomotion looks robotic", "foot sliding in
  turns", next-gen movement. Not for state-machine animation (use the engine animation skill)
  or IK fixes (use inverse-kinematics).
---

# Motion matching

Delivers responsive, natural locomotion chosen from data instead of a hand-wired state
machine: a database description in `docs/motion-matching.json` checked by
`scripts/mm_database_check.py`, the animation list that covers every movement, the feature
schema and weights, the runtime search and blending, and a debug capture of the search
choosing clips.

## When to use

- Third-person characters with many movement animations where state machines become a web of
  transitions; mocap available or planned.
- "Locomotion looks robotic", "starts and stops pop", "feet slide in turns", "use motion
  matching like modern games".

**Not this skill:** simple characters with a few states (the engine animation skill:
`godot-animation`, `unity-animation`, Unreal Animation Blueprints); foot contact and aim fixes
after the pose is chosen (`inverse-kinematics`); keyframe principles (`animation`);
retargeting and rigging (`blender-rigging-anim`).

## Inputs

1. `game.yaml`: engine and scope; `docs/platform.json`: weakest device.
2. The movement design: speeds (walk, jog, sprint), strafing, turn rates, stops (from the
   controller code or `mechanics-design`).
3. Available animation: mocap libraries, own captures, or keyframed clips; frame rates.
4. `.forjia/decisions.json`. Choose features, weights and search settings yourself and say
   what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and have a bot drive the test path of
step 9 while a reviewer agent judges the capture.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Where does the movement data come from? | A licensed or free mocap locomotion set (fast, realistic) / Record our own mocap (unique, costs time) / Keep a state machine with blend spaces (small cast, stylised) | *Always*, at step 1 |

## Workflow

1. **Plan coverage** as dance cards: long takes that walk, jog and sprint in straight lines,
   circles, figure eights, starts and stops in eight directions, 90 and 180 degree turns,
   strafes and plants. List clips and tags in `docs/motion-matching.json` from
   `assets/motion-matching.json`.
2. **Check**: `python scripts/mm_database_check.py docs/motion-matching.json`. Fill missing
   tags and fix root motion before importing.
3. **Prepare clips**: root motion extracted to the ground plane, consistent facing, mirrored
   copies to double coverage, trimmed bad frames marked as excluded.
4. **Features per pose**: positions and velocities of both feet and the hips (character
   space), future trajectory points at about 0.33, 0.67 and 1.0 s (position and facing on the
   ground plane); normalise each feature group by its standard deviation, then apply weights.
5. **Trajectory prediction**: from stick input, a spring on velocity and facing toward the
   desired values gives the future points; the past trajectory comes from recorded history.
6. **Search** every 0.1 to 0.2 s or when input changes sharply: nearest pose by weighted
   squared distance; skip candidates near the current playing frame; brute force while it fits
   the budget, then a KD-tree or PCA-reduced tree.
7. **Blend** with inertialization (offsets that decay over 0.1 to 0.2 s), not crossfades.
8. **Fix contact** with foot IK and lock feet during plants (`inverse-kinematics`).
9. **Debug capture**: draw the predicted and matched trajectories and the chosen clip name on
   screen; run a test path (figure eight, sudden stop, 180 turn, strafe circle).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Features | Feet and hip positions and velocities, 3 future trajectory points (position, facing) | Clavet, GDC 2016; Holden et al., "Learned Motion Matching", 2020 |
| Trajectory horizon | About 1 s, points at a third, two thirds and the full second | Clavet, GDC 2016; common practice |
| Search interval | Every 0.1 to 0.2 s, plus on large input changes | Common practice |
| Database sample rate | 30 Hz | Common practice |
| Blending | Inertialization over 0.1 to 0.2 s | Bollo, "Inertialization", GDC 2018 |
| Search budget | Under 0.5 ms per character per search on the weakest device | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Not recommended; use a blend space. |
| indie | Player only, one mocap set, checked database, brute force search, inertial blending. |
| aa | Mirrored data, tagged states (crouch, combat), KD-tree search, foot locking, NPCs with LOD (lower search rate far away). |
| aaa | Several databases per state chosen by context, learned motion matching for memory, traversal and interaction databases. |

## Review gate

- **Database** (always): `python scripts/mm_database_check.py docs/motion-matching.json --json`
  exits 0.
- **Test path** (always): a capture of step 9 with the debug drawing shows the matched
  trajectory following the predicted one through every manoeuvre; judged by a reviewer agent
  or the person.
- **Cost** (indie and up): a profiler capture of 10 characters searching on the weakest device
  stays within the search budget per character.

## Gotchas

- Character ignores input for a moment → search interval too long or the current frame
  always wins → search on input changes, penalise the current clip less.
- Jitter between two clips → near-equal candidates swap each search → skip candidates within a
  few frames of the current one, add a small continuity bonus.
- Feet slide → features miss foot velocity, or no foot locking → add foot velocities, lock
  feet on contact.
- Turns overshoot → trajectory weight too low or the prediction is too slow → raise trajectory
  weight, faster prediction spring.
- Missing behaviours (no stop on the left foot) → coverage gaps → mirror clips, add dance card
  takes.
- Unreal clips not found → clips without root motion are excluded from locomotion databases →
  enable Root Motion on the clips.

## Explain to the user

"Instead of wiring every animation transition by hand, the character now picks, a few times
per second, the frame from its movement library that best matches where you're steering it.
Starts, stops and turns look natural because they come from real motion. A script checked
that the library covers every move and that the search is fast enough."

## Resources

- `assets/motion-matching.json`: example database description with clips and tags.
- `scripts/mm_database_check.py`: coverage, root motion, pose count, memory and brute-force
  search cost; run after adding clips or features.
- `references/mm-recipes.md`: read when building the matcher outside Unreal, writing
  inertialization, or setting up Unreal's Pose Search assets.

## Related skills

- `inverse-kinematics`: foot locking and contact after the pose.
- `animation`: animation principles for the clips.
- `procedural-animation`: trajectory springs and secondary motion.
- `unity-animation`, `godot-animation`, `engine-unreal`: engine animation systems.
- `camera-systems`: camera that follows the new movement.
- `decision-cards`: how every question here is asked.

## Sources

- Simon Clavet, "Motion Matching and The Road to Next-Gen Animation", GDC 2016.
- Daniel Holden, Oussama Kanoun, Maksym Perepichka, Tiberiu Popa, "Learned Motion Matching",
  ACM SIGGRAPH 2020.
- David Bollo, "Inertialization: High-Performance Animation Transitions in Gears of War",
  GDC 2018.
- Unreal Engine documentation, "Motion Matching in Unreal Engine" (Pose Search plugin, Pose
  Search Schema and Database, Character Trajectory component, root motion requirement,
  Brute Force and PCAKDTree search):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-matching-in-unreal-engine
- Last verified: 2026-12-19 against the Unreal Engine 5.9 documentation.
  `mm_database_check.py` is tested on fixtures.
