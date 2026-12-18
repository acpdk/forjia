---
name: color-theory
description: >
  Builds a game's colour system the way an art director does: value structure before hue,
  harmony schemes, temperature, saturation as a hierarchy, a reserved accent for goals and danger,
  a colour script that maps palette and mood across acts and areas, and colour-blind safety.
  Checks a palette file and captures with a script. Use for "pick a palette", "colours clash",
  "everything looks muddy", "colour script", colour-blind players or a palette per level. Not
  for lights in a scene (use lighting-and-mood) or the final screen grade and LUTs (use
  color-grading-and-post).
---

# Colour theory

Delivers a palette file (`assets/palette.json`) that passes `scripts/palette_check.py`, a colour
script (`assets/color-script.md`) that gives every act or area its palette and emotional reason,
and captures whose accent colour stays rare. The palette is the one colour source the art,
lighting, VFX and UI skills read.

## When to use

- Choosing the game's palette, or a palette per area, faction or act.
- "The colours clash", "it looks muddy", "nothing stands out", "too saturated".
- Planning how colour changes over the story (a colour script).
- Checking that enemies, pickups and UI read for colour-blind players.

**Not this skill:** light placement, ratios and exposure (`lighting-and-mood`), the final grade,
LUTs and post effects (`color-grading-and-post`), UI colour tokens and contrast of text
(`ui-art-direction`), where the eye goes in a frame (`composition-and-framing`).

## Inputs

1. `game.yaml`: `art_style` (and `style_family` when present), `dims`, `targets`, `scope`.
2. `docs/style-bible.md` (from `game-soul`): core emotion, references from outside games, the
   Palette section if it exists. The palette made here fills or replaces that section.
3. The story structure (acts, areas, turning points) from `worldbuilding-and-story` or the level
   list, for the colour script.
4. `.forjia/decisions.json`: choices already made. Ask only the open cards below; choose hex
   values, harmony maths and checks yourself.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option. Show small swatches when the host can render them.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief, the style bible or the pillars imply, else the recommended one, and record it with
`"auto": true`. Any step that waits on the person (a look at swatches, a second opinion) goes to a
fresh reviewer agent instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the colours feel overall? | Restrained: mostly muted, one strong accent / Rich and saturated, like an illustrated book / Near monochrome with a single colour that matters | *Always*, before step 2 |
| Which colour scheme? | Analogous with one complementary accent / Complementary pair (warm against cool) / Triadic, playful and bright | Before step 3, when the feeling card does not imply one |
| Should colour change as the story moves? | Yes: each act or area has its own palette and the shift carries the story / Mostly one palette with small changes per area | Before step 6 for games with more than one area |
| What colour means "go here" or "danger"? | One reserved accent for goals, another for danger / One accent for both, shapes tell them apart | Before step 5 |

## Workflow

1. **Read the emotion** in the style bible and write it as two or three words (for example
   "lonely, stubborn hope"). Every colour decision below cites them.
2. **Fix the value structure first.** Choose three to five value bands (darkest shadow, dark,
   mid, light, highlight) in grayscale and assign what lives in each: background, terrain,
   characters, interactables, UI. Gameplay objects sit at least one band away from what they
   stand on. Colour comes after; a palette that fails in grayscale fails in colour.
3. **Choose hue families** with the scheme card (`references/color-harmony.md`): one dominant
   family for most of the frame, one secondary, one accent. A common split is about 60 / 30 / 10
   of the frame (common practice, the "60-30-10 rule" from interior design).
4. **Set temperature and saturation.** Warm against cool is the strongest contrast after value:
   keep light and shadow on opposite temperatures. Saturation is a hierarchy: the background is
   the least saturated, gameplay objects more, the accent the most. Never give the background the
   accent's saturation.
5. **Reserve the accent** from the accent card for goals, pickups or danger. Nothing decorative
   uses it. Pair each gameplay colour with a shape or value difference, so colour is never the
   only cue (`accessibility`).
6. **Write the colour script** in `assets/color-script.md`: one row per act or area with its
   palette, the emotion, the turning point it marks and a thumbnail or capture. Shifts happen at
   story turns, not at random level boundaries.
7. **Write the palette file** from `assets/palette.json`: every colour with a name, hex and role
   (background, base, gameplay, accent, ui-text). One file per area when the script changes
   palette.
8. **Check it**: `python scripts/palette_check.py palette.json`. It checks value range, value gap
   from backgrounds, hue difference between key colours, and the same under simulated
   protanopia, deuteranopia and tritanopia. Fix failures by moving value first, then hue.
9. **Check a capture** once the scene exists: `python scripts/palette_check.py palette.json
   --capture view.png --accent-share 10`. The accent should cover little of the frame; the
   dominant colours should match the script.
10. **Hand off**: lighting uses the temperatures (`lighting-and-mood`), the grade keeps the
    script's shifts (`color-grading-and-post`), UI takes the ui-text and accent colours
    (`ui-art-direction`), VFX keep gameplay effects in the gameplay band (`vfx`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Value bands | 3 for jam and pixel art, 5 for painted or 3D | Common practice (notan and value studies) |
| Dominant / secondary / accent | ≈ 60 / 30 / 10 % of the frame | Common practice (60-30-10 rule) |
| Palette value range | ≥ 60 L* between darkest and lightest | `palette_check.py` default, common practice |
| Key colour vs background | ≥ 20 L* apart | `palette_check.py` default, common practice (squint test) |
| Key colours apart | ΔE ≥ 20 normal vision, ≥ 10 under each simulated colour-vision deficiency | `palette_check.py` defaults, common practice; simulation after Machado et al. 2009 |
| Accents | At most 2 accent colours | Common practice |
| Accent share in a capture | ≤ 10 % of pixels | Common practice |
| Pixel art palette size | 8 to 32 colours | Common practice; restricted palettes such as PICO-8's 16 show the range |
| Colour-blindness to design for | Red-green first (deuteranopia, protanopia), then tritanopia | Red-green deficiency affects about 8 % of men of Northern European descent (NEI) |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One palette file that passes the check; one accent for goals. |
| indie | Palette per area, colour script per act, capture check on key views, colour-blind pass. |
| aa | Colour script with thumbnails for every level, palette per faction and biome, art review of captures against the script. |
| aaa | Colour script owned by the art director, palettes versioned with the bible, capture checks in CI for key views, per-platform HDR review. |

## Review gate

- **Palette check** (always): `python scripts/palette_check.py palette.json --json`. Pass: exit 0.
- **Capture check** (indie and up, every key view): `python scripts/palette_check.py palette.json
  --capture view.png --accent-share 10`. Pass: exit 0 and the dominant colours belong to the
  area's palette in the colour script.
- **Grayscale read** (indie and up): `python ../lighting-and-mood/scripts/value_report.py
  view.png --out view-gray.png`; a fresh reviewer agent or the person finds the player, the goal
  and the threats in the gray image.

## Gotchas

- Hue picked before value → muddy frames that read as one blob → fix value bands first, recheck
  in grayscale.
- Every colour fully saturated → nothing stands out, eye fatigue → lower background saturation;
  keep top saturation for the accent.
- Red and green as the only difference between friend and foe → about one man in twelve cannot
  tell them apart → add value, shape or icon differences; run the CVD check.
- The accent reused for decoration → players chase the wrong thing → reserve it; the capture
  check's accent share catches overuse.
- Pure black shadows and pure white lights → no room for the grade, lost detail → keep palette
  ends slightly off black and white.
- Palette changes at every level boundary → no story in it → change at story turns, as written
  in the colour script.
- Copying a famous game's palette → the game looks borrowed → start from the emotion and an
  outside reference (`game-soul`).

## Explain to the user

"I built the game's colours in layers: first light and dark so everything reads even in
grayscale, then a main colour family, a supporting one and one accent kept only for goals. A
script checks the palette for colour-blind players, and the colour script shows how the colours
change with the story."

## Resources

- `assets/palette.json`: palette template with roles; one per area when the script changes it.
- `assets/color-script.md`: colour script table per act or area.
- `scripts/palette_check.py`: run on every palette and on key captures.
- `references/color-harmony.md`: read when choosing a scheme, temperature pairs, saturation
  hierarchy or a colour script, or when the palette check fails.

## Related skills

- `lighting-and-mood`: light temperature and ratios that carry these colours.
- `color-grading-and-post`: the screen-wide grade that keeps the colour script.
- `composition-and-framing`: colour contrast as a focal tool.
- `ui-art-direction`: UI colour tokens and text contrast.
- `accessibility`: colour-blind options and redundant cues.
- `game-soul`: the emotion and outside references the palette starts from.
- `decision-cards`: how every question here is asked.

## Sources

- Machado, Oliveira, Fernandes, "A Physiologically-based Model for Simulation of Color Vision
  Deficiency", IEEE TVCG 2009 (simulation matrices, severity 1.0).
- CIE 1976 L*a*b* colour space and ΔE (CIE76); sRGB transfer function (IEC 61966-2-1).
- National Eye Institute, "Color Blindness" facts (prevalence of red-green deficiency).
- Value-first painting, colour harmony schemes and the 60-30-10 split are common practice in
  illustration and interior design; colour scripts are a common practice from animation
  pre-production.
- Last verified: 2026-12-18.
