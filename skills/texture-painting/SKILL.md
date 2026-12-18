---
name: texture-painting
description: >
  Paints unique textures directly on 3D models with ArmorPaint 1.0 (open source), guided step by
  step because it has no batch automation, then measures the exported maps instead of trusting
  them: all maps present, same size, valid normal map, sane base colour and metal values.
  Krita or GIMP for touch-ups. Use when the user asks to "paint the character", add wear, dirt,
  decals or hand-painted detail to one model. Not for tileable surface materials (use
  materials-procedural) or 2D sprites (use art-2d).
---

# Texture painting

Deliver the painted texture set of one model (base colour, normal, roughness, metallic, AO,
optional emission and height), exported in the engine's layout and proven valid by a script,
with a render that shows it on the model.

## When to use

- Hero props, characters, weapons and vehicles that need unique wear, dirt, decals, logos or
  hand-painted style.
- Layering smart materials over baked maps (normal, AO, curvature) of one model.
- Fixing a painted texture: seams, blur, wrong colours.

**Not this skill:** repeating surfaces (`materials-procedural`), UVs and bakes
(`blender-uv-bake`), sprites and UI art (`art-2d`), engine packing and compression
(`textures-to-engine`).

## Inputs

- `game.yaml`: `game.art_style`, `engine.name`, `game.scope`, `host.gpu` (VRAM matters for
  ArmorPaint's neural nodes), `tools`.
- The low-poly mesh with clean UVs and its bakes (`blender-uv-bake`): normal, AO.
- The art direction (style guide, palette) and reference images.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that the
  style guide and the log do not answer.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should this model be painted? | I guide you step by step in ArmorPaint (open source; ready-made builds are paid, or build it free from source) / Simple masks in Blender Texture Paint (free, less detail) / Skip painting: one tileable material from `materials-procedural` (fastest) | *Always*, before step 2 |
| New or worn? | Lightly used: wear on edges, dirt in cavities / Clean and new / Heavily battle-worn, with scratches and grime | *Always*, before step 3; show a quick render of each on the model when cheap |
| What painting style? | Follow the game's art style (keeps assets consistent) / Realistic materials / Hand-painted look with painted light and shade | Before step 3, when the style guide does not say |
| How sharp should the textures be? | 2048 px for heroes, 1024 px for props (balanced) / 1024 px for everything (smaller download, softer) / 4096 px for close-up heroes (sharpest, largest; aa and aaa) | Before step 4, when the asset plan gives no resolution |

## Workflow

1. **Check the inputs.** `forjia review mesh MODEL.blend` passes (UVs, no overlap). Bakes exist.
   Export the mesh for painting as glTF: `forjia export MODEL.blend --engine godot --out art/paint/`
   (glTF is the most direct import for ArmorPaint; FBX and OBJ also work).
2. **Pick the tool**: ask the how-to-paint card, then use [tool choice](references/tool-choice.md):
   ArmorPaint for 3D painting; Blender Texture Paint for simple masks; Krita or GIMP for touch-ups
   on the exported PNGs.
3. **Paint in ArmorPaint** with the guided steps in
   [ArmorPaint steps](references/armorpaint-steps.md). Give the user one numbered step at a time,
   each with its check, because ArmorPaint has no documented command line or batch mode. Ask the
   new-or-worn and style cards first. Base layers first (material per part), then wear on edges,
   dirt in cavities, then decals and unique detail.
4. **Export** with the preset that matches the engine (generic PBR for Godot and glTF, Unreal or
   Unity packing presets for those engines) at the resolution from the asset plan or its card, 8-bit
   PNG. Files go to `art/textures/<asset>/`.
5. **Measure the maps.**
   `python skills/texture-painting/scripts/map_set_check.py art/textures/crate --name crate --set separate`
   (`--set orm` for packed ORM, `unity-urp` or `unity-hdrp` for Unity layouts). Fix every
   problem, re-export, run again.
6. **Touch-ups** (seam fixes, logo replacement, colour correction) in Krita or GIMP on the PNG;
   never edit normal maps by painting colour on them. Run step 5 again afterwards.
7. **Render on the model.** Link the maps in Blender and run
   `forjia blender run skills/blender-modeling/scripts/contact_sheet.py --blend MODEL.blend -- --out art/review/<asset>_painted.png --shading texture`;
   or import into the engine and `forjia engine capture`.
8. **Hand off** to `textures-to-engine` (compression, colour space), then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Hero character or weapon texture set | 2048² (4096² only at aa/aaa for close-ups) | common practice |
| Prop texture set | 1024² | common practice |
| Export format | PNG 8-bit for colour, roughness, metal, AO; 16-bit PNG or EXR for height | ArmorPaint exports 8-bit PNG/JPEG and 16/32-bit EXR |
| Normal map convention | OpenGL (Y+) on export; `textures-to-engine` flips for Unreal | Blender, Godot, Unity use Y+ |
| Wear | On convex edges (curvature), 1–5 cm wide at character scale | common practice |
| Dirt | In cavities (AO) and on upward faces | common practice |
| Base colour limits | 30–50 to 240 sRGB for non-metals | Adobe PBR Guide |
| Neural (AI) nodes | Only with ≥ 6 GB VRAM | ArmorPaint 1.0 recommendation |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No painting: flat colours per material slot or one tileable material. |
| indie | ArmorPaint for the hero assets; materials-procedural for the rest; maps checked. |
| aa | Smart material library shared across assets; layered sources kept (`.arm` project files) under Git LFS; every set checked and rendered; art review. |
| aaa | Painting standards per asset class, texel density and wear scale rules, versioned source projects, per-platform export presets, second reviewer and calibrated lighting scene. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Maps complete and consistent | `map_set_check.py DIR --name ASSET --set SET` | exit 0 |
| Texture files valid | `forjia review texture DIR` | exit 0 |
| On the model | contact sheet or `forjia engine capture` | PNG described; no visible seams, correct colours, wear where expected |
| Within budget | `forjia budget` | no texture memory problem |

## Gotchas

- **Seams visible on the model** → painting across UV islands without padding, or texture
  dilation off → raise the export padding/dilation; check the bake padding (`blender-uv-bake`).
- **Base colour too dark in the engine** → AO baked into base colour and also applied by the
  engine → keep AO in its own channel; `map_set_check.py` flags extreme values.
- **Metal looks like plastic** → metallic painted as grey 0.5 → use 0 or 1; the check flags
  more than 10 % mid values.
- **Normal map check fails with a colourful average** → exported the base colour as normal, or a
  height map → re-export with the right preset.
- **Exported sizes differ** → per-layer resolution changes → set the project texture resolution
  once before painting; the check flags mixed sizes.
- **ArmorPaint slows down or crashes** → texture resolution or layer count too high for the
  GPU → paint at 2048² and export at the same size; reduce layers; neural nodes need ≥ 6 GB VRAM.
- **Open question "how should it look?"** → a non-expert stalls → ask the new-or-worn card with
  concrete options and a quick render, plus "Other".
- **Agent promises automatic painting** → there is no batch interface → guide the user step by
  step and verify each export with the script.

## Explain to the user

"I'll guide you through painting the model in ArmorPaint, a free and open-source 3D painting
app, one step at a time. After each export I measure the images to make sure they are complete
and physically sensible, then show you the model with its new textures."

## Resources

- [ArmorPaint steps](references/armorpaint-steps.md): read at steps 3–4; numbered steps with
  checks for import, layers, masks, export presets.
- [tool choice](references/tool-choice.md): read at step 2 and for touch-ups (ArmorPaint, Blender
  Texture Paint, Krita, GIMP).
- `scripts/map_set_check.py`: step 5; `--set`, `--name`, `--max-decode`, `--json`.

## Related skills

- `blender-uv-bake`: UVs and bakes this skill paints on.
- `materials-procedural`: tileable base materials to start layers from.
- `art-2d`: Krita and GIMP batch work for 2D art.
- `textures-to-engine`: packing, compression and colour spaces.
- `character-design`, `character-modeling`: the look and the mesh.
- `decision-cards`: how every question here is asked.

## Sources

- ArmorPaint 1.0 (zlib licence, $19 binaries, 8-bit PNG/JPEG and 16/32-bit EXR export, OBJ/GLB
  mesh export, Unreal and Unity packing presets, JSON presets, 6 GB VRAM for neural nodes):
  https://digitalproduction.com/2026/09/12/armorpaint-1-0-swaps-haxe-for-c/
- ArmorPaint 1.0 release coverage (neural nodes run locally; Direct3D 12, Vulkan, Metal, WebGPU):
  https://80.lv/articles/open-source-substance-3d-painter-alternative-armorpaint-1-0-released
- ArmorPaint 1.0 announcement: https://www.cgchannel.com/2026/09/armorpaint-1-0-is-out-after-eight-years-in-early-access/ (not fetched: the site blocks automated reading)
- ArmorPaint site: https://armorpaint.org
- Adobe PBR Guide (value ranges): https://www.adobe.com/learn/substance-3d-designer/web/the-pbr-guide-part-2
- Last verified: 2026-12. ArmorPaint menu names in the steps are from the manual and earlier
  versions; confirm on screen and adapt the step if a label differs.
