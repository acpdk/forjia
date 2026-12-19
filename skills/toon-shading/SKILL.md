---
name: toon-shading
description: >
  Builds toon and cel shading: light quantised into 2 or 3 bands by a ramp, shadow tints,
  rim and specular highlights, inverted-hull outlines with a constant screen width,
  screen-space edges from depth and normals, and the normals and textures that make bands
  fall in drawn shapes. Gives Godot, Unity URP, Unreal and three.js recipes and a ramp
  checker. Use for "cel shaded", "anime look", "toon shader", "outlines", "comic style".
  Not for picking the art style family (use art-style-profiles) or generic effect maths
  (use shader-programming).
---

# Toon and cel shading

Delivers a toon lighting model and an outline setup for the game's engine: a ramp texture
that passes `scripts/toon_ramp.py --check`, a lit shader that reads it, outlines that keep one
width in pixels at every distance, and captures at three distances that show clean bands. The
`toon` family in `art-style-profiles` says what the look is; this skill builds it.

## When to use

- The style family is `toon` or `anime-3d`, `painterly-3d`, `noir` or `papercraft` (their
  variants of the ramp), or `cartoon` or `hand-painted` with a toon or wrap-light trait.
- "Cel shaded", "anime look", "like a comic", "the shading looks smooth, I want hard
  shadows", "outlines flicker", "outlines are too thick far away".
- Adding rim light, hard specular highlights or hatching to a stylised character.

**Not this skill:** choosing the style family and its budgets (`art-style-profiles`), effect
maths shared by all shaders such as dissolve and fresnel (`shader-programming`), Godot syntax
(`godot-shaders`), post-process grading (`color-grading-and-post`), sprite outlines in 2D
(`shader-programming`'s 2D outline).

## Inputs

1. `game.yaml` or `.forjia/brief.json`: `engine`, `style_family`, `platform.profiles`.
2. `docs/art-direction.md`: the profile's shader and outline rules, the palette and the band
   count if the bible fixed one.
3. A character and a prop with their normals, and the scene's main light.
4. `.forjia/decisions.json`. Ask only the cards below; pick ramp size, filtering, outline
   method per object and shader structure yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Show the same character rendered per option when cheap.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
option the art direction or the style bible implies, else the recommended one, and record it
with `"auto": true`. A look at captures that waits on the person goes to a fresh reviewer agent
(autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How many light bands? | Two: lit and shadow, the cleanest anime look / Three: lit, mid and shadow, more form / A soft toon: bands with a narrow blend | *Always*, before step 2 |
| What do the outlines look like? | Thin dark lines on characters, none or faint on the world / Bold lines on everything, comic style / No outlines, shape from bands and rim | Before step 5 |
| Where does colour go in shadow? | A cool tint per material, colour stays alive / A darker version of the same colour / One shared shadow colour for the whole scene | Before step 3 |

## Workflow

1. **Read the profile** (`python <skills>/art-style-profiles/scripts/style_profile.py show
   toon --device pc --engine ENGINE`) and copy its shader and outline rules into the shader
   plan in `docs/art-direction.md`.
2. **Author the ramp**: `python scripts/toon_ramp.py art-source/shaders/toon_ramp.png --bands 3
   --shadow 0.45`. Import it with nearest (point) filtering, clamp, no mipmaps, no sRGB
   conversion: it holds data, not colour.
3. **Write the lit shader** for the engine from `references/toon-recipes.md`: N·L times the
   shadow term, looked up in the ramp; shadow colour from a per-material tint, not black;
   ambient as a flat term. Godot uses `light()`; URP a custom lit pass
   (`unity-shaders`); Unreal an unlit material that steps the main light's N·L from a
   material parameter collection, or a post-process material over the lit scene
   (`unreal-materials`); three.js `MeshToonMaterial` with `gradientMap` or a TSL node
   (`threejs-tsl`).
4. **Fix the bands on faces and hair** before touching the shader: transfer normals from a
   sphere or smooth proxy in Blender (Data Transfer modifier) so shadows fall in clean shapes
   (`character-modeling`).
5. **Outlines**: inverted hull on characters (second pass, front faces culled, offset along
   smoothed normals stored in a vertex colour or UV channel, width in pixels); screen-space
   edges from depth and normals on the world, applied before UI. Vertex colour scales hull
   width per area (thin at fingertips, zero inside the mouth).
6. **Rim and specular**: a hard-stepped fresnel rim on the lit side only, and a stepped
   Blinn-Phong highlight; both off on matte materials.
7. **Check the ramp and compile**: `python scripts/toon_ramp.py --check
   art-source/shaders/toon_ramp.png`, then compile every shader (`godot-shaders` headless check,
   Unity's console, Unreal's material compile, `glslangValidator` for raw GLSL).
8. **Capture** the character at near, mid and far distance with
   `forjia engine capture` and run `art-style-profiles`' `style_profile.py check` on them.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Bands | 2 or 3 | Common practice; `art-style-profiles` toon profile |
| Ramp texture | 256 × 1, 8-bit grey, nearest filter, clamp, no mipmaps, linear (not sRGB) | Common practice |
| Shadow level | 0.35 to 0.6 of lit, tinted cool, never black | Common practice |
| Outline width | 1 to 3 px at 1080p, scaled with resolution height | Common practice |
| Outline method | Inverted hull on characters, depth-and-normal edges on the world | Common practice; Motomura, GDC 2015 |
| Outline normals | Smoothed normals baked into a vertex colour or spare UV channel | Common practice |
| Anti-aliasing with outlines | MSAA or FXAA; TAA only with a sharpen pass | Common practice; `art-style-profiles` |
| Rim | Step at fresnel 0.6 to 0.7, lit side only | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine toon material or a 2-band ramp shader, hull outline on the player only. |
| indie | Ramp shader on every lit material, hull outlines with smoothed normals, edges on the world, ramp checked, three-distance captures. |
| aa | Per-material shadow tints and ramps, vertex-colour width control, transferred face normals, rim and specular, art review of every character. |
| aaa | Hand-tuned normals per character, per-shot light rigs for cutscenes, outline LOD, a lookdev scene re-captured on every art change. |

## Review gate

- **Ramp** (always): `python scripts/toon_ramp.py --check RAMP.png --json`. Pass: exit 0, the
  band count chosen on the card.
- **Compile** (always): the engine's compile check reports no shader errors.
- **Distance captures** (indie and up): captures at near, mid and far show the same outline
  width in pixels (measure it on the PNGs, within 1 px) and 2 to 3 clean bands with no
  speckle on faces.
- **Style check** (indie and up): `style_profile.py check CAPTURE.png --family toon` exits 0.

## Gotchas

- Bands blur into a gradient → bilinear filtering or mipmaps on the ramp → nearest filter,
  clamp, no mipmaps.
- Shadow speckle on faces → triangulated normals → transfer normals from a smooth proxy.
- Hull outline breaks at hard edges → split normals push faces apart → offset along smoothed
  normals stored in a vertex channel.
- Outline thick up close, gone far away → offset in world units → scale the clip-space offset
  by `w` and divide by the viewport size.
- Outline smears or crawls in motion → TAA → MSAA or FXAA, or sharpen after TAA.
- Shadows pure black → ramp starts at 0 → raise the shadow level and tint it.
- Extra lights turn bands into gradients → every light adds smooth N·L → step each light
  through the ramp, or let fill lights add flat ambient only.
- SSAO muddies the flat fills → ambient occlusion on → turn it off or bake soft AO into the
  shadow tint map.
- Ramp darkens in sRGB → imported as colour → mark the ramp linear (data).

## Explain to the user

"I made the light fall in two or three hard steps instead of a smooth gradient, the way a
drawn comic or anime frame looks, and added clean outlines that stay the same thickness near
and far. A script checks the light ramp stays crisp, and screenshots at three distances
confirm the look holds."

## Resources

- `scripts/toon_ramp.py`: writes a ramp PNG; `--check` counts bands and flags soft edges.
- `references/toon-recipes.md`: read when writing the shader: GLSL ramp lighting, hull
  outline vertex shader, edge detection, and the Godot, URP, Unreal and three.js versions.
- `references/style-variants.md`: read when the family is `anime-3d` (face shadow map, hair
  band, outline width from vertex colour), `painterly-3d` (edge darkening, bleeding, paper and
  granulation passes), `noir` (hard ramp and accent grade) or `papercraft` (wrap and
  transmission).

## Related skills

- `art-style-profiles`: the toon family's rules and budgets this skill builds.
- `shader-programming`: fresnel, spaces and GLSL to HLSL porting.
- `godot-shaders`, `unity-shaders`, `unreal-materials`, `threejs-tsl`: engine syntax.
- `character-modeling`: normals and vertex colours for bands and outlines.
- `lighting-and-mood`: the main light the shader reads.
- `gpu-profiling`: the cost of the outline pass.
- `decision-cards`: how every question here is asked.

## Sources

- Junya C. Motomura, "GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D", GDC 2015
  (ramp lighting, vertex-colour outline control, edited normals).
- Godot documentation, Spatial shaders (`light()`, `DIFFUSE_LIGHT`, `ATTENUATION`):
  https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/spatial_shader.html
- three.js documentation, MeshToonMaterial (`gradientMap` with NearestFilter):
  https://threejs.org/docs/#api/en/materials/MeshToonMaterial
- Band counts, widths and thresholds are common practice unless named above.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0;
  the Godot shader compiles headless in Godot 4.5.1.
