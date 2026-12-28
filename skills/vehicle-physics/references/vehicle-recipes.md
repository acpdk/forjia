# Vehicle recipes

Contents: engine setups, ray-cast suspension, tyre curve, assists, starting numbers.

## Engine setups

| Engine | Built-in path | Notes |
|---|---|---|
| Godot | `VehicleBody3D` with `VehicleWheel3D` children | Set `suspension_stiffness`, `damping_compression`, `damping_relaxation`, `wheel_friction_slip`; set the body's centre of mass to custom and low. For more control, write a ray-cast vehicle on `RigidBody3D` |
| Unity | `WheelCollider` on child objects of a `Rigidbody` | Spring, damper and target position in `JointSpring`; `WheelFrictionCurve` for forward and sideways slip; set `Rigidbody.centerOfMass` in code |
| Unreal | Chaos Vehicles plugin: `WheeledVehiclePawn` with `ChaosWheeledVehicleMovementComponent` and `ChaosVehicleWheel` classes | Torque curve, gears, differential and per-wheel suspension in the component; enable the plugin first |
| three.js | No vehicle in three.js; use a physics library | Rapier (`DynamicRayCastVehicleController`) or cannon-es (`RaycastVehicle`) |
| Bevy | Physics crate (Avian or Rapier) plus own ray-cast wheels | Ray casts per wheel in a fixed-update system |

With Rapier, measure speed as the body's velocity along its nose
(`forward.dot(body.linvel())`). In a kart test on 2026-12-22,
`currentVehicleSpeed()` changed sign with the direction the kart faced, so a speed limit built on
it stopped working.

## Ray-cast suspension (per wheel, per physics step)

```text
hit = raycast(hardpoint, -up, rest_length + wheel_radius)
if hit:
  compression = rest_length + wheel_radius - hit.distance
  speed = (compression - last_compression) / dt
  force = k * compression + c * speed            # never pull down: max(force, 0)
  body.apply_force(up * force, hardpoint)
  load = force
  v = body.velocity_at(hit.point) in wheel frame (forward, side)
  slip_angle = atan2(v.side, |v.forward|)
  lateral = -load * curve(slip_angle)             # peaks around 6-10 degrees for road tyres
  longitudinal = drive_or_brake (capped by load * mu)
  scale both so sqrt(lat^2 + lon^2) <= load * mu   # friction circle
  body.apply_force(lateral + longitudinal, hit.point)
```

## Simplified tyre curve

Pacejka's Magic Formula `y = D sin(C atan(B x - E (B x - atan(B x))))` with `D` = peak
friction x load. Starting values often quoted for a dry road tyre: B about 10, C about 1.9,
D = 1, E about 0.97 (common practice); tune against the feel, not the formula.

## Assists

| Assist | How |
|---|---|
| Anti-roll bar | Force proportional to the difference in compression between left and right wheels, pushing them toward each other |
| Speed-sensitive steering | Max steer angle shrinks as speed rises (for example 35 degrees at 0 to 8 degrees at top speed) |
| Downforce | `F = k_down * v^2` at the centre of mass |
| Traction control | Cut drive torque when slip ratio passes a limit |
| Stability control | Brake one wheel to oppose yaw beyond the steering's request |
| Air control | Small torques from stick input while no wheel touches |
| Self-righting | When upside down and slow for 2 s, apply torque or reset |

Drift assist: hold the angle with steering help or a counter torque while the drift button is held, and
let the tyre curve end the drift. A touch button that starts a drift which a friction change then keeps
alive after release is near a patent (`patent-check`, `references/techniques.md`).

## Starting numbers

| Vehicle | Mass kg | Wheelbase m | Track m | CoM height m | Ride Hz |
|---|---|---|---|---|---|
| Kart | 150 to 180 with driver | 1.0 to 1.1 | 1.0 to 1.2 | 0.25 | No suspension, or 3 to 5 |
| Hatchback | 1,100 to 1,300 | 2.5 to 2.6 | 1.5 to 1.6 | 0.5 to 0.55 | 1.2 to 1.6 |
| Sports car | 1,300 to 1,500 | 2.4 to 2.6 | 1.6 | 0.45 | 1.8 to 2.5 |
| Pickup truck | 2,000 to 2,500 | 3.2 to 3.7 | 1.7 | 0.8 | 1.0 to 1.3 |

Common practice ranges from published vehicle data; tune for the game.
