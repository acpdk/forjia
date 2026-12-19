---
name: inverse-kinematics
description: >
  Adds inverse kinematics on top of animation: two-bone IK for legs and arms, foot placement
  on slopes and steps with pelvis offset, hand IK on weapons and ledges, look-at and aim
  chains, FABRIK and CCD for tails and tentacles, with joint limits and blend weights, in Godot
  4.6+ IK modifiers, Unity Animation Rigging, Unreal Control Rig and IK Rig, and three.js. A
  script checks leg reach and knee bend for the world's steps and slopes. Use for "feet float
  on stairs", "hands don't touch the gun", "the head should look at", IK. Not for ragdolls (use
  ragdoll-physics) or keyframed animation (use animation).
---

# Inverse kinematics

Delivers IK that fixes contact and aim without breaking the animation: a rig setup per
character, leg numbers in `docs/ik/<character>.json` checked by `scripts/ik_check.py` against
the level's largest step and steepest slope, the IK chains with blend weights, and a capture of
the character on stairs and a slope.

## When to use

- Feet float or sink on slopes and stairs; hands miss the weapon grip or the ledge; heads
  should look at points of interest; creatures with tails, necks or tentacles should follow
  targets.
- Climbing, pushing, holding two-handed objects, mounting vehicles.

**Not this skill:** physics-driven bodies and hit reactions (`ragdoll-physics`); springs,
procedural walks and secondary motion (`procedural-animation`); choosing animations from a
database (`motion-matching`); keyframe principles and frame data (`animation`); rigging in
Blender (`blender-rigging-anim`).

## Inputs

1. The character's skeleton: bone names, lengths of thigh and shin (or upper arm and forearm),
   hip height when standing.
2. `docs/level-metrics.md` or `level-design` notes: largest step height and steepest walkable
   slope.
3. `game.yaml`: engine. `.forjia/decisions.json`. Choose solvers and chain setups yourself and
   say what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and have a reviewer agent judge the stairs
and slope captures of step 8.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which characters get foot and hand IK? | The player and close-up characters only (cheap, where it shows) / Every humanoid on screen / Only in cutscenes | At step 1, when more than a few characters share the screen |

## Workflow

1. **Write `docs/ik/<character>.json`** from `assets/ik.json`: thigh and shin lengths, hip
   height, knee flexion limit, pelvis drop limit, ankle limit, largest step, steepest slope.
2. **Check reach**: `python scripts/ik_check.py docs/ik/<character>.json`. If a step is out of
   reach, raise the pelvis drop limit, lower the level's step height, or use step-up animations.
3. **Pick solvers**: two-bone (analytic) for legs and arms; look-at or aim chains with weights
   spread down the spine; FABRIK or CCD for tails and tentacles (iterative, needs limits).
4. **Foot placement**: per foot, ray or shape cast down from above the animated foot; target =
   hit point plus the ankle height; rotate the foot to the surface normal within the ankle
   limit; lower the pelvis by the lowest foot's offset; blend IK weight to 0 when the foot is
   in the air (driven by an animation curve).
5. **Hand IK**: grip targets as sockets on the held object; off-hand on rifles, ledge points
   from a cast; weights from animation curves so reloads can release the hand.
6. **Look-at**: clamp yaw and pitch (head about 70 and 40 degrees), spread over neck and
   spine, ease in and out over 0.2 to 0.3 s.
7. **Order**: base animation → pelvis offset → leg IK → spine and look-at → arm and hand IK →
   finger poses. Run IK after root motion and before physics.
8. **Capture** the character walking up and down the steepest stairs and slope in the game,
   front and side views; check feet touch and knees never pop.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Knee flexion limit | About 140 degrees (interior angle 40 degrees) | Human range of motion, common practice |
| Pelvis drop limit | 25 to 35 % of leg length | Common practice |
| Ankle limit for foot alignment | 20 to 30 degrees | Common practice |
| IK blend time | 0.1 to 0.2 s in and out | Common practice |
| Look-at clamp | Head yaw 70, pitch 40 degrees | Common practice |
| Iterative solver | 10 to 20 iterations, tolerance 1 mm | Common practice (FABRIK paper converges in few iterations) |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Look-at on the head; no foot IK. |
| indie | Foot placement and pelvis offset on the player, hand IK on held items, checked reach. |
| aa | Foot IK on visible humanoids with LOD (off beyond 20 m), full-body adjustments for slopes, ledge and climbing IK. |
| aaa | Full-body IK solver, procedural stance on any terrain, interaction IK for every prop, retargeting across body types. |

## Review gate

- **Reach** (always): `python scripts/ik_check.py docs/ik/<character>.json --json` exits 0.
- **Captures** (indie and up): stairs and slope captures from step 8 show both feet in contact
  on every stair; judged by a reviewer agent or the person.
- **Pops** (indie and up): a recorded walk up and down stairs shows no knee snap (no frame
  where the knee angle jumps by more than 20 degrees; log it from the solver).

## Gotchas

- Knee pops straight → target beyond the leg's reach → pelvis drop, and clamp the target to
  99 % of leg length.
- Knees bend backwards or sideways → no pole target or wrong pole side → pole in front of the
  knee, follow the foot's forward.
- Feet slide while IK is on → IK weight stays at 1 during the swing → weight curve from the
  animation's contact frames.
- Character hovers above stairs → capsule rests on the step edge → pelvis offset from the
  lowest foot each frame.
- Jitter on uneven ground → raw ray hits each frame → smooth targets and pelvis offset over
  about 0.1 s.
- Godot IK not applied → the modifier is not a child of the `Skeleton3D` or is inactive →
  check the modifier's parent and `active`.

## Explain to the user

"The character's feet now land on stairs and slopes instead of floating, and the hands hold
things where they should. The game adjusts the legs and arms every frame on top of the normal
animation; a script checked that the legs can reach your biggest steps."

## Resources

- `assets/ik.json`: example leg file to copy to `docs/ik/<character>.json`.
- `scripts/ik_check.py`: two-bone reach, knee angles, pelvis drop and ankle checks; run when a
  character or the level's step and slope limits change.
- `references/ik-engines.md`: read when setting up IK nodes in Godot, Unity, Unreal or
  three.js, or writing a two-bone solver.

## Related skills

- `animation`, `godot-animation`, `unity-animation`: base animation the IK adjusts.
- `procedural-animation`: springs and procedural walks that feed IK targets.
- `motion-matching`: picks animations; IK fixes contact after.
- `ragdoll-physics`: physics-driven poses.
- `level-design`: step heights and slopes the IK must handle.
- `decision-cards`: how every question here is asked.

## Sources

- Godot, "Inverse kinematics returns to Godot 4.6" (IKModifier3D, TwoBoneIK3D, FABRIK3D,
  CCDIK3D, JacobianIK3D, SplineIK3D): https://godotengine.org/article/inverse-kinematics-returns-to-godot-4-6/
- Unity Animation Rigging package manual (Two Bone IK, Multi-Aim, Rig Builder).
- Unreal Engine documentation, "Control Rig", "IK Rig" and the Two Bone IK and Leg IK
  Animation Blueprint nodes.
- Andreas Aristidou and Joan Lasenby, "FABRIK: A fast, iterative solver for the Inverse
  Kinematics problem", Graphical Models 73(5), 2011.
- Last verified: 2026-12-19 against Godot 4.6 release notes. `ik_check.py` is tested on
  fixtures.
