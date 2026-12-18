---
name: ui-art-direction
description: >
  Gives menus and HUD a designed look that fits the game: a UI style guide tied to the design
  pillars, one display and one text font with open licences and glyph coverage for every
  language, a colour system checked for contrast, components with all states and a visible
  gamepad focus, nine-patch panels, icon rules, UI motion with reduced motion, UI sounds and
  engine themes. Use for "make the menus look good", "UI looks generic", fonts, buttons or a
  UI theme. Not for HUD layout and menu flow (use ui-hud-design or menu-system).
---

# UI art direction

Deliver a UI that looks designed and belongs to the game: a short style guide, a theme spec
JSON that a script checks (contrast, states, focus, fonts, sizes, motion), a rendered mock-up
the person approves, and the theme applied once in the engine so every menu inherits it.

## When to use

- Menus and HUD work but look like engine defaults, or each screen looks different.
- Choosing fonts, a UI colour palette, button and panel styles, or icon style.
- Gamepad players cannot see which button is selected.
- Adding UI animations and sounds, or a reduced-motion option for them.
- Porting a UI theme to another engine or platform.

**Not this skill:** what goes on screen, layout, text size rules and safe areas
(`ui-hud-design`); menu screens and flow (`menu-system`); the options in the settings screen
(`settings-and-options`); drawing and exporting the art (`art-2d`); making the sounds
(`audio-sfx`); the full accessibility checklist (`accessibility`).

## Inputs

- `docs/design.md` (pillars and aesthetics from `design-pillars`), `game.yaml` (`art_style`,
  `targets`, `engine.name`), the art style guide and palette if `art-2d` made one.
- Target languages (`localization`) and platforms: they set fonts and the minimum text size.
- `docs/hud-spec.csv` and the screen list from `ui-hud-design`.
- `.forjia/decisions.json`: read it first. If `ui-hud-design` already recorded the UI style
  card, reuse it. Decide token names, spacing units, file layout and engine wiring yourself.
- The style family's profile for this stage: `docs/art-direction.md`, or `python
  <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Show a rendered sample with every card here: the mock-up SVG,
a font specimen, or colour swatches. People choose looks by seeing them.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What style should the menus have? | themed to the world: frames, textures and colours from the game, like *Hades* / clean minimal: flat panels, lots of space, like *Celeste* / in the world: on objects and screens in the game, like *Dead Space* | *Always*, before step 2 (skip if `ui-hud-design` recorded it); show the reference board |
| Which font pair should the game use? | three open-licence pairs that fit the mood, each shown as a rendered sample of the real menu words in every target language | *Always*, at step 3, with the font sample |
| Which accent colour marks the selected button and key actions? | three accents from the game palette, each shown on the mock-up with its contrast ratio | before step 4, with swatches |
| How lively should menus feel? | subtle: short fades and slides / lively: bouncy, stylish, like *Persona 5* / none: instant changes | before step 7, with a short capture or GIF when one exists |
| What style should icons have? | outline: clean lines, easy to read small / filled: solid shapes, best at TV distance / illustrated: painted mini-pictures, more work | before step 6, when the game has an inventory, abilities or a map |

## Workflow

1. **Write the mood.** Read the pillars. Pick three mood words for the UI, each tied to a
   pillar and to something visible (colour, shape, type, motion). Start
   `docs/ui-style-guide.md` from [the style guide template](references/style-guide-template.md).
2. **Build a reference board** of 8–15 images in `art/ui/reference/` with a source line each.
   Ask the style card. Decide per screen: overlay, themed panel, or diegetic (keep an overlay
   fallback for critical values, as `ui-hud-design` requires).
3. **Choose fonts.** Propose three pairs (display + text, two families at most) from Google
   Fonts with the SIL Open Font License; check each covers every target script, and add a
   fallback per missing script (Noto Sans JP, SC, KR are OFL). Render a sample of real menu
   words and ask the font card. Store each font with its `OFL.txt`.
4. **Set the colour system and type scale.** Tokens: background, surface, text, text_muted,
   accent, on_accent, error, focus, disabled. Ask the accent card. Type scale from the
   minimum in `ui-hud-design` (18 px PC, 26 px console at 1080p) upwards.
5. **Design the components** with every state: button, toggle, slider, dropdown, tab, list
   item, tooltip, dialog, prompt glyph. Focus is the strongest state on screen. See
   [components and states](references/components-and-states.md).
6. **Design panels and icons.** Nine-patch panels with recorded slice margins; one icon grid,
   stroke and size set (ask the icon card). Draw them with `art-2d` (SVG exported by Inkscape
   for icons and panels, `pixel_sprite.py` for pixel-art UI).
7. **Set motion and sound.** Ask the liveliness card. Fill durations, easing and the
   reduced-motion variant; list hover, confirm, back and error sounds for `audio-sfx`.
   See [motion and sound](references/motion-and-sound.md).
8. **Write the theme spec** `docs/ui-theme.json` from
   [the example](assets/ui-theme.example.json) and run
   `python scripts/check_ui_theme.py docs/ui-theme.json --languages en,es,ja --min-px 18`
   (use `--min-px 26` when a console or TV is a target). Fix until exit 0.
9. **Render the mock-up** with `--mockup docs/ui-mockup.svg` for a sheet of every component
   state, and mock up the main menu and one dense screen in Penpot (open source) or Figma.
   Show both to the person; record the approval in the decision log. In a one-shot run a
   fresh reviewer compares them with `docs/art-direction.md` and the pillars instead, and the
   choice is recorded with `"auto": true`.
10. **Apply the theme in the engine** once (Godot Theme, Unity TSS, Unreal styles, O3DE
    states). See [engine theming](references/engine-theming.md). Build a "UI zoo" screen
    with every component in every state.
11. **Check in the engine.** Capture the zoo and the main menu, compare to the mock-up,
    navigate with a gamepad only, then hand fonts to `localization` for text-length tests.

## Defaults

| Item | Default | Source |
|---|---|---|
| Font families | one display + one text; fallbacks per script do not count | common practice |
| Font licence | SIL Open Font License 1.1: may be bundled in commercial games, not sold alone; keep the licence text | OFL FAQ 1.4, 1.6, 1.20 |
| Smallest text | 18 px PC, 26 px console/TV at 1080p | `ui-hud-design` (XAG 101) |
| Text contrast | 4.5:1 body, 3:1 large text | WCAG 2.2 SC 1.4.3 |
| Component and icon contrast | 3:1 against adjacent colours | WCAG 2.2 SC 1.4.11 |
| Focus | 3:1 change over at least a 2 px perimeter; border, size or weight, not colour alone | WCAG 2.2 SC 2.4.13; XAG 113 |
| Contrast formula | WCAG relative luminance, linearisation threshold 0.04045 | WCAG 2.2 Understanding: relative luminance |
| Press feedback | 100 ms, standard easing (0.2, 0, 0, 1) | Material 3 tokens; 100 ms common practice |
| Screen enter / exit | 250 ms / 200 ms, decelerate in, accelerate out | Material motion (entering 225, exiting 195 ms) |
| Slow threshold | over 400 ms may feel too slow | Material motion |
| Duration range | 50–1000 ms | Material 3 duration tokens |
| Reduced motion | slides, zoom, bounce and parallax become fades or cuts; loops stop | Apple reduced-motion criteria; WCAG 2.3.3 |
| Spacing unit | 4 or 8 px at 1080p | common practice |
| Icon exports | 32, 64, 128 px | `art-2d` (common practice) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One free font (OFL), five colour tokens, button with four states and a thick focus outline, checker passes. |
| indie | Style guide, two fonts with fallbacks, full component set, nine-patch panels, motion with reduced variant, mock-up approved. |
| aa | Theme per platform (TV sizes), icon set with naming, UI zoo screen in CI captures, sound set wired in the theme. |
| aaa | UI art bible with an owner, component library in Penpot or Figma kept in sync with engine styles, per-language TSS or theme, usability tests of focus visibility. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Theme spec | `python scripts/check_ui_theme.py docs/ui-theme.json --languages L --min-px N --json` per platform | exit 0 |
| Mock-up approved | `docs/ui-mockup.svg` plus Penpot/Figma export; decision log entry | the person chose it on a card |
| Engine matches mock-up | `forjia engine capture --resolution 1920x1080` and `1280x720` of the UI zoo | same colours, borders and focus; no engine-default styles |
| Focus visible | gamepad-only capture of each menu | the focused element is obvious in every capture |
| Glyph coverage | captures per language (`localization`) | no missing-glyph boxes |
| Licences | an `OFL.txt` beside each font file and `art/ui/reference/SOURCES.md` | every font and AI or reference image has a line |

## Gotchas

- **Focus looks like hover or is a 1 px line** → gamepad players get lost → fill change plus
  thick outline; check it in a capture from couch distance.
- **Engine default focus removed** (Godot focus StyleBoxEmpty) → keyboard and pad users stuck
  → restyle focus, never delete it.
- **Unreal button styled for hover only** → no focus look on gamepad → add a focus visual.
- **Three or four fonts** → screens look unrelated → one display, one text, fallbacks only.
- **Latin-only font** → boxes in Japanese or Polish → check coverage per language first.
- **Font from a "free fonts" site** → licence forbids embedding → Google Fonts OFL, licence file
  shipped.
- **Text baked into button images** → cannot translate or scale → live text on nine-patches.
- **Muted text passes on the mock-up, fails on the textured panel** → check the darkest and
  lightest panel pixels as `bg`.
- **Long bouncy transitions** → menus feel slow → feedback ≤ 150 ms, screens ≤ 300 ms.
- **No reduced-motion variant** → some players feel sick → fades instead of slides.
- **AI-generated UI shipped** → unclear rights, inconsistent style → reference or placeholder
  only, with the tool and terms recorded.
- **Colours typed on each widget** → theme changes miss screens → tokens in one theme asset.

## Explain to the user

"I gave the menus one look that matches the mood of your game: two fonts that are free to
ship and cover all your languages, colours that stay readable, and buttons that clearly show
which one is selected, even on a controller from the couch. A script checks the contrast and
sizes, and you approved a mock-up before I built it in the engine."

## Resources

- [Style guide template](references/style-guide-template.md): read at steps 1–2; copy to
  `docs/ui-style-guide.md`.
- [Components and states](references/components-and-states.md): read at steps 5–6 and 8 for
  states, focus, nine-patch, icons and the theme spec JSON format.
- [Engine theming](references/engine-theming.md): read at step 10 for Godot, Unity, Unreal,
  O3DE and CRYENGINE theme assets.
- [Motion and sound](references/motion-and-sound.md): read at step 7 for durations, easing,
  reduced motion and the UI sound list.
- [Example theme spec](assets/ui-theme.example.json): copy at step 8.
- `scripts/check_ui_theme.py`: run at steps 8–9. `--help`, `--json`, `--languages`,
  `--min-px`, `--mockup`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `ui-hud-design`: what is on screen, hierarchy, text size and contrast rules, safe areas.
- `menu-system`: menu screens, the screen stack and navigation.
- `settings-and-options`: the settings screen, including text size and reduced motion.
- `art-2d`: drawing and exporting panels, icons and UI sprites.
- `color-theory`: the palette and accent the UI colour tokens come from.
- `composition-and-framing`: one focal element per screen, title screens and key art.
- `accessibility`: the full checklist that this theme feeds.
- `localization`: languages, glyph coverage and text length per language.
- `game-feel`: press juice and screen effects outside menus.
- `audio-sfx`: making the hover, confirm, back and error sounds.
- `design-pillars`: the pillars the mood words come from.
- `decision-cards`: how every question here is asked.

## Sources

- WCAG 2.2 (SC 1.4.3, 1.4.11, 2.2.2, 2.3.3, 2.4.7, 2.4.13): https://www.w3.org/TR/WCAG22/
- WCAG relative luminance: https://www.w3.org/WAI/WCAG22/Understanding/relative-luminance.html
- Xbox Accessibility Guidelines 113 (focus) and 117 (motion):
  https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/113
  and /117
- Game Accessibility Guidelines, background movement:
  https://gameaccessibilityguidelines.com/provide-an-option-to-turn-off-hide-background-movement/
- Material motion, duration and easing: https://m1.material.io/motion/duration-easing.html
- Material 3 motion tokens:
  https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md
- Apple HIG, Motion: https://developer.apple.com/design/human-interface-guidelines/motion
- Apple reduced-motion criteria:
  https://developer.apple.com/help/app-store-connect/manage-app-accessibility/reduced-motion-evaluation-criteria
- SIL OFL FAQ: https://openfontlicense.org/ofl-faq/
- Google Fonts licence metadata (OFL for Inter, Noto Sans, Noto Sans JP/SC/KR, Cinzel and
  others): https://github.com/google/fonts/tree/main/ofl
- Noto CJK licence: https://github.com/notofonts/noto-cjk
- Penpot (MPL-2.0, open source): https://github.com/penpot/penpot
- Godot class reference (Theme, StyleBoxFlat, StyleBoxTexture, Button, Font):
  https://docs.godotengine.org/en/stable/classes/class_styleboxflat.html and
  https://github.com/godotengine/godot/tree/master/doc/classes
- Unity UI Toolkit: TSS https://docs.unity3d.com/Manual/UIE-tss.html, pseudo-classes
  https://docs.unity3d.com/Manual/UIE-USS-Selectors-Pseudo-Classes.html, properties
  https://docs.unity3d.com/Manual/UIE-USS-SupportedProperties.html, transitions
  https://docs.unity3d.com/Manual/UIE-Transitions.html; uGUI transitions
  https://docs.unity3d.com/Packages/com.unity.ugui@2.0/manual/script-SelectableTransition.html
- Unreal: UMG styling
  https://dev.epicgames.com/documentation/en-us/unreal-engine/umg-styling-in-unreal-engine,
  ButtonStyle and CommonButtonStyle Python API pages, Font asset
  https://dev.epicgames.com/documentation/en-us/unreal-engine/font-asset-and-editor-in-unreal-engine
- O3DE LyShine states, navigation and sliced images:
  https://docs.o3de.org/docs/user-guide/interactivity/user-interface/
- CRYENGINE 5 Scaleform UI tutorial (licensing not confirmed):
  https://cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/89456793
- Last verified: 2026-12-17.
