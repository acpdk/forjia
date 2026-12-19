---
name: raymarching-sdf
description: >
  Builds raymarched effects with signed distance fields: sphere tracing, SDF primitives and
  smooth blends, normals, soft shadows and ambient occlusion from the field, volumetric fog,
  clouds and god rays, and mixing a raymarched pass with the rasterised scene through depth.
  Sets step, distance and resolution caps per device and checks them with a script. Use for
  "volumetric clouds", "fog you can walk through", "metaballs", "SDF shapes", "portal effect",
  "raymarching". Not for screen-space post effects (use color-grading-and-post) or particle
  smoke (use vfx).
---

# Raymarching and signed distance fields

Delivers a raymarched effect that fits the frame: a distance function or density field,
march settings in `assets/raymarch.json` that pass `scripts/raymarch_check.py` for every
device, depth that composites correctly with the scene, and captures plus a GPU capture of its
cost. Raymarching spends per-pixel loops, so the caps decide whether it ships.

## When to use

- Volumes: fog banks, clouds, smoke columns, god rays, magic auras, underwater murk.
- Shapes a mesh handles badly: metaballs, morphing blobs, smooth unions, infinite repeats,
  fractal or impossible geometry, portal interiors.
- Soft shadows and occlusion from a distance field (a baked SDF of the level).

**Not this skill:** post effects on the final image (`color-grading-and-post`), particle
smoke and sprites (`vfx`), baking the SDF volume itself (`compute-shaders`), the cost
investigation (`gpu-profiling`), fog that the engine's renderer already offers
(`lighting-and-mood`: use the built-in volumetric fog first).

## Inputs

1. `game.yaml` or `.forjia/brief.json`: `engine`, `style_family`, `platform.profiles`.
2. The look reference in `docs/art-direction.md` and where the effect appears: full screen,
   a bounded volume or one object.
3. The GPU budget for the pass per device (`gpu-profiling`'s `gpu-budget.json`).
4. `.forjia/decisions.json`. Ask only the card below; choose steps, epsilon, render scale and
   noise yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Show a capture per option when cheap.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
option the art direction implies, else the recommended one, and record it with
`"auto": true`. A look at captures that waits on the person goes to a fresh reviewer agent
(autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| The effect is costly on weaker devices: what gives? | Lower resolution there, upscaled, same look / A simpler stand-in (cards, textures) on weak devices / Only on strong devices, off elsewhere | *Always*, at step 6, when a device's worst case fails the check |
| How soft and detailed is the volume? | Soft and smooth, few steps / Detailed and wispy, more noise and steps / Stylised, banded to match the art style | Before step 3 |

## Workflow

1. **Try the engine's feature first**: built-in volumetric fog and clouds (Godot
   `FogVolume` and volumetric fog, Unity HDRP volumetrics, Unreal Volumetric Cloud and
   Heterogeneous Volumes). Raymarch by hand only when they cannot give the look or target.
2. **Bound the march**: a box or sphere proxy mesh around the volume; the ray starts at its
   entry and ends at its exit or the scene depth, whichever is nearer.
3. **Write the field** (`references/sdf-recipes.md`): primitives, smooth unions, domain
   repetition for surfaces; a density function with noise for volumes. Keep it a true distance
   bound (operations that stretch space need `step_scale` below 1).
4. **March**: sphere tracing for surfaces (step by the distance, relative epsilon); fixed
   steps with jitter for volumes (blue noise or interleaved gradient offset per pixel, then a
   temporal or spatial filter).
5. **Shade**: normals by the tetrahedron technique (4 field samples), soft shadows by a second
   march toward the light with `shadow_steps`, AO from 5 samples along the normal.
6. **Record the settings** in `raymarch.json` with each device's resolution, render scale and
   `max_evaluations` measured on its weakest hardware, then run
   `python scripts/raymarch_check.py raymarch.json`.
7. **Composite**: write depth for surfaces (clip-space depth from the hit point) or blend
   volumes over the scene using the scene depth as the march end; upscale low-resolution
   passes with depth-aware upsampling.
8. **Capture and profile**: captures from the game camera and a GPU capture at each device's
   base resolution (`gpu-profiling`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Surface march | Sphere tracing, 64 to 128 steps | Hart 1996; common practice |
| Hit epsilon | Relative: 0.001 × distance | Common practice (Quilez) |
| Step scale | 1.0 for exact SDFs; 0.5 to 0.9 after twists, bends or noise | Hart 1996 (Lipschitz bound) |
| Volume march | 32 to 64 fixed steps with per-pixel jitter | Common practice |
| Render scale | 0.5 on PC, 0.25 to 0.5 on phones, depth-aware upsample | Common practice |
| Normals | Tetrahedron technique, 4 samples | Quilez, "normals for an SDF" |
| Soft shadow | k = 8 to 16 penumbra factor, 16 to 32 steps | Quilez, "soft shadows in raymarched SDFs" |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One bounded effect at half resolution, fixed caps, a capture. |
| indie | Settings file checked per device, bounded proxy, jittered volume march, depth composite, GPU capture. |
| aa | Temporal reprojection for volumes, quality presets per device, baked SDF volumes from compute, fallbacks from the card. |
| aaa | Raymarched lighting systems (SDF shadows and GI), shared distance fields with the engine, automated captures and cost checks in CI. |

## Review gate

- **Settings** (always): `python scripts/raymarch_check.py raymarch.json --json`. Pass: exit 0.
- **Compile** (always): `glslangValidator` for GLSL, the engine's compile check otherwise.
- **Captures** (always): the effect from the game camera on every device profile, with scene
  geometry crossing it: no halo at the intersection, no banding visible at the base
  resolution.
- **Cost** (indie and up): the pass time in a GPU capture fits its budget (`gpu-profiling`).

## Gotchas

- Surfaces with holes or overstepped thin parts → the field is not a true distance (twists,
  noise, scaling) → `step_scale` below 1, or correct the scale factor.
- Banding rings in fog → fixed step positions → jitter the start per pixel and filter.
- Far surfaces cost every step and still miss → absolute epsilon → relative epsilon.
- A grey halo where geometry crosses the volume → the march ignores scene depth → end the ray
  at the scene depth.
- Cost explodes on phones → full resolution, unbounded rays → render scale, bounding proxy,
  caps in the settings file.
- Edges shimmer at half resolution → bilinear upsample across depth edges → depth-aware
  upsampling.
- Black pixels where steps run out → undefined `on_exhaust` → choose "miss" or "hit"
  explicitly.
- Normals noisy on a noise-displaced surface → epsilon for normals too small → scale the
  normal epsilon with distance.

## Explain to the user

"This effect is drawn by stepping through a 3D shape or a cloud of density for every pixel,
which makes soft volumes and smooth blobs that meshes cannot. Because it is costly, it has a
hard limit on steps and resolution for each device, a check confirms those limits fit, and it
blends with the rest of the scene where objects pass through it."

## Resources

- `assets/raymarch.json`: settings for one effect with PC and phone budgets.
- `scripts/raymarch_check.py`: run after any change to steps, distance, epsilon or devices.
- `references/sdf-recipes.md`: read when writing the field and the march: primitives, smooth
  union, sphere tracing, normals, soft shadows, volume march and depth output.

## Related skills

- `shader-programming`: spaces, precision and porting.
- `compute-shaders`: baking SDF volumes and 3D noise.
- `water-shaders`, `toon-shading`: water and stylised looks that sometimes use SDFs.
- `lighting-and-mood`: built-in volumetric fog and the scene's light.
- `gpu-profiling`: measuring the pass.
- `godot-shaders`, `unity-shaders`, `unreal-materials`, `threejs-tsl`: engine syntax.
- `decision-cards`: how every question here is asked.

## Sources

- John C. Hart, "Sphere Tracing: A Geometric Method for the Antialiased Ray Tracing of
  Implicit Surfaces", The Visual Computer (1996).
- Inigo Quilez, articles "distance functions", "smooth minimum", "normals for an SDF" and
  "soft shadows in raymarched SDFs": https://iquilezles.org/articles/
- Sébastien Hillaire, "Physically Based Sky, Atmosphere and Cloud Rendering in Frostbite"
  (SIGGRAPH 2016 course): jittered volume marching and temporal filtering.
- Step counts, render scales and the evaluation budgets are common practice.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0.
