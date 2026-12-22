---
name: art-style-profiles
description: >
  Specialises the whole art pipeline for one of 18 art style families (pixel art, 8 and 16-bit,
  HD-2D, vector, illustrated, low poly, cartoon, toon, anime 3D, hand-painted, painterly,
  papercraft, silhouette, noir, voxel, retro 3D, stylised realism, realistic) and gives each a
  quality target with pillars to score. Rules per stage, device budgets, engines and capture
  checks. Use for "pixel art game", "low poly", "cel shaded", "anime look", "AAA", or any asset
  or scene that must match the style. Not for the game's palette and tone (use game-soul)
  or effect recipes per renderer (use game-visuals).
---

# Art style profiles

Turns the kickoff's look into one style family (`style_family` in the brief and `game.yaml`) and
gives every art task the same concrete rules for it: how to model, texture, shade, light,
animate, lay out UI and post-process, what each asset may cost on each device, which engine
fits, and which checks a capture must pass. Each family also has a target: what a top
production in that style shows, in six pillars a reviewer scores from 0 to 4, so every task
aims at the best of the style and every review says how far it is. The style bible
(`game-soul`) says what this game's look means; the profile says how that family is built well.

## When to use

- The kickoff's look card, to turn the chosen style into a family and check it suits 2D/3D, the
  engine and the device.
- The art direction task, before the style test render: start `docs/art-direction.md` from the
  profile.
- Any art, lighting, UI, VFX or animation task: read the profile before making a choice.
- "It doesn't look like pixel art", "it looks washed out", "the outlines flicker", "it doesn't
  look realistic".

**Not this skill:** the game's own palette, tone and cohesion rules (`game-soul`), effect recipes
and renderer features (`game-visuals`), drawing sprites (`art-2d`), 3D modelling steps
(`blender-modeling`, `character-modeling`), shader code (`shader-programming`, `godot-shaders`).

## Inputs

1. `.forjia/brief.json` or `game.yaml`: `style_family`, `art_style` (the person's words),
   `dims`, `engine`, `scope`, `platform.profiles` (devices).
2. `docs/style-bible.md` (`game-soul`): palette, references from outside games, neighbours the
   game must not be mistaken for.
3. `.forjia/decisions.json`: choices already made.
4. The profile: `python scripts/style_profile.py show FAMILY --device pc|mobile --engine ENGINE
   --dims DIMS`.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these after the kickoff: the family
comes from the brief, any other choice takes the recommended option and is recorded with
`"auto": true`, and a review that waits on the person goes to a fresh reviewer agent.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which style family is closest? | the family that matches their words, with one trait sentence / the next closest family / a mix: name the base family and the one trait taken from another | *Always*, at the kickoff look card (`gamedev-start`), when the person's words do not name a family |
| Do you have captures of the look you want? | yes: put three to eight in `docs/style-references/` and the target follows them / no: aim at the family's default target, written from its typical traits | At the kickoff look card, after the family is picked; in a one-shot run, use the folder when it holds images |
| Free pixel art or a real console's limits? | free pixel art (`pixel-art`) / faithful 8 or 16-bit (`retro-console`) with one machine profile | When the person says "retro", "8-bit", "16-bit" or "like the old consoles" in 2D |
| Realistic at this size is more than the run can finish: how to spend the effort? | the full realistic look in one or a few small, dense spaces (recommended) / the whole size with baked light and simpler materials, still realistic / another style, only if you prefer it | At step 2, when the family is `realistic` and the scope is jam or indie, or the player's device is weak; never because of the engine |
| A profile rule fights the bible: which wins? | the bible's rule for this game, written into the art direction with the reason / the profile's default | At step 3, when the style bible asks for something the profile advises against |

## Workflow

1. **Pick the family.** Map the person's look words to one family with
   `python scripts/style_profile.py list`; write it as `style_family` next to their words in
   `art_style`. A mix keeps one base family; traits from a second are named in the art direction.
2. **Check the fit.** `python scripts/style_profile.py brief .forjia/brief.json`. Fix problems
   (a family that does not suit `dims`). A note says how to reach the look in an engine where it
   takes extra work: copy it into the art direction and build that. The look is the same goal in
   every engine ([the look in every engine](references/engine-fidelity.md)).
   `gamedev-start` passes `--style FAMILY` to `recommend_engine.py`, which
   uses it only to suggest a first engine when the person has none; it never lowers the look.
3. **Write the art direction from the profile.** Read the family's section in the reference
   below and `show` its budgets for every device in the brief. Copy into `docs/art-direction.md`
   one rule per stage (modelling, textures, shaders, lighting, animation, UI, post-processing)
   and the budgets, then adjust each to the bible and record every change with its reason.
   `show` also lists the family's shader skills (`shaders`, plus the engine's own with
   `--engine`): name them in the shader rule so every shader task loads them.
   `show` also lists its `world` skills (terrain, foliage, LOD, streaming and runtime
   animation that carry the look); name them in the matching rule so those tasks keep the
   family's shapes, palette and motion.
   Add a section `## Style target` to the art direction: the six pillars of the family's
   target in [the style targets](references/style-targets.md), each with this game's own rule
   and the task that carries it, and the person's references from `docs/style-references/`
   described in words when there are any. When the brief sets `visual_target: aaa` (the person
   asked for a AAA look), the section is `## AAA target` with the eight pillars of
   [the AAA target](references/aaa-target.md) instead. The target stays the goal even when the
   run cannot reach it.
4. **Describe traits, never sources.** Write the look as traits ("saturated primaries, rounded
   shapes, big heads, every hazard readable in grayscale"), never as another game's characters,
   art, logos or names. Games the person named stay the bible's neighbours, which the screenshot
   test keeps the game apart from.
5. **Style test render.** Build one small scene with the player, one enemy or prop, the ground
   and the HUD, in the target engine, at the base resolution of each device. Capture it with
   `forjia engine capture --scene SCENE --camera CAMERA --out style-test.png`.
   Make it a place, not a row of models: land with levels, one landmark, air, dressing. Low poly,
   cartoon and toon follow [stylised scenes](references/stylized-scenes.md); voxel, papercraft, watercolour, hand-painted
   and anime add [material scenes](references/material-scenes.md); 2D styles follow step
   2 of `art-2d`. Look at the capture, fix its weakest thing and repeat before making the set.
6. **Check the capture.** `python scripts/style_profile.py check style-test.png --family FAMILY`
   (add `--region X,Y,W,H` to leave the HUD out of a pixel-grid test), then `lighting-and-mood`'s
   `value_report.py` and `game-soul`'s screenshot test. Fix the cause the script names. Then
   run `forjia review visual style-test.png --target T` (T is `visual_target` when set, else
   the family; add `--references docs/style-references` when it holds images) and score it
   (`visual-review`); record the percent in the art direction as the starting point.
7. **Hand the profile to every art task.** Characters, environment, VFX, HUD and animation tasks
   read `docs/art-direction.md` and re-run step 6 on their own captures.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Family when the person says "you decide" | 2D: illustrated 2D or pixel art; 3D: low poly or cartoon; whichever the bible's references suggest | common practice: cheapest families to make well |
| Budgets per family and device | `assets/profiles.json`, shown by `style_profile.py show` | common practice |
| Pixel art grid | every colour edge on one whole-number grid, scale 2 to 12, 90 % of edges | this skill's check, common practice |
| Pixel art colours in a capture | 64 or fewer | common practice; palettes are 16 to 32 colours |
| Cartoon mean saturation | 0.35 or more (HSV) | this skill's starting point, common practice |
| Value spread (5th to 95th percentile luma) | 60 to 90 by family | this skill's starting points, common practice |
| Toon light bands | 2 or 3 | common practice |
| Realistic texel density, close assets | 10.24 px/cm on PC, 5.12 on phones | common practice |
| Engine for realistic 3D, aa or aaa, when the person has none in mind, dedicated GPU and 32 GB RAM | Unreal Engine; in any other engine the same target with that engine's best techniques | Epic's hardware recommendation; `recommend_engine.py --style realistic` |
| Visual target when the person says "AAA", "triple A" or "like a big-studio game" | `visual_target: aaa` with `style_family: realistic`: the eight pillars of `references/aaa-target.md` | the person's six reference captures; this skill |
| Visual target otherwise | the family's own target, six pillars in `references/style-targets.md` | typical traits of each style; this skill |
| Person's reference captures | `docs/style-references/`, three to eight images; their measured band replaces the default caps with a 15 % margin | this skill |
| "Retro" or "8-bit" in 2D with no limits named | `pixel-art`; `retro-console` only when the person wants a real console's limits | common practice: the limits cost time |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Family picked, one rule per stage, one style test capture checked and scored against the target. |
| indie | Full art direction from the profile, budgets per device, every key capture checked by the script. |
| aa | As indie, plus a look-development scene kept in the project and re-captured after every art task. |
| aaa | As aa, plus per-device quality presets tested on the weakest target and an art reviewer agent on every asset batch. |

## Review gate

- **Fit:** `python scripts/style_profile.py brief .forjia/brief.json` exits 0.
- **Style test:** `python scripts/style_profile.py check CAPTURE.png --family FAMILY` exits 0 on
  the style test render and on one capture per level. Pass: `problems` is empty.
- **Engine techniques:** the art direction names the technique for each thing the look needs in the
  game's engine, and no line lowers the look or proposes another engine because of it.
- **Art direction:** `docs/art-direction.md` holds a rule for each stage and the budgets for each
  device in the brief; a reviewer agent compares it with the profile and lists every change with
  its reason.
- **Not a look-alike:** `game-soul`'s screenshot test passes.
- **Style target:** `docs/art-direction.md` has a `## Style target` section (`## AAA target`
  with `visual_target: aaa`) with a rule per pillar, and `forjia review visual-verdict` exits 0
  on the style test scored with `--target`, with the percent reached written down.

## Gotchas

- Blurry or shimmering pixel art → linear filtering, mipmaps, non-integer scale or a camera
  between pixels → nearest filter, integer scale, pixel snapping (`art-2d`).
- Cartoon colours look grey on screen → a filmic tonemapper or fog desaturates them → compare the
  capture with the palette swatch; choose a gentler curve or lower exposure.
- Toon outlines flicker or vanish in the distance → width in world units or TAA smearing →
  outline width in screen pixels; MSAA or FXAA.
- Low poly looks cheap instead of designed → detail spread evenly, random colours → spend
  triangles on silhouettes, colour from one palette atlas.
- Hand-painted assets look lit twice → painted light plus strong real-time light → unlit or soft
  wrap lighting and one light direction for painting and scene.
- "Realistic" from one person means "detailed and serious" → building toward a AAA open world
  stalls → confirm with the realistic card; build one dense space first.
- A style named after another game → copied characters or logos → write traits only (step 4).
- AAA asked, a clean empty scene delivered → the model aims at "tidy" instead of the target →
  follow the eight pillars: dress three depth layers, wear on every material, fog and shafts,
  layered plants, a lit sky, particles; score it and report the gap instead of calling it done.
- The look softened because "this engine is not made for it" → the person gets another game than the
  one asked for → keep the target and take the engine's best technique, its add-ons, a custom shader
  or baked light (`references/engine-fidelity.md`); say what is missing.
- The target quietly lowered to what was reached → the next tasks aim lower → the target
  text never changes; only the measured percent does.
- A style "done" because it is tidy → pixel art with mixels, toon with noisy faces, noir with
  colour leaking → score the family's pillars, which judge its own idea of quality.
- The person's references are another game's screenshots → the run copies their characters or
  HUD → describe them as traits in the art direction and score traits only.
- "Retro" read as free pixel art when the person wanted a real console → the limits arrive too
  late → ask the free or faithful card at the look card.
- Mixed families across assets (a realistic rock in a low-poly world) → the game looks
  assembled → every asset from `free-assets` is restyled or rejected against the profile.

## Explain to the user

"I picked the style family that matches what you described and set one set of rules for it:
how models, textures, light, animation and menus are made, and how much each may cost on your
devices. A check on screenshots makes sure the whole game keeps that look; it describes the look
in its own words and never copies another game's characters or art."

## Resources

- `assets/profiles.json`: budgets, engine fit, capture checks and shader skills per family;
  edit only with a source or "common practice".
- `scripts/style_profile.py`: `list`, `show`, `brief`, `check`; run at steps 1, 2 and 6.
- `references/2d-styles.md`: read for pixel art, illustrated 2D, vector and flat, and faithful
  8 and 16-bit console (with the machine profiles).
- `references/stylized-3d.md`: read for low poly, cartoon, toon, hand-painted, anime 3D and
  painterly 3D.
- `references/stylized-scenes.md`: read at step 5 for low poly, cartoon and toon: what turns models
  into a finished frame, with the three.js kit and two worked scenes in `assets/threejs/`.
- `references/material-scenes.md`: read at step 5 for voxel, papercraft, watercolour, hand-painted and
  anime: what makes each material believable, with a kit and a worked scene for each.
- `references/graphic-and-hybrid.md`: read for HD-2D, silhouette, papercraft and noir.
- `references/voxel-and-retro.md`: read for voxel and retro 3D.
- `references/realistic.md`: read for realistic and stylised realism, including what a run can
  reach and the engine.
- `references/engine-fidelity.md`: read at step 2 and before every light, material or post task:
  the technique for each part of the look in Unreal, Unity, Godot, three.js and O3DE, and what to
  do when the engine or the device has none.
- `references/style-targets.md`: read at step 3 and before every scored review: each family's
  target, six pillars with what a 2 and a 4 look like, the caps, and how the person's own
  references replace the defaults.
- `references/aaa-target.md`: read when the brief sets `visual_target: aaa` or the person asks
  for a AAA look: six reference scenes in words, eight pillars with rules, scoring.

## Related skills

- `game-soul`: the style bible, palette and the screenshot test against look-alikes.
- `visual-review`: scores captures against the family's target (`--target FAMILY`) or the AAA
  target (`--target aaa`).
- `gamedev-start`: the look card and engine recommendation that use the family.
- `art-2d`, `blender-modeling`, `character-modeling`, `texture-painting`,
  `materials-procedural`: make the assets the profile describes.
- `lighting-and-mood`, `game-visuals`: lighting and renderer features for the family.
- `toon-shading`, `water-shaders`, `raymarching-sdf`, `compute-shaders`, `gpu-profiling`: the
  shader skills a family's `shaders` list names; `godot-shaders`, `unity-shaders`,
  `unreal-materials`, `threejs-tsl` for the engine.
- `color-theory`, `color-grading-and-post`: the palette, colour script and post stack within the
  family's rules.
- `animation`, `vfx`, `ui-art-direction`: their stages of the profile.
- `terrain-systems`, `vegetation-foliage`, `lod-hlod`, `open-world-streaming`,
  `procedural-animation`, `inverse-kinematics`, `motion-matching`, `ragdoll-physics`: the
  skills a family's `world` list names.
- `performance-budgets`, `platform-profile`: frame-time budgets and device rules.
- `decision-cards`: how every question here is asked.

## Sources

- Epic Games, hardware and software specifications for Unreal Engine (32 GB RAM, 8 GB VRAM
  recommendation): https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine
- Godot documentation, multiple resolutions (stretch mode and integer scaling):
  https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html
- Godot documentation, BaseMaterial3D (toon diffuse and specular, per-vertex shading):
  https://docs.godotengine.org/en/stable/classes/class_basematerial3d.html
- three.js documentation, MeshToonMaterial: https://threejs.org/docs/#api/en/materials/MeshToonMaterial
- Frank Thomas and Ollie Johnston, *The Illusion of Life* (1981): the twelve principles of
  animation used by the cartoon profile.
- Console resolutions, palettes and sprite limits: NESdev wiki, PPU
  (https://www.nesdev.org/wiki/PPU), and Wikipedia, "List of video game console palettes"
  (https://en.wikipedia.org/wiki/List_of_video_game_console_palettes), "Game Boy", "Sega
  Genesis" and "Super Nintendo Entertainment System" technical specifications.
- Budgets, thresholds and band counts are common practice unless named above.
- Last verified: 2026-12-19.
