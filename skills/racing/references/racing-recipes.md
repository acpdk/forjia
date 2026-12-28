# Racing recipes

Contents: racing line, AI driver, catch-up, ghosts, kart items, checkpoints.

## Racing line

- Minimum-curvature line: start from the centreline; iteratively move each point sideways
  within the track width (minus a margin) to reduce the curvature at that point and its
  neighbours; stop when changes are small. Outside-inside-outside emerges on its own.
- Target speed per point: `v = min(top, sqrt(mu g r))`; then a backward pass limits speed so
  the car can brake in time: `v[i] = min(v[i], sqrt(v[i+1]^2 + 2 a_brake d))`, and a forward
  pass for acceleration: `v[i+1] = min(v[i+1], sqrt(v[i]^2 + 2 a_accel d))`.
- Store per point: position, target speed, distance along the lap.

## AI driver

```text
look = point on the line at distance (speed x 0.6 s + 5 m) ahead
steer = clamp(angle_to(look) * gain, -1, 1)
target = line_speed(here) * skill_factor
throttle/brake = PID on (target - speed)
avoid: if a car is ahead within 2 s and slower, pick an offset line (left or right) that is
free; return to the main line after passing
errors: per corner, random braking offset within skill (for example ±8 m) and line offset
```

## Catch-up

- Fair: AI target speed x (1 + k x clamp(distance_behind_player / 200 m, -1, 1)) with k up to
  0.05; only when the AI is off screen.
- Party: items weighted by position; a speed boost for the last place lasting a few seconds.
- Always report catch-up in options or the manual for competitive modes.

## Ghosts

- Record position and rotation per physics tick (or every 2 ticks with interpolation) for the
  best lap; save compressed (quantised positions, delta per tick).
- Input ghosts need a deterministic car (`deterministic-simulation`); position ghosts do not.
- A ghost shows only its movement. Player notes pinned to its moments are near a patent in force
  (`patent-check`, `references/techniques.md`).

## Kart items

| Item kind | Purpose | Rule of thumb |
|---|---|---|
| Boost | Catch-up | More likely in the back |
| Projectile forward | Attack the car ahead | Homing only for the back half |
| Trap behind | Defend | More likely in front |
| Shield | Defend | Short duration |

## Checkpoints

- Volumes spanning the full width and some height; index order; a lap counts when the finish is
  crossed after all checkpoints.
- Wrong-way detection: the car's forward against the track direction at the nearest point for
  over 2 s.
- Respawn at the last checkpoint, on the racing line, at a safe speed, facing forward.
