# Curves and smoothing

## Which one

| Need | Use |
|---|---|
| Follow a target that keeps moving | `x = lerp(x, target, 1 - exp(-k * dt))` |
| Reach a fixed value at a fixed speed | `move_toward(x, target, speed * dt)` |
| Go from A to B in a fixed time | `t = clamp(elapsed / duration, 0, 1)`, an ease of `t`, then `lerp(A, B, eased)` |
| Overshoot and settle | a spring (`procedural-animation`) |
| Pass through points | Catmull-Rom; centripetal when points are unevenly spaced, so it does not loop |
| A path shaped with handles | cubic Bezier |

`lerp(x, target, 0.1)` once per frame closes 95.8 % of the gap in half a second at 60 fps and
99.95 % at 144 fps: the feel changes with the computer. To convert it, `k = -ln(1 - 0.1) * 60`,
about 6.3.

Colours, sizes, zoom and volume change evenly to the player when their ratio is constant: blend
the logarithm (`a * (b / a) ^ t`) for zoom and scale, and decibels for volume.

## Easing

```text
ease in          t * t                   starts slow: falling, leaving
ease out         1 - (1 - t) * (1 - t)   ends slow: arriving, UI entering
smoothstep       t * t * (3 - 2 * t)     both: cameras, doors, platforms
```

## Constant speed along a curve

The parameter of a curve is not distance. On a straight cubic from 0 to 10 with short handles, a
quarter of the parameter is 1.84 along and a quarter of the length is 2.5 (measured in Godot).

- Godot: `Curve3D.sample_baked(distance)` and `get_baked_length()`, or `PathFollow3D.progress`.
- three.js: `getPointAt(u)`, not `getPoint(t)`.
- Unity: the Splines package. Unreal: `GetLocationAtDistanceAlongSpline`.
- No engine: sample 100 points, add up the lengths, and look up the distance between two of them.

Move with `distance += speed * dt`. Face along the difference between the points at `distance` and
slightly ahead; at the end of the path, keep the last facing.
