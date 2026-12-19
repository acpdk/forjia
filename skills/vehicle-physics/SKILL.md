---
name: vehicle-physics
description: >
  Builds drivable vehicles: raycast or wheel-collider suspension with springs and dampers
  tuned by natural frequency and damping ratio, tyre grip from slip curves, drivetrain and
  gears, steering with speed sensitivity, anti-roll, downforce and arcade assists, in Godot,
  Unity, Unreal Chaos Vehicles and three.js. A script checks a vehicle's setup for bounce,
  rollover and step size. Use for cars, karts, bikes, tanks, "the car flips", "it slides like
  ice", "bounces" or drifting. Not for race structure and AI drivers (use racing) or general
  physics settings (use physics-tuning).
---

# Vehicle physics

Delivers a vehicle that drives the way the game wants (arcade, sim-cade or sim): its numbers in
`docs/vehicles/<name>.json` checked by `scripts/vehicle_check.py`, the engine setup, a set of
assists matched to the feel, and a test track run with telemetry.

## When to use

- Any game where the player drives, rides or pilots something with wheels or tracks.
- "The car flips in every turn", "it bounces forever", "it slides like on ice", "drifting
  feels impossible", "it falls through the floor at high speed".

**Not this skill:** tracks, laps, rubber banding and AI drivers (`racing`); fixed timestep,
tunnelling and solver settings in general (`physics-tuning`); the engine's raw physics API
(`godot-physics`, `unity-physics`); camera follow (`camera-systems`).

## Inputs

1. `docs/game-sheet.md` and `.forjia/decisions.json`: arcade or simulation, the vehicles, the
   input devices (gamepad triggers, keyboard, touch).
2. `game.yaml`: engine and physics tick.
3. Reference numbers for each vehicle (mass, wheelbase, track, centre of mass height); use
   `references/vehicle-recipes.md` starting values when there is no real vehicle.
4. Choose suspension, tyre model and assists yourself and say what you chose; ask only the card
   below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and have a bot driver run the test track in
step 8 instead of a person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should driving feel? | Arcade: grips hard, easy drifts, forgiving (most players) / Sim-cade: real weight transfer, assists on / Simulation: real tyre and drivetrain behaviour, assists optional | *Always*, at step 1 |

## Workflow

1. **Write `docs/vehicles/<name>.json`** from `assets/vehicle.json`: mass, wheelbase, track,
   centre of mass height and position, spring and damper rates per axle, tyre friction, physics
   tick, top speed and feel.
2. **Check it**: `python scripts/vehicle_check.py docs/vehicles/<name>.json`. Fix bounce,
   overdamping, rollover risk and step-size problems before touching the engine.
3. **Body**: one rigid body with the real mass; lower the centre of mass explicitly (engines
   compute it from colliders, which puts it too high); collider slightly above the ground.
4. **Suspension**: one ray or shape cast per wheel from the hardpoint; spring force
   `k × compression`, damper force `c × compression speed`, applied at the hardpoint. Use the
   engine's wheel component where it exists (`references/vehicle-recipes.md`).
5. **Tyres**: longitudinal and lateral force from slip ratio and slip angle through a curve
   that peaks then falls (simplified Pacejka or a curve asset), scaled by the wheel's load and
   capped by the friction circle.
6. **Drivetrain**: torque curve, gears and final drive to wheel torque; arcade games can apply
   a force at the body directly.
7. **Assists for the chosen feel**: anti-roll bars, speed-sensitive steering, traction and
   stability control, a downforce that grows with speed squared, an in-air self-righting
   torque, a drift assist that holds the slip angle.
8. **Test track**: straight, hairpin, chicane, bumps and a jump. Log speed, slip angles,
   suspension compression and wheel contacts per tick; tune one number at a time.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Ride frequency | 1.0 to 2.0 Hz road cars, 2.5 to 5 Hz race cars and karts | Milliken and Milliken, *Race Car Vehicle Dynamics* (common practice ranges) |
| Damping ratio | 0.2 to 0.7; arcade near 0.6 to settle quickly | Common practice |
| Rear vs front frequency | Rear 10 to 20 % higher (flat ride) | Olley's flat-ride guidance, common practice |
| Physics tick for cars | 60 Hz minimum, 100 to 120 Hz for simulation | Common practice |
| Tyre friction | 1.0 dry road; 0.7 wet; 0.3 to 0.4 snow | Common practice |
| Rollover | Static stability factor (track / 2h) above the friction coefficient | NHTSA static stability factor |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine wheel component or a ray-cast kart, arcade grip, one checked vehicle. |
| indie | Checked setup for each vehicle, assists matched to the feel, test track with telemetry. |
| aa | Tyre curves per surface, drivetrain with gears, damage to handling, force feedback. |
| aaa | Data-driven vehicle tuning tools, per-surface audio and particles from slip, replays from inputs, sim and arcade presets. |

## Review gate

- **Setup** (always): `python scripts/vehicle_check.py docs/vehicles/<name>.json --json` exits 0
  for every vehicle.
- **Track run** (indie and up): a telemetry log from step 8 shows no wheel losing contact on
  flat ground, no flip in the hairpin at the intended speed, and the car settling within two
  oscillations after the bump.
- **Feel** (always): a capture of the hairpin and the jump, judged against the chosen feel by a
  reviewer agent or the person.

## Gotchas

- Flips in every turn → centre of mass at the collider's centre → set it low in code; check the
  static stability factor.
- Bounces forever → damping ratio near 0 → raise the damper to a ratio of 0.3 or more.
- Explodes or jitters at high speed → spring too stiff for the tick (ω × dt too large) → softer
  spring or higher physics rate.
- Slides like ice → friction applied as a constant, not from slip, or too little load on the
  tyres → slip-based curve and real mass.
- Car slowly creeps sideways when parked → lateral force from tiny slip at rest → zero slip
  forces below a small speed and apply a brake.
- Falls through the floor at speed → a long step moves the wheel past thin colliders →
  continuous collision on the body, thicker ground colliders, higher rate.
- Drifts impossible → rear grip never drops below front → lower rear lateral grip in the drift
  state or use a drift assist.

## Explain to the user

"The car now has real springs, tyres and weight. A script checked its numbers so it doesn't
bounce forever or flip in every corner, and I tuned it on a test track to feel the way you
chose."

## Resources

- `assets/vehicle.json`: example vehicle file to copy to `docs/vehicles/`.
- `scripts/vehicle_check.py`: suspension frequency, damping, rollover, step size and tunnelling
  checks; run after every tuning change.
- `references/vehicle-recipes.md`: read when setting up a vehicle in an engine, writing a tyre
  curve or picking starting numbers for a vehicle type.

## Related skills

- `racing`: tracks, AI drivers and race rules.
- `physics-tuning`: tick, interpolation and solver settings.
- `camera-systems`: chase camera; `game-feel`: speed effects, shake.
- `deterministic-simulation`: when vehicles are replayed or networked by inputs.
- `destruction`: crash damage that breaks parts off.
- `decision-cards`: how every question here is asked.

## Sources

- William and Douglas Milliken, *Race Car Vehicle Dynamics*, SAE, 1995.
- Hans Pacejka, *Tyre and Vehicle Dynamics*, Butterworth-Heinemann (Magic Formula).
- NHTSA, Static Stability Factor in the rollover resistance ratings.
- Unreal Engine documentation, "Chaos Vehicles"; Unity manual, "Wheel colliders"; Godot class
  reference, `VehicleBody3D` and `VehicleWheel3D`.
- Last verified: 2026-12-19. `vehicle_check.py` is tested on fixtures.
