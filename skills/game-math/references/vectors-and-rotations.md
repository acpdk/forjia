# Vectors and rotations

## What each operation answers

| Question | Operation |
|---|---|
| Which way and how far is it? | `offset = target - me`; direction is `offset / length` when length is above 0 |
| Is it ahead or behind? | `dot(forward, offset)`: positive ahead, negative behind |
| Is it inside my view? | `dot(forward, direction) > cos(half_angle)` |
| Is it on my left or right? | 2D: sign of `fx * oy - fy * ox`; 3D: sign of `dot(right, offset)`. Do not use the cross product's sign from memory: it changes with the engine's handedness |
| How fast is it closing in? | `-dot(relative_velocity, direction)` |
| How do I slide along a wall? | `v - normal * dot(v, normal)` |
| How do I bounce? | `v - 2 * normal * dot(v, normal)` |
| Is it within range? | compare squared lengths, which saves a square root per check |

## Axes and functions per engine

| | Godot | Unity | Unreal | three.js |
|---|---|---|---|---|
| Up, forward | +Y, -Z | +Y, +Z | +Z, +X | +Y; objects +Z, cameras -Z |
| Handedness | right | left | left | right |
| Face a point | `look_at`, `Basis.looking_at` | `Quaternion.LookRotation` | `UKismetMathLibrary::FindLookAtRotation` | `object.lookAt` |
| Turn at a limited speed | `rotate_toward` (angles) | `Quaternion.RotateTowards`, `Mathf.MoveTowardsAngle` | `FMath::RInterpConstantTo` | `quaternion.rotateTowards` |
| Shortest angle | `angle_difference` | `Mathf.DeltaAngle` | `FMath::FindDeltaAngleDegrees` | wrap it yourself |
| Blend rotations | `Quaternion.slerp` | `Quaternion.Slerp` | `FQuat::Slerp` | `quaternion.slerp` |
| Smooth by time | `1 - exp(-k * delta)` | `Mathf.SmoothDamp` or `1 - Mathf.Exp(-k * dt)` | `FMath::VInterpTo` | `MathUtils.damp` |

Units: Godot and three.js angles are radians in code, Unity and Unreal use degrees. In Godot 2D,
and in a browser canvas, y points down, so a positive angle turns clockwise.

## Rules for rotations

1. Never add or interpolate the three Euler angles of a free rotation: two axes can line up and
   one direction is lost (gimbal lock). Keep a quaternion or basis, and build it from angles only
   for a yaw and a limited pitch.
2. Order matters. `A * B` applies B first, then A. World-space turn: `turn * rotation`. Local
   turn: `rotation * turn`.
3. Renormalise a quaternion or basis that is multiplied every frame; error adds up.
4. To turn at a limited speed in 3D: `angle = from.angle_to(to)`, then
   `from.slerp(to, min(1, speed * dt / angle))` when the angle is above 0.
