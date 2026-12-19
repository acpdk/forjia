# Ragdolls in each engine

Contents: Godot, Unity, Unreal, three.js, powered ragdolls, get-up.

## Godot

- Select the `Skeleton3D` and use Create Physical Skeleton: it adds a
  `PhysicalBoneSimulator3D` with a `PhysicalBone3D` per bone (Godot 4.3 and later).
- Delete bones you do not need (fingers, twist bones), set each `PhysicalBone3D`'s shape,
  mass and joint type (`JOINT_TYPE_CONE` or `JOINT_TYPE_HINGE`) with limits.
- Start with `physical_bones_start_simulation()` on the simulator; `influence` blends
  animation and physics; pass bone names to simulate only some bones (partial ragdoll).
- Jolt is the default 3D physics engine for new projects since Godot 4.6.

## Unity

- GameObject > 3D Object > Ragdoll... (Ragdoll Wizard) assigns bones and creates `Rigidbody`,
  `CapsuleCollider` and `CharacterJoint` components; set masses from the table afterwards.
- `CharacterJoint`: low and high twist limits, swing 1 and 2 limits; enable projection to stop
  stretching.
- Switch: disable the Animator, set `isKinematic = false` on all bodies, copy bone velocities.
- Powered ragdoll: `ConfigurableJoint` with slerp drive and `targetRotation` toward the animated
  pose.

## Unreal

- Physics Asset (PhAT) generated from the Skeletal Mesh; edit bodies (capsules), constraints
  (cone, twist, swing limits) and masses.
- `SetSimulatePhysics(true)` and `SetAllBodiesBelowSimulatePhysics` for partial ragdolls;
  `Physical Animation Component` drives bodies toward the animation for hit reactions and
  powered ragdolls (strength profiles).
- Get-up: snapshot the pose with Pose Snapshot, blend from it into the get-up montage.

## three.js

- No ragdoll system; build bodies and joints in a physics library (Rapier: spherical and
  revolute joints; cannon-es: ConeTwistConstraint and HingeConstraint) and copy body transforms
  to the skeleton's bones each frame.

## Powered ragdolls

- Per joint drive: torque = stiffness x angle error - damping x angular velocity, toward the
  animated local rotation.
- Balance: keep the centre of mass over the support polygon by adjusting hip and ankle targets;
  start with a simple upward force on the pelvis and remove it as balance improves.
- Hit: drop stiffness to 10 to 30 % on hit bodies, restore over 0.5 to 1 s.

## Get-up

1. Wait until pelvis speed is under 0.2 m/s for 0.5 s.
2. Face-up or face-down from the pelvis forward vector against world up.
3. Move the character root under the pelvis, rotate it to the pelvis heading.
4. Blend from the ragdoll pose into the first frame of the matching get-up animation over
   0.2 to 0.3 s.
