---
name: color-grading-and-post
description: >
  Grades the final image and owns the post-processing stack: one tonemapper for the project,
  grades per scene that follow the colour script, LUT authoring with a neutral strip or .cube
  file, bloom, vignette, film grain, chromatic aberration, depth of field and motion blur with
  player toggles, and per-platform quality. Records the stack in a JSON file a script checks. Use
  for "make it look cinematic", colour grading, LUTs, "too much bloom", film look or post
  effects. Not for light placement (use lighting-and-mood) or picking the palette (use
  color-theory).
---

# Colour grading and post-processing

Delivers a post stack file (`assets/post-stack.json`) that passes `scripts/post_stack_check.py`,
a graded LUT per scene or act that follows the colour script, and engine post settings that
match the file. The grade unifies the look and carries the story's mood shifts; post effects stay
subtle, readable and optional where they can hurt players.

## When to use

- Giving the game a finished, cinematic or stylised look in the final image.
- Authoring LUTs, or a grade per act, area or time of day.
- Tuning bloom, vignette, grain, chromatic aberration, lens flares, depth of field and motion
  blur.
- "Too much bloom", "washed out", "everything looks orange and teal", "different levels don't
  match".

**Not this skill:** light placement, ratios and exposure calibration (`lighting-and-mood`), the
palette and colour script (`color-theory`), lens and focus choices (`cinematography`), shader
code for custom effects (`shader-programming`), renderer features such as GI (`game-visuals`).

## Inputs

1. `game.yaml`: engine and version, `targets`, `art_style` (and `style_family`), `scope`.
2. The colour script and palettes (`color-theory`) and the lighting briefs (`lighting-and-mood`).
3. Key captures of each scene, lit and before grading.
4. The brief's `visual_target`: when `aaa`, the AAA target in `art-style-profiles`
   (`aaa-target.md` reference) sets the post goals below (Workflow step 6). Otherwise the style
   family's target (`style-targets.md` reference) does: keep its colour, palette, accent and
   grain pillars (saturation in cartoon, one accent in noir, no smoothing in pixel art).
5. `.forjia/decisions.json`. Ask only the open cards below; choose the tonemapper, LUT size and
   effect strengths yourself.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option. Show the same capture graded per option when cheap.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief, the style bible or the colour script implies, else the recommended one, and record it
with `"auto": true`. Any look at graded captures that waits on the person goes to a fresh reviewer
agent instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What final look? | Natural: true to the palette, gentle contrast / Filmic: richer contrast, tinted shadows and highlights / Stylised: strong tint or a reduced palette that defines the game | *Always*, before step 2 |
| How much lens character? | Subtle: light bloom and vignette only / Cinematic: plus grain and lens effects, all switchable / Clean: no lens effects | Before step 6 |
| Should the grade change with the story? | Yes, per act or area as in the colour script / One grade for the whole game | Before step 4, when the colour script has several rows |

## Workflow

1. **Capture neutral**: key views lit (`lighting-and-mood`), with post effects off and the
   project tonemapper on.
2. **Choose one tonemapper** for the project (the engine's filmic or ACES-style option is the
   usual default) and record it in `post-stack.json`. The grade changes per scene; the
   tonemapper never does.
3. **Base grade** with the look card: white balance, contrast, then shadows / midtones /
   highlights tint (lift, gamma, gain). Keep skin and the accent colour believable; check the
   palette still passes (`color-theory`).
4. **Grades per scene** from the story card and the colour script: each grade gets a mood line in
   the stack file. Shift at story turns; neighbouring areas differ by intention, not by accident.
5. **Author LUTs**: `python scripts/neutral_lut.py neutral.png --size 32` (or `--size 16` for
   Unreal's 256 × 16 strip, or `neutral.cube --size 33` for .cube tools). Paste the strip into a
   capture, grade the whole image in an image editor, crop the strip back out, and check it with
   `python scripts/neutral_lut.py --verify graded.png`. Import as the engine's LUT
   (`references/post-recipes.md`).
6. **Add post effects** with the lens-character card, in this order of value: bloom (subtle,
   from true highlights only), vignette (light), then grain, chromatic aberration and lens
   flares only if the look card asks for them. Depth of field and motion blur follow the lens
   plan (`cinematography`).
   With `visual_target: aaa`, the stack aims at the target's realistic frame: filmic
   tonemapping, temporal anti-aliasing or upscaling (TSR, DLSS, FSR) so fine detail and
   foliage do not shimmer, ambient occlusion, screen-space plus probe or ray-traced
   reflections, volumetric fog, bloom only from true highlights, a light vignette, a grade with
   cool shadows and warm highlights held back by the scene's own palette, and lens drops,
   frost or dirt as switchable options. Distance desaturates toward the sky's colour (aerial
   perspective) instead of a flat fog tint. All common practice.
7. **Give toggles**: motion blur, depth of field, chromatic aberration, film grain, lens
   distortion, screen flashes and strong vignette each get a player option
   (`settings-and-options`, `accessibility`). Record `player_toggle` in the stack file.
8. **Check the stack**: `python scripts/post_stack_check.py post-stack.json`.
9. **Capture graded views** and rerun the value check (`lighting-and-mood`'s
   `value_report.py`) and the composition check: grading must not clip highlights, crush the
   path or move the focal point.
10. **Per-platform quality**: lower-cost bloom, depth of field and motion blur on weak targets;
    profile with `performance-budgets`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Tonemapper | One for the project: the engine's filmic or ACES-style option | Common practice |
| LUT size | 32 per axis (Unity HDRP recommends 32 for real time); 16 for Unreal's 256 × 16 strip | Unity HDRP "LUT authoring" docs; Unreal "Using Lookup Tables for Color Grading" docs |
| Unreal LUT import | Texture Group "ColorLookupTable", no mipmaps | Unreal "Using Lookup Tables for Color Grading" docs |
| Bloom | Subtle; only from values above the white point | Common practice |
| Vignette | Light (below 0.25 normalised needs no toggle); strong vignette gets one | `post_stack_check.py` default, common practice |
| Effects with player toggles | Motion blur, depth of field, chromatic aberration, film grain, lens distortion, flashes, strong vignette | Common practice, matching `accessibility` |
| Order of work | Light, then palette check, then grade, then effects | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Tonemapper set, one base grade, light bloom; stack file checked. |
| indie | Grade per act from the colour script, LUTs authored with the neutral strip, toggles for every risky effect, checks rerun after grading. |
| aa | Grade per area and time of day, per-platform post quality, photo-mode grade presets, art review of every graded key view. |
| aaa | Colourist pass with HDR and SDR grades, calibrated reference displays, per-platform certification of HDR output, automated graded captures in CI. With `visual_target: aaa`, the step 6 stack and graded key views scored with `forjia review visual --target aaa` (`visual-review`). |

## Review gate

- **Stack check** (always): `python scripts/post_stack_check.py post-stack.json --json`. Pass:
  exit 0.
- **LUT read back** (when LUTs are used): `python scripts/neutral_lut.py --verify graded.png`.
  Pass: exit 0 and the mean shift matches the intended tint.
- **Post-grade captures** (indie and up): `value_report.py` and `focal_check.py` pass on the
  graded key views.
- **Toggles** (indie and up): a capture with every toggleable effect off still reads; the
  settings menu shows each toggle.

## Gotchas

- Grading to fix bad lighting → muddy, noisy image → fix the light first; the grade is the last
  coat.
- Different tonemappers per level → levels never match → one tonemapper, different grades.
- Bloom on everything → hazy, washed-out frame → raise the bloom threshold; bloom only true
  highlights.
- Heavy teal-and-orange or crushed blacks by default → generic "cinematic" look → start from the
  colour script's emotion.
- LUT graded on a strip that was resized or compressed → banding and wrong colours → keep the
  strip at native size, lossless PNG, no colour management changes.
- AAA asked, post used to hide an empty scene → heavy grade, bloom and grain over a bare
  frame → post adds the last 10 %; fill detail, fog and vegetation first, then grade (the AAA
  score shows which pillar is short).
- Chromatic aberration and grain on UI → blurry text → apply post before UI, or exclude UI.
- Motion blur with no toggle → motion sickness complaints → toggles in the stack file, checked by
  the script.

## Explain to the user

"I gave the final image one consistent look and a grade per part of the story, so the colours
change with the mood. Effects like blur, grain and lens tints are gentle, and players can turn off
any that bother them. A check makes sure nothing became unreadable after grading."

## Resources

- `assets/post-stack.json`: the project's tonemapper, LUT, effects and per-scene grades.
- `scripts/post_stack_check.py`: run after every change to the stack.
- `scripts/neutral_lut.py`: writes a neutral LUT strip or .cube; `--verify` reads a graded strip.
- `references/post-recipes.md`: read when grading (lift, gamma, gain), importing LUTs per engine,
  or tuning a specific effect.

## Related skills

- `color-theory`: palettes and the colour script the grade follows.
- `lighting-and-mood`: exposure, tonemapping calibration and the value check.
- `cinematography`: depth of field and motion blur per shot.
- `composition-and-framing`: the focal check after grading.
- `settings-and-options` and `accessibility`: where the toggles live.
- `performance-budgets`: post cost per platform.
- `decision-cards`: how every question here is asked.

## Sources

- Unreal Engine, "Using Lookup Tables for Color Grading" (16³ LUT as a 256 × 16 texture, Color
  Lookup Table texture group, no mipmaps).
- Unity HDRP, "Authoring LUTs in Photoshop" (Grading LUT Size, 32 recommended, .cube import).
- Adobe Cube LUT Specification 1.0 (.cube format, red changes fastest).
- Lift / gamma / gain grading and post-effect restraint: common practice in colour grading.
- Last verified: 2026-12-18.
