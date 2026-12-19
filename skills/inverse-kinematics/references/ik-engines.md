# IK in each engine

Contents: two-bone solver, Godot, Unity, Unreal, three.js, foot placement loop.

## Two-bone solver (analytic)

```text
a = |upper|, b = |lower|, d = clamp(|target - root|, |a - b| + eps, 0.99 (a + b))
inner_knee = acos((a^2 + b^2 - d^2) / (2 a b))
root_angle = acos((a^2 + d^2 - b^2) / (2 a d))
plane = plane through root, target and pole
rotate upper toward target by root_angle inside the plane (bend toward the pole)
set knee so the lower bone reaches the target; then align the foot to the surface normal
```

## Godot (4.6 and later)

- IK nodes are `SkeletonModifier3D` children of the `Skeleton3D`: `TwoBoneIK3D` for limbs;
  `FABRIK3D`, `CCDIK3D` and `JacobianIK3D` (iterative, under `IterateIK3D`), and `SplineIK3D`
  for tails and spines; `LookAtModifier3D` for heads and eyes.
- Supporting modifiers: `BoneConstraint3D` family, `BoneTwistDisperser3D`,
  `LimitAngularVelocityModifier3D` to smooth large jumps from deterministic solvers.
- Targets are `Node3D`s; move them from `_physics_process` after the foot ray casts. Influence
  blends the modifier with the animation.
- Before 4.6, `SkeletonIK3D` existed but was deprecated; do not use it in new projects.

## Unity

- Animation Rigging package: a `Rig Builder` on the Animator object, a `Rig` child with
  constraints: `Two Bone IK Constraint` (root, mid, tip, target, hint), `Multi-Aim Constraint`
  for head and spine, `Chain IK Constraint` (FABRIK) for tails. Weights blend per constraint.
- Humanoid avatars also offer built-in IK in `OnAnimatorIK` (`SetIKPosition`,
  `SetIKPositionWeight`, `SetLookAtPosition`) with IK Pass enabled on the layer.

## Unreal

- Animation Blueprint nodes: Two Bone IK, Leg IK, Look At, FABRIK, CCDIK; Control Rig for
  full-body and procedural setups (Full Body IK solver); IK Rig with IK Retargeter for sharing
  animations between skeletons.
- Foot placement: Control Rig with traces from the feet, or the engine's sample projects'
  foot placement setups.

## three.js

- `CCDIKSolver` add-on (`three/addons/animation/CCDIKSolver.js`) works on a `SkinnedMesh` with
  IK definitions (target bone, effector, links with limits). For legs, a hand-written two-bone
  solver on the bones is simpler and stable.

## Foot placement loop (per frame, after animation)

1. For each foot: cast from the animated foot position plus 0.5 m up, down 1 m.
2. Foot target = hit + up x ankle height; foot rotation = from up to hit normal, clamped.
3. Offset = target height - animated foot height; pelvis offset = min(offsets), smoothed.
4. Lower the pelvis, solve each leg, blend by the foot contact curve.
