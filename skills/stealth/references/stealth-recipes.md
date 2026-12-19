# Stealth recipes

Contents: perception loop, light sampling, noise, alert state machine, feedback.

## Perception loop (per guard, 5 to 10 times per second)

```text
to_player = player.chest - guard.eyes
d = |to_player|; angle = angle between guard.forward and to_player
if d > range: vis = 0
elif angle <= fov/2: cone = 1
elif angle <= peripheral_fov/2: cone = peripheral_factor
else: vis = 0
visible_points = count of raycasts (head, chest, feet) not blocked by walls or cover
vis = light_at(player) * stance * (1 - d / range) * cone * visible_points / 3
vis *= 1.5 if player is moving fast else 1.0
suspicion += fill_per_s * vis * dt   (only when vis >= min_visibility)
suspicion -= decay_per_s * dt        (after 2 s without seeing)
```

Spread guards over frames so each runs a few times per second.

## Light sampling

- Light probes or a coarse 3D grid of light values baked with the level; add dynamic lights the
  player can switch by distance and range.
- Or sample the light by rendering a tiny view from the player (the "light gem" approach) at a
  low rate.
- Same value drives the player's visibility indicator, so what the player sees is what guards
  use.

## Noise

| Action | Radius (common practice start) |
|---|---|
| Walking | 3 to 5 m |
| Running | 10 to 15 m |
| Landing from a jump | 8 m |
| Breaking glass, thrown object | 15 to 20 m at the impact |

Surface multipliers (metal 1.5, grass 0.5); walls cut the radius by half or block it by
pathfinding distance (sound travels around corners, use navmesh path length).

## Alert state machine

| State | Enter | Behaviour | Exit |
|---|---|---|---|
| Unaware | Start, or after returning | Patrol | Suspicion over 0.3, or a noise |
| Suspicious | Suspicion over 0.3 or noise | Stop, look, walk to the point | Suspicion 1.0 → alert; nothing for 5 s → returning |
| Searching | Lost sight while alert | Check nearby hiding spots, call others | Found → alert; timer (15 to 30 s) → returning |
| Alert | Suspicion 1.0 | Combat or chase; share the last known position | Lost sight → searching |
| Returning | Search over | Walk back to the patrol, more watchful for a while | Back on the patrol → unaware |

## Feedback

- Per guard: icon over the head (? filling, then !), a voice bark per state change.
- Off-screen guards: edge indicators showing direction and fill.
- Player: visibility indicator (light gem), footstep loudness hint, cover highlights.
- Accessibility: detection speed slider, stronger cues, an option to show vision cones.
