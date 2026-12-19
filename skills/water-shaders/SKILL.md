---
name: water-shaders
description: >
  Builds water surfaces: Gerstner waves in the vertex stage with speeds from deep-water
  dispersion, scrolling normal maps for small ripples, depth-based colour and transparency,
  fresnel reflection, shoreline and crest foam, refraction, caustics, and stylised flat or toon
  water. Checks the wave set with a script so crests never fold. Use for "make the sea",
  "a river", "lake", "ocean waves", "water looks like plastic", "foam on the shore". Not for
  buoyancy physics (use physics-tuning) or splashes and particles (use vfx).
---

# Water shaders

Delivers a water material for the game's engine and style: a wave set in
`assets/waves.json` that passes `scripts/gerstner_check.py`, a surface shader with depth
colour, fresnel and foam, and captures of calm and rough water from the game camera. Water is
mostly about the edge where it meets the world: the shoreline, the depth gradient and the
foam carry more of the look than the waves.

## When to use

- Any visible body of water: sea, lake, river, pond, puddles, lava or slime that flows like
  water.
- "The water looks like plastic", "there is a hard line where water meets the shore", "the
  waves look fake", "water in a toon game".

**Not this skill:** objects floating on the waves (`physics-tuning`, reading the same wave
function on the CPU), splashes, spray and wakes (`vfx`), underwater fog and post effects
(`color-grading-and-post`), ocean simulation by FFT at AAA scale (`compute-shaders` covers the
dispatch; the spectrum maths is in Tessendorf's notes).

## Inputs

1. `game.yaml` or `.forjia/brief.json`: `engine`, `style_family`, `dims`, `platform.profiles`.
2. `docs/art-direction.md`: the palette and the profile's shader rules.
3. The level: where water sits, how deep, how close the camera gets, and whether the player
   swims, sails or only looks at it.
4. `.forjia/decisions.json`. Ask only the cards below; choose wave count, mesh density,
   normal map tiling and render queue yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Show a calm and a rough capture per option when cheap.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
option the art direction or the style bible implies, else the recommended one, and record it
with `"auto": true`. Any look at captures that waits on the person goes to a fresh reviewer
agent (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should the water look like? | Matching the art style: toon bands and drawn foam, or realistic with reflections / Simple and clean: flat colour with a soft gradient and shoreline foam / Detailed and realistic everywhere | *Always*, before step 2 |
| How rough is it? | Calm with gentle swell / Choppy, changing with weather or story / Still, like a pond or puddle | Before step 3 |
| Can the player go in? | No, it is scenery / Yes, swimming or boats, so waves move objects / Yes, and underwater areas | Before step 3 |

## Workflow

1. **Read the profile** (`style_profile.py show FAMILY --engine ENGINE` in
   `art-style-profiles`): toon and cartoon water use bands and drawn foam; realistic water uses
   reflection and refraction.
2. **Mesh**: a grid with spacing from the shortest wave (`--min-verts`, 4 vertices per
   wavelength); far water uses a coarser LOD or a flat plane with normal maps only.
3. **Waves**: 3 to 6 Gerstner waves in `waves.json`, lengths spread over about a factor of 6,
   directions spread over more than 30 degrees around the wind. Run
   `python scripts/gerstner_check.py waves.json` and use the speeds it prints.
4. **Vertex stage**: displace with the summed Gerstner function and rebuild the normal from
   its derivatives (`references/water-recipes.md`). Drive it from absolute time.
5. **Small detail**: two normal maps scrolling in different directions at different scales,
   blended; their strength fades with distance to stop shimmer.
6. **Colour by depth**: read the scene depth behind the surface; mix shallow and deep colours
   by water thickness, and fade alpha at the shoreline over 0.2 to 1 m.
7. **Fresnel and reflection**: Schlick fresnel with F0 0.02 mixes the depth colour toward the
   sky or reflection; screen-space or planar reflection only if the scope and device allow.
8. **Foam**: shoreline foam where water thickness is under a threshold; crest foam where the
   Gerstner Jacobian falls (pinching crests), both masked by a noise texture.
9. **Same waves on the CPU** when objects float: port the wave function to game code with the
   same parameters and time.
10. **Check and capture**: rerun the wave check, compile, capture calm and rough water from the
   game camera at every device's base resolution, and profile it (`gpu-profiling`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Wave model | Sum of 3 to 6 Gerstner waves | GPU Gems 1, ch. 1 |
| Wave speed | Deep water: c = sqrt(g · L / 2π) | Linear wave theory; GPU Gems 1, ch. 1 |
| Folding limit | Σ Q·k·A ≤ 1 | GPU Gems 1, ch. 1 |
| Steepest single wave | k·A ≤ 0.44 (H/L 0.142) | Stokes limiting wave |
| Vertices per shortest wave | 4 or more | Common practice (2 is the sampling limit) |
| Water fresnel F0 | 0.02 | Index of refraction 1.33 |
| Shoreline fade | 0.2 to 1 m of water thickness | Common practice |
| Normal maps | Two, scrolling at different angles, tiling 4 to 20 m | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Flat plane, two scrolling normal maps, depth colour and shoreline foam. |
| indie | Gerstner waves checked by the script, depth colour, fresnel, foam, distance fade, captures calm and rough. |
| aa | Wave LOD, reflections where the device allows, crest foam, CPU-matching waves for floating objects, underwater transition. |
| aaa | FFT ocean in compute, flow maps for rivers, interaction ripples, caustics, per-platform quality tiers. |

## Review gate

- **Waves** (indie and up): `python scripts/gerstner_check.py waves.json --json`. Pass: exit 0.
- **Compile** (always): the engine's shader compile check reports no errors.
- **Captures** (always): calm and rough water from the game camera, with shoreline visible, at
  each device's base resolution; no hard line at the shore, no loops on crests.
- **Cost** (indie and up): the water pass in a GPU capture stays inside its budget
  (`gpu-profiling`'s `gpu_frame_check.py`).

## Gotchas

- Loops and spikes on crests → too much steepness → keep Σ Q·k·A under 1 (the script).
- Waves look like a scrolling sheet → one speed for every wave → speed from wavelength.
- Visible repetition → wavelengths multiples of each other, or one direction → spread both.
- Hard line where water meets the shore → no depth fade → fade alpha and add foam by water
  thickness.
- Water looks like plastic → no fresnel, specular too broad → F0 0.02, sharp highlight, depth
  colour.
- Shimmer in the distance → normal maps too strong or tiled small far away → fade normal
  strength with distance, use mipmaps.
- Floating objects bob out of sync → CPU and GPU use different time or parameters → one wave
  file, one time source.
- Depth colour wrong on mobile or web → depth texture not available in that renderer →
  enable the depth texture (URP: Depth Texture on the renderer asset) or fall back to a
  vertex-colour depth mask painted on the mesh.
- Water draws over particles or under fog → render queue and blending → transparent queue,
  depth write off, fog applied in the water shader.

## Explain to the user

"I built the water from a few overlapping waves that move at real speeds for their size, plus
fine ripples, so it never repeats in an obvious way. It gets darker with depth, softly fades
and foams at the shore, and a check makes sure the waves can never fold into impossible
shapes."

## Resources

- `assets/waves.json`: a calm harbour wave set to start from.
- `scripts/gerstner_check.py`: run after any change to the waves; prints speeds and periods.
- `references/water-recipes.md`: read when writing the shader: Gerstner vertex code with
  normals, the surface fragment with depth, fresnel and foam, a Godot version and toon water.

## Related skills

- `shader-programming`: fresnel, spaces and porting.
- `toon-shading`: bands and outlines when the family is toon or cartoon.
- `godot-shaders`, `unity-shaders`, `unreal-materials`, `threejs-tsl`: engine syntax.
- `compute-shaders`: FFT oceans and wave simulation buffers.
- `vfx`: splashes, spray and wakes.
- `physics-tuning`: buoyancy on the same waves.
- `gpu-profiling`: the cost of the water pass.
- `decision-cards`: how every question here is asked.

## Sources

- Mark Finch, "Effective Water Simulation from Physical Models", GPU Gems 1, chapter 1 (NVIDIA,
  2004): Gerstner waves, the Q steepness limit, normals from derivatives.
- Jerry Tessendorf, "Simulating Ocean Water" (SIGGRAPH course notes, 2001): dispersion
  relation, FFT oceans.
- Stokes limiting wave steepness H/L ≈ 0.142 (Michell, 1893).
- Christophe Schlick, "An Inexpensive BRDF Model for Physically-based Rendering" (1994):
  fresnel approximation.
- Mesh density, fade lengths and tiling are common practice.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0;
  the Godot shader compiles headless in Godot 4.5.1.
