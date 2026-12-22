# Realistic: PBR, photogrammetry and advanced lighting

Contents: what can be reached · engine · assets · each stage · devices · review · stylised realism.

## What can be reached

Say this plainly at kickoff and in the report. A realistic open world at the level of the largest
studio productions takes hundreds of artists and years; an AI-driven run does not reach it. What
it can reach: small, dense spaces (a street, an apartment, a forest clearing) built from scanned
assets, physically based materials and real-time global illumination, at indie or aa scale.
Scale up content only after one space passes review.

When the person asks for AAA, the goal is still the full AAA target (this skill's
`aaa-target.md` reference): aim every task at it and report the gap, even when a small space is
all the run builds.

## Engine

Realistic is a goal in every engine. Keep the engine the person has or named, and build the look
with its best techniques: this skill's `engine-fidelity.md` reference has the table (bounced light,
reflections, shadows, volume, anti-aliasing, dense geometry) for each one.

- Unreal (`engine-unreal`): Lumen, Nanite, Virtual Shadow Maps, TSR (Epic documentation). The
  first suggestion only when the person has no engine in mind, at aa or aaa, on Windows with a
  dedicated GPU and 32 GB RAM.
- Unity: HDRP for the highest quality; Adaptive Probe Volumes and SSR in URP.
- Godot: Forward+ with SDFGI or VoxelGI, SSR, SSIL and volumetric fog; LightmapGI for static scenes.
- three.js: `threejs-tsl`'s realistic pipeline (screen-space GI and reflections, volumetric fog,
  temporal anti-aliasing), with one space loaded at a time to keep the download small.
- A weak development computer changes how the look is built (baked light, low editor settings,
  captures on the target machine), not the look.

## Assets

- Scanned materials and models from CC0 sources first (Poly Haven, ambientCG) through
  `free-assets`. Libraries sold or bundled for one engine (for example on Fab) carry their own
  licence: read it and record it before use.
- People, humanoid creatures and animals: `human_model.py` and `creature_model.py --finish
  realistic` (`model-sourcing`) give real anatomy, clothes, hair, fur and hand-made clips from CC0
  bases; good up to a dialogue camera, not a film close-up.
- No scan fits and no Blender: `model_kit.py --finish realistic` (`model-sourcing`) builds trees
  and props with PBR materials, good at gameplay distance, not close up.
- Every asset in real-world scale (`asset-conventions`), one texel density for close assets.
- Sculpt or scan high, bake to a game mesh (`blender-uv-bake`), unless Nanite takes the high
  mesh directly.

## Each stage

| Stage | What to do |
|---|---|
| Modelling | Real proportions and scale; bevels on every hard edge so highlights catch; LODs or Nanite. |
| Materials | Metal/roughness PBR: base colour, normal, and an ORM map (occlusion, roughness, metallic). Measured value ranges from `materials-procedural`'s `pbr-values.md`; no lighting baked into base colour. Wear where hands and weather would put it. |
| Lighting | Physical units: sun in lux, lamps in lumens or candela; exposure set from them. Real-time GI on PC; baked lightmaps with probes on weaker devices (`lighting-and-mood`, `game-visuals`). |
| Camera | Behaves like a lens: focal length, physical depth of field used sparingly, motion blur as an option. |
| Animation | Motion capture or reference-based keys, root motion, foot IK on slopes, blend spaces between speeds (`animation`). |
| UI | Minimal and diegetic where possible; thin, legible type; never over-decorated frames that fight the image. |
| Post | Temporal anti-aliasing or upscaling (TSR, DLSS, FSR), filmic tonemapping, subtle bloom, ambient occlusion, colour grading through one LUT. Film grain and chromatic aberration as options. |
| Effects | Physically plausible: smoke lit by the scene, wet surfaces lower roughness, particles that cast or receive light where it matters (`vfx`). |

## Devices

Realistic on phones means baked lighting, 1024 to 2048 px textures and far fewer dynamic lights;
pitch it as grounded realism, not console realism. On PC, set the minimum GPU in the platform plan
and test there, not only on the development machine (`performance-budgets`).

## Review

- `style_profile.py check` value spread on every key capture.
- A neutral grey sphere and a chrome sphere in the test scene: highlights and reflections match
  the light (common practice in look development).
- Base colour values inside the measured PBR range (`materials-procedural`).
- Frame time on the minimum GPU within the budget. Over it: fewer samples, lower internal
  resolution and smaller spaces first; the effect that carries the look goes last.

## Stylised realism

Physically based materials and real light under exaggerated, designed shapes: the common look of
many current action and adventure games. It reaches a finished feel far sooner than realistic,
because proportions, palette and wear are art-directed instead of measured from life.

| Stage | What to do |
|---|---|
| Modelling | Real anatomy pushed: bigger hands, heads and weapons, chunky armour, wide bevels; a silhouette per character class. Props sculpted with exaggerated wear and chipped edges. |
| Textures | PBR (base colour, normal, ORM) with painted accents: edge highlights, simplified detail, larger noise than in life; texel density 5.12 to 10.24 px/cm (common practice). |
| Shaders | The engine's standard lit material plus a rim or fresnel term; stylised water and foliage (`water-shaders`). |
| Lighting | Real-time GI, a strong key, a coloured rim; warm against cool kept stronger than in life. |
| Colour | A saturated, harmonious palette and colour script; the grade keeps saturation that filmic curves remove (`color-grading-and-post`). |
| Animation | Motion capture or keyframes with stronger anticipation and holds; readable attack poses. |
| Post | Filmic tonemapping chosen to keep saturation, bloom, mild depth of field in cutscenes. |
| Review | Value spread and saturation by `style_profile.py check`; a grayscale capture that separates characters, path and background. |
