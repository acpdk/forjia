# Projectiles and aiming

## One equation for every shot

A shot at velocity `V` meets a target at offset `d`, moving at `u`, after `t` seconds when:

```text
V = d / t + u - g * (t + dt) / 2      dt = physics step for a simulated body, 0 for exact motion
```

`g` is the gravity vector on the shot, zero for a straight one. What is fixed decides the rest:

- **Speed fixed** (a gun): find the `t` where `|V|` equals the speed. The first is the flat arc,
  the last the high arc; none means out of reach. `aim_solver.py` and `aim.gd` scan for it and
  refine, which works in 2D and 3D, with or without gravity, without a special case.
- **Time fixed** (a grenade that lands when its fuse ends, a boss's jump): put `t` in and read
  `V`. No solving. This is also the simplest way to throw something exactly onto a point.
- **Height fixed** (a lob over a wall): with `h` above the start and the target `y` above it,
  rise time is `sqrt(2 h / g)`, fall time `sqrt(2 (h - y) / g)`; add them for `t`.

Unreal has `UGameplayStatics::SuggestProjectileVelocity` for a still target. Check its result with
a flight in the game all the same.

## Use in Godot

```gdscript
const Aim := preload("res://core/aim.gd")

func fire(target: Node3D, target_velocity: Vector3) -> void:
    var gravity: Vector3 = get_gravity() if shot_falls else Vector3.ZERO
    var step := 1.0 / Engine.physics_ticks_per_second
    var velocity := Aim.launch(target.global_position - muzzle.global_position, target_velocity,
            gravity, shot_speed, 5.0, step)
    if velocity == Vector3.ZERO:
        return                      # out of reach: move closer, never fire at a wrong point
```

Give the shot damping 0 with the replace mode, so the project's default damping does not slow it.

## Fairness

- Take the target's velocity from its body, smoothed over 0.1 to 0.2 s (common practice), so one
  sharp turn does not throw the aim across the screen.
- Add error to the aim point, not to the final velocity: an error in the point means the same
  miss at every range.
- A target that changes direction after the shot is missed. That is what lets the player dodge.

## Homing shots

Turn the velocity towards the target by at most `turn_rate * dt` each step and keep its length.
The tightest circle has radius `speed / turn_rate` (radians per second): a target inside it is
orbited for ever, so end the shot after a time limit or when it moves away.

## Drag

The equation has no drag. With drag the path has to be simulated: fly the shot in a loop with
the game's own step, compare where it lands with the target, and correct the aim a few times. Do it
only when the drag is visible to the player.
