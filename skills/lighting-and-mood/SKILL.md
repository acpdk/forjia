---
name: lighting-and-mood
description: >
  Lights game scenes for mood and readability: key, fill and rim roles, key-to-fill ratios,
  colour temperature for mood, light that guides the player's eye to goals and paths, the baked
  versus real-time choice by platform and scope, and exposure and tonemapping. Checks captures
  for clipped highlights, crushed shadows and whether the goal stands out. Use for "make it
  moody", "too dark", "players can't see where to go", time of day or lighting a level. Not for
  effect recipes such as rain or GI techniques per renderer (use game-visuals) or shader code (use
  shader-programming).
---

# Lighting and mood

Delivers a lighting brief per scene (`assets/lighting-brief.md`) and captures that pass a value
check: the mood reads, nothing important is lost to black or white, and the brightest, most
contrasted spot is where the player should look. Engine-specific techniques (GI, reflections,
volumetrics per renderer) are handed to `game-visuals` and the engine skill.

## When to use

- Lighting a new level or scene; setting time of day or weather mood.
- "It's too dark", "everything looks flat", "players can't find the exit".
- Choosing baked, real-time or mixed lighting for a platform.
- Setting exposure and tonemapping for the project.

**Not this skill:** effect recipes and renderer features (`game-visuals`), shader code
(`shader-programming`), level layout (`level-design`), particle effects (`vfx`), engine light
APIs (engine skills).

## Inputs

1. `game.yaml`: `dims`, `art_style`, `targets` (platform limits), `scope`, engine and version.
2. The level layout and its goals (from `level-design`): where the player must go, what they must
   see.
3. The scene's story beat and mood words (story bible, shot list).
4. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that
   are still open, plus one reference image or game. Decide techniques yourself.
5. The style family's profile for this stage: `docs/art-direction.md`, or `python
   <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before
   it exists (`art-style-profiles`). Follow its rules and budgets; record any change with its
   reason.
6. The brief's `visual_target`. When it is `aaa`, the person asked for a AAA look: read the
   AAA target in `art-style-profiles` (`aaa-target.md` reference, pillars 3, 5 and 7) and
   light every scene toward it, even when the run cannot reach it. Otherwise read the style
   family's target (`style-targets.md` reference) and light toward its light, atmosphere and
   contrast pillars (for example `atmosphere` in low poly, `contrast` and `light` in noir).

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What mood should this place have? | Calm and friendly: soft shadows, gentle contrast / Dramatic: strong light and shadow / Dark noir or horror: deep shadows, small pools of light | *Always*, before step 1; ask for one reference image or game, and show a grayscale test capture when cheap |
| What colour feeling? | Warm light with cool shadows (cosy, nostalgic) / Cool light (cold, night, clinical) / Neutral daylight | Before step 5 |
| Should the light change while playing? | Fixed light, mostly baked (best performance) / Day and night or moving lights (more alive, costs performance and testing) | *Always*, before step 2, when the design does not say |
| How should the light lead the player? | Brightest light on the goal / A colour accent used only for goals / Pools of light along the path | Before step 6 |

## Workflow

1. **Write the brief** from `assets/lighting-brief.md` with the mood card's answer: mood, time of
   day, key source and direction, key-to-fill ratio, colour temperature, where the eye must go.
2. **Choose the lighting model** from the changing-light card and the table in
   `references/lighting-recipes.md`: baked for static scenes on low-end targets, real-time for
   dynamic time of day or destructible scenes, mixed (baked indirect plus real-time key) as the
   usual default on desktop and console.
3. **Light in value first.** Set the key (the motivated main source: sun, window, lamp), then fill
   to set the contrast ratio, then rim or back light to separate characters and the path from the
   background. Check in grayscale before adding colour.
4. **Set the ratio for the mood card's answer**: low key-to-fill contrast for calm and friendly
   scenes, high for drama and horror (values in Defaults).
5. **Colour temperature**: ask the colour-feeling card; warm key with cool fill for comfort and
   nostalgia, cool key for cold, clinical or night scenes; keep one dominant temperature and one
   accent.
6. **Guide the eye**: ask the lead-the-player card; the goal gets the brightest or most contrasted
   light in view, a colour accent the rest of the scene does not use, or a pool of light along the
   path. Dark areas mean "not here" or "danger". Coordinate with `level-design` landmarks.
7. **Exposure and tonemapping**: pick one tonemapper for the project (the engine's filmic or ACES
   option is the usual default) and calibrate exposure so a mid-grey surface in the key light sits
   near the middle of the range; clamp auto-exposure so dark rooms stay dark.
8. **AAA target** (brief `visual_target: aaa`): volumetric fog on in every outdoor scene, with
   height fog thicker in low ground; light shafts where the key passes through gaps (trees,
   windows, broken clouds); aerial perspective so the farthest layer has at most half the
   contrast of the nearest and takes the sky's colour; warm practicals (fires, lamps, low sun)
   against cool ambient; real-time or baked GI with ambient occlusion and contact shadows; the
   sky's sun, colour and cloud cover drive key, fill and fog (one time of day, one weather).
   Wet scenes: lower roughness and darker base colour on wet ground, stable reflections. All
   values common practice.
9. **Capture** each key view: `forjia engine capture --scene SCENE --camera CAMERA --out
   view.png`.
10. **Check values**: `python scripts/value_report.py view.png --out view-gray.png --focus
   X,Y,W,H --min-focus-delta 20`, with the focus region on the goal. Show the grayscale image to
   the user.
11. **Profile** on the weakest target; hand performance fixes to `performance-budgets` and
    the engine skill.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Light roles | Key, fill, rim/back | Three-point lighting, common practice from film and photography |
| Key-to-fill ratio | ≈ 2:1 calm/friendly, ≈ 4:1 dramatic, ≈ 8:1 or more noir/horror | Common practice (photography) |
| Colour temperature | Candle ≈ 1,900 K, tungsten ≈ 3,200 K, daylight ≈ 5,600 K, overcast/shade above 6,500 K | Common practice (photography); use as relative guides in engine units |
| Dominant palette | One dominant temperature, one accent reserved for goals or danger | Common practice |
| Lighting model | Mixed on desktop/console; baked on mobile and web for static scenes; real-time when time of day or geometry changes | Common practice; confirm with the engine skill |
| Tonemapping | Engine's filmic/ACES-style tonemapper, one for the whole project | Common practice |
| Clipped highlights | ≤ 2 % of pixels at 253+ in a gameplay capture | `value_report.py` default, common practice |
| Crushed shadows | ≤ 5 % of pixels at 2 or below | `value_report.py` default, common practice |
| Goal contrast | Focus region differs from the rest by ≥ 20 values (of 255) | Starting point for `--min-focus-delta`, common practice; tune per art style |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One key light plus ambient; goal lit brighter; one capture checked. |
| indie | Lighting brief per level, captures of key views checked by the script, a brightness/gamma option for players. |
| aa | Lighting artist pass per level, time-of-day presets, baked/mixed pipeline, performance budget per target, art review of captures. |
| aaa | Lighting guidelines document, per-platform profiles, automated capture-and-check in CI for key views, HDR output calibration. With `visual_target: aaa`, step 8 on every scene and its key views scored with `forjia review visual --target aaa` (`visual-review`). |

## Review gate

- **Value check** (always for key views): `python scripts/value_report.py CAPTURE.png --out
  CAPTURE-gray.png [--focus X,Y,W,H --min-focus-delta 20] [--json]`. Pass: exit 0; clipped and
  crushed shares under the limits and, when a goal is set, the goal region stands out.
- **Grayscale review** (indie and up): show the grayscale images to the user; they point at where
  they would go. Pass: they point at the goal.
- **Target profile** (aa and up): frame time on the weakest target within the budget set by
  `performance-budgets`.

## Gotchas

- Every light the same brightness → flat scene, no direction → set one clear key and a lower fill.
- Darkness as mood → players cannot see → keep the path and threats readable; mood through colour
  and contrast, not by removing light.
- Auto-exposure brightens dark rooms → horror loses tension, and the brightest spot moves → clamp
  exposure range.
- Goal lit like everything else → players get lost → brightest or most contrasted spot on the goal
  and a reserved accent colour.
- Pure black shadows with no fill → detail lost, clipping in the report → add fill or ambient.
- Baked lighting with moving lights → stale shadows → use mixed or real-time for dynamic lights.
- "What mood do you want?" asked openly → a non-expert stalls → ask the mood card with concrete
  options and a reference, plus "Other".
- Different tonemappers per level → inconsistent look → one tonemapper for the project.
- AAA asked, scene lit like a clean test room → no fog, no shafts, the far layer as sharp as
  the near → step 8: volumetric and height fog, aerial perspective, warm practicals against
  cool ambient; the AAA score on atmosphere says how far it still is.

## Explain to the user

"I lit each scene so it feels the way you described and so your eye goes where the player needs
to go: the goal gets the strongest light and a colour nothing else uses. A check on screenshots
confirmed nothing important is lost in pure black or pure white."

## Resources

- `assets/lighting-brief.md`: one per scene or level.
- `scripts/value_report.py`: run on every key capture; `--out` writes the grayscale image.
- `references/lighting-recipes.md`: read when choosing a lighting model per platform, building
  mood presets (dawn, noon, dusk, night, interior, horror) or calibrating exposure.

## Related skills

- `level-design`: layout, landmarks and the path light must support.
- `game-visuals`: renderer features, GI, reflections, weather looks.
- `character-design`: rim light and value gradient on characters.
- `cinematics-and-camera`: lighting per shot.
- `vfx`: emissive effects that interact with exposure.
- `shader-programming`: custom lighting models.
- `toon-shading`: banded light and outlines for toon and cartoon families.
- `color-theory`: the palette and colour script the light temperatures carry.
- `color-grading-and-post`: the grade and post stack applied after lighting.
- `cinematography`: exposure, lenses and depth of field per shot.
- `decision-cards`: how every question here is asked.

## Sources

- Three-point lighting, key-to-fill ratios and colour temperatures are common practice in film and
  photography, not game-specific published figures.
- Value thresholds are this skill's starting points (common practice).
- Last verified: 2026-12-17.
