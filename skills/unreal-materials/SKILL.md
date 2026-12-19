---
name: unreal-materials
description: >
  Builds Unreal Engine materials: master materials with instances, material functions and
  layers, parameter collections, static switches and the permutations they cost, Custom node
  HLSL, post-process and decal materials, quality switches for mobile, Nanite and WPO costs,
  and the instruction and sampler budgets per device checked by a script from the Stats
  panel. Use for "Unreal material", "material instance", "shader complexity is red", "too
  many samplers", "shaders take forever to compile". Not for Niagara particles (use
  unreal-niagara) or effect maths (use shader-programming).
---

# Unreal materials

Delivers a material library an Unreal project can scale: a few master materials with
parameters, an instance for every placed asset, shared functions, budgets in
`assets/material-budgets.json` that every material in `materials.csv` meets
(`scripts/material_budget.py`), and captures in the Shader Complexity view and a GPU capture.
Targets Unreal Engine 5.9; editor automation goes through `engine-unreal`.

## When to use

- Setting up the material library for an Unreal game: masters, instances, functions,
  layers, parameter collections.
- Writing stylised or special materials: toon (`toon-shading`), water (`water-shaders`),
  raymarched volumes (`raymarching-sdf`), post-process outlines, decals, foliage wind.
- "Shader complexity is red", "too many samplers", "compiling shaders 10,000", mobile
  materials, Nanite materials with world position offset.

**Not this skill:** Niagara systems (`unreal-niagara`), Blueprint logic (`unreal-blueprints`),
editor scripting and packaging (`engine-unreal`, `unreal-packaging`), effect maths
(`shader-programming`), finding the GPU bottleneck (`gpu-profiling`).

## Inputs

1. `game.yaml`: engine version, `platform.profiles`, `style_family`.
2. `docs/art-direction.md`: the profile's shader rules and the asset list.
3. The project's rendering settings: Lumen or not, Nanite, Substrate, forward or deferred,
   mobile renderer for phones.
4. `.forjia/decisions.json`. Ask only the card below; choose master count, parameters,
   switches and sampler sources yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Material structure, switches and samplers are technical: decide
them with the Defaults.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and send any look review to a fresh
reviewer agent (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Weaker devices cannot afford every material feature: what changes there? | Lighter versions through quality switches, same look from a distance / Fewer features everywhere, one look on every device / Weaker devices keep everything at a lower frame rate | At step 7, when a device profile's materials miss their budget |

## Workflow

1. **Plan masters**: one master per surface family (opaque surfaces, masked foliage,
   translucent water or glass, characters, post-process), each with the parameters the art
   direction needs. Record them in `docs/art-direction.md`.
2. **Build shared logic as Material Functions** (triplanar, wind, toon ramp, wetness) and
   share global values (wind, wetness, sun direction for toon) through a Material Parameter
   Collection.
3. **Instance everything**: every placed asset uses a Material Instance Constant; runtime
   changes use a Dynamic Material Instance created once and kept.
4. **Static switches sparingly**: each one can double the permutations; prefer dynamic
   parameters for cheap branches and Material Quality Level switches for device tiers.
5. **Samplers**: set texture samples' Sampler Source to a shared wrap or clamp sampler when a
   material approaches 16 samples; pack masks into channels (roughness, AO and metal in one
   texture).
6. **Custom node** only for loops or maths the graph cannot express (raymarching); keep it
   small and comment the inputs.
7. **Measure**: open each master's Stats (base pass pixel and vertex instructions, samplers)
   and the Platform Stats window per target; write a row per material in `materials.csv` and
   run `python scripts/material_budget.py materials.csv`.
8. **View the scene** in the Shader Complexity and Quad Overdraw view modes; capture with
   `forjia engine capture`, then a GPU capture (`ProfileGPU` or Unreal Insights,
   `gpu-profiling`).
9. **Warm the cache**: record a PSO cache for the shipped build so players do not hitch on
   first use (`loading-and-streaming`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Samplers per material | 16, more only with a shared sampler source | Shader Model 5 limit; Unreal material compiler error |
| Placed assets | Material Instance Constant of a master | Epic, Instanced Materials docs |
| Global values | Material Parameter Collection | Epic docs |
| Static switches per master | 4 or fewer | Common practice (permutations double per switch) |
| Pixel instruction budgets | `assets/material-budgets.json` per device and blend mode | Common practice |
| Mobile variants | Quality Switch and Feature Level Switch nodes | Epic, mobile material docs |
| Translucency | Only where needed; water uses the Single Layer Water shading model | Epic docs |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One or two masters with instances, no custom nodes. |
| indie | Masters per surface family, functions and a parameter collection, budgets checked by the script, Shader Complexity capture. |
| aa | Material layers for complex assets, quality tiers per device, PSO cache, per-device budgets from GPU captures. |
| aaa | A material library with ownership and review, automated stats export in CI, shader permutation budgets, per-platform certification captures. |

## Review gate

- **Budgets** (indie and up): `python scripts/material_budget.py materials.csv --json`.
  Pass: exit 0.
- **Compile** (always): the packaged build log has no material errors
  (`engine-unreal`'s cook command).
- **Shader Complexity** (indie and up): a capture of each level in the Shader Complexity
  view shows no large red or white areas outside effects that are budgeted to be costly.
- **GPU** (aa and up): base pass and translucency times fit `gpu-profiling`'s budget.

## Gotchas

- "Shader is using too many samplers" → more than 16 texture samples → shared sampler source,
  packed channels.
- Hours of shader compiling → static switches and usage flags multiplying permutations →
  fewer switches, uncheck unused Usage flags, dynamic parameters.
- An instance changed at runtime does nothing → editing the constant instance → create a
  Dynamic Material Instance once and set its parameters.
- Foliage shimmers or costs a lot with Nanite → masked materials and WPO on Nanite →
  limit WPO distance (World Position Offset Disable Distance) and prefer opaque leaves where
  the style allows.
- Toon looks smooth again → Lumen and skylight add soft light over the steps → toon via
  post-process on a stencil mask, or unlit with a parameter-collection light.
- Translucent water sorts badly with fog or particles → translucency sort order and
  separate translucency settings → Single Layer Water, explicit translucency sort priority.
- First-use hitch in builds → no PSO cache → bundle a recorded PSO cache.

## Explain to the user

"I built the game's materials around a few master materials that every object uses with its
own settings, so the look stays consistent and changes are quick. A script checks each
material stays within what each device can draw smoothly, and a cost view of every level
shows nothing is unexpectedly expensive."

## Resources

- `assets/material-budgets.json`: instruction budgets per device and blend mode.
- `assets/materials.csv`: the format of the material list, with sample rows.
- `scripts/material_budget.py`: run after adding or changing materials.
- `references/material-library.md`: read when planning masters, writing a Custom node,
  exporting stats, or making post-process, decal and mobile variants.

## Related skills

- `engine-unreal`: editor scripting, captures and cooking.
- `unreal-niagara`: particle materials and systems.
- `toon-shading`, `water-shaders`, `raymarching-sdf`: effect recipes implemented here.
- `shader-programming`: HLSL for Custom nodes.
- `gpu-profiling`: `ProfileGPU`, Unreal Insights and pass budgets.
- `loading-and-streaming`: PSO caches and first-use hitches.
- `decision-cards`: how every question here is asked.

## Sources

- Epic Games, Unreal Engine documentation: Instanced Materials, Material Functions, Material
  Parameter Collections, Layered Materials, Custom Expressions, Single Layer Water, PSO
  caching: https://dev.epicgames.com/documentation/unreal-engine
- Sampler limit: the Shader Model 5 limit of 16 samplers per shader stage, reported by the
  material compiler as "Shader is using too many samplers"; lifted by shared sampler
  sources (Unreal Engine forum threads on the error).
- Epic Games, Python API `MaterialEditingLibrary.get_statistics` and `MaterialStatistics`:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MaterialStatistics
- Instruction budgets and switch counts are common practice.
- Last verified: 2026-12-19. `material_budget.py` is tested on fixtures; the numbers come
  from the editor's Stats panel.
