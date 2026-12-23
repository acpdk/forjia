# UI style guide template

Contents: how to use this template; 1 mood and pillars; 2 reference board; 3 diegetic or
overlay; 4 typography; 5 colour; 6 shapes and panels; 7 icons; 8 motion and sound; 9 tools and
AI images; 10 sign-off.

## How to use this template

Copy the sections below into `docs/ui-style-guide.md` in the game project. Fill every line.
Keep it to two or three pages: a guide nobody reads does not keep the UI consistent. Every
number in it is also in the theme spec JSON, which the checker reads; the guide explains why,
the JSON is what the engine and the checker use.

---

## 1. Mood and pillars

- Game: `<name>`. Pillars (from `docs/design.md`): `<pillar 1>`, `<pillar 2>`, `<pillar 3>`.
- Three mood words for the UI, each tied to a pillar:

| Mood word | Pillar it serves | What it means on screen |
|---|---|---|
| warm | Light is life | amber accent, soft glow on focus, no cold blue |
| weathered | The sea remembers | paper and wood textures on panels, worn edges |
| hopeful | One more night | bright confirm states, short upbeat confirm sound |

- Three words the UI must never be (for example "sterile", "neon", "cluttered").
- Style chosen on the decision card: clean minimal / themed to the world / diegetic.

Rule: a mood word that does not change a colour, a shape, a font or a motion is decoration.
Rewrite it until it does.

## 2. Reference board

Collect 8 to 15 images in `art/ui/reference/`, with a `SOURCES.md` line for each (where it came
from, who made it, licence or "reference only, not shipped").

| Slot | What to collect |
|---|---|
| 3 games | menus and HUD from games with the same mood, one screenshot each |
| 2 non-game | posters, book covers, signage, packaging that share the mood |
| 2 materials | the surfaces panels could be made of (paper, metal, glass, cloth) |
| 1 type | a sample of lettering that fits (shop sign, title card, map label) |
| 1 colour | a photo or painting whose palette fits the world |

Mark on each image what to take from it ("this frame corner", "this focus glow"). Never ship
a reference image or trace it closely; it is for direction only.

## 3. Diegetic or overlay

| Screen or element | Presentation | Why |
|---|---|---|
| Title menu | overlay on a live scene | sets the mood before play |
| Pause and settings | overlay | must stay readable and fast |
| Health | diegetic (a light the player carries) + overlay bar fallback | critical info needs a fallback |
| Inventory | themed panel (journal pages) | matches "weathered" |

Diegetic UI lives on objects in the world (ammo count on the gun, health on the suit). It
must still meet the same text size and contrast rules when it shows text, and every critical
value keeps an overlay fallback (`ui-hud-design`).

## 4. Typography

| Role | Family | Weights | Licence | Source URL | Languages covered |
|---|---|---|---|---|---|
| display (titles, big numbers) | | 1–2 | | | |
| text (everything else) | | 2–3 | | | |
| fallback per script (CJK, Arabic, ...) | | | | | |

- Type scale (px at 1080p): caption, body, subtitle, heading, title. Smallest size meets the
  minimum from `ui-hud-design` for each platform.
- Case and spacing: titles in caps or not, letter spacing for caps, line height.
- Numbers: tabular (fixed-width) figures for timers and counters so they do not jitter.
- Never bake text into images: translation needs live text.
- Store each font file with its licence file (`OFL.txt`) next to it in `assets/fonts/`.

## 5. Colour

| Token | Hex | Used for |
|---|---|---|
| background | | screen behind panels |
| surface | | panels, buttons at rest |
| surface_hover | | pointer hover |
| border | | component edges (3:1 against background when it identifies the component) |
| text | | body text |
| text_muted | | secondary text (still 4.5:1) |
| accent | | focus fill, selected tab, key actions |
| on_accent | | text on accent |
| error | | errors, destructive actions (plus an icon) |
| focus | | focus outline |
| disabled_bg / disabled_fg | | disabled components |

- Write the contrast pairs you rely on into the theme spec `pairs` list and run the checker.
- Never let colour alone carry meaning: pair error red with an icon and a word.
- Check the palette with a colour-blindness simulation (`accessibility` has the check) and keep
  the result image in `art/ui/reference/`.

## 6. Shapes and panels

- Corner style: square / small radius / large radius / hand-cut. One choice for all panels.
- Border: width at 1080p, colour token, inner or outer.
- Panel art: flat colour (engine-drawn) or textured nine-patch (9-slice). For 9-slice, record
  the slice margins in px so engine import matches the source art.
- Spacing unit: one base unit (common practice: 4 or 8 px at 1080p) and multiples of it.
- Shadows and glows: when allowed, and their size.

## 7. Icons

- Grid: one square canvas size for all icons, with a safe padding inside it.
- Stroke: one width for outline icons; filled icons share one silhouette weight.
- Sizes exported: list them; test the smallest at its real size on a TV-distance capture.
- Style: outline / filled / illustrated (decision card).
- Every icon has a plain-word name and, where it carries meaning, a text label or tooltip.

## 8. Motion and sound

| Event | Duration (ms) | Easing | Reduced-motion version | Sound |
|---|---|---|---|---|
| button press feedback | | | | confirm |
| focus moves | | | | hover |
| screen enters | | | | |
| screen exits | | | | back |
| dialog opens | | | | |
| error shake or flash | | | | error |

Liveliness chosen on the card: subtle / lively / none. The reduced-motion column replaces
slides, scaling and bounces with fades or colour changes.

## 9. Tools and AI images

- Mock-ups: Penpot (open source) or Figma. Link to the file.
- Vector icons, panels and SVG: written as SVG, exported with Inkscape. Pixel-art UI: `art-2d` sprite specs.
- AI images: allowed only as reference or placeholder. Record tool, prompt, date and licence
  terms in `art/ui/reference/SOURCES.md`, and mark the file `placeholder` so it is replaced
  before release.

## 10. Sign-off

- [ ] Theme spec passes `check_ui_theme.py` for every target platform's minimum text size.
- [ ] Mock-up of the main menu and one dense screen (inventory or settings) approved by the
      person on a decision card.
- [ ] In-engine capture matches the mock-up at 1280×720 and 1920×1080.
- [ ] Focus is visible on every interactive component in a gamepad-only run.
