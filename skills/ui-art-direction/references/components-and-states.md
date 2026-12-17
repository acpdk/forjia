# Components and states

Contents: state model; contrast rules per state; focus that a gamepad player can see;
component catalogue (button, toggle, slider, dropdown, tab, list item, tooltip, dialog, prompt
glyph); panels and nine-patch; icon set rules; theme spec JSON format.

## State model

Every interactive component has these states. The checker requires the first four.

| State | When | Visual rule |
|---|---|---|
| normal | at rest | readable, clearly a control (border or fill that reaches 3:1 when it identifies the control) |
| focus | selected by gamepad or keyboard | the strongest change on the screen; never colour-only |
| pressed | while the confirm button is held | darker or inset; short feedback motion |
| disabled | not available now | lower contrast is allowed, but add a reason (tooltip or lock icon) |
| hover | pointer over it | lighter than focus, so focus still wins when both apply |
| checked / selected | toggles on, current tab | persistent, distinct from focus |
| error | invalid value | error colour plus icon and message |

Hover and focus are different. A pointer user sees hover; a gamepad or keyboard user sees only
focus. Many engines style hover by default and leave focus thin or absent, so style focus
yourself.

## Contrast rules per state

Values come from WCAG 2.2, computed with the relative luminance formula
(L = 0.2126 R + 0.7152 G + 0.0722 B on linearised sRGB channels; contrast =
(L1 + 0.05) / (L2 + 0.05)).

| What | Minimum | Rule |
|---|---|---|
| Body text on its background, every state except disabled | 4.5:1 | WCAG 2.2 SC 1.4.3 |
| Large text (at least 18 pt, or 14 pt bold) | 3:1 | WCAG 2.2 SC 1.4.3 |
| Component boundaries, icons, focus indicators | 3:1 against adjacent colours | WCAG 2.2 SC 1.4.11 |
| Focus indicator area and change | area of a 2 px perimeter; 3:1 between focused and unfocused pixels | WCAG 2.2 SC 2.4.13 (AAA) |
| Disabled components | no minimum | WCAG 2.2 SC 1.4.3 exception for inactive components |

Game text sizes are in px at 1080p from `ui-hud-design`, not points. Treat titles and big
numbers as large text only when they are clearly bigger than body text.

## Focus a gamepad player can see

The Xbox Accessibility Guidelines (XAG 113) ask for a highly visible focus indicator that is
always on screen, using borders, a size or weight change, or a combination, so it works for
low vision and colour blindness. Build focus from at least two of these:

1. Fill change with 3:1 contrast against the normal fill (amber fill on dark surface).
2. Outline at least 2 px wider than at rest, 3:1 against the background next to it.
3. Scale up a little (common practice: 5–10 %) or a marker beside the item (arrow, cursor).
4. Text weight change (regular to bold).

The checker accepts (1), or (2) with a width gain of at least 2 px. Add (3) or (4) on top.

Focus rules that are not about looks (initial focus, neighbours, modals) live in
`ui-hud-design` and `menu-system`.

## Component catalogue

### Button

- Size: text height plus padding; minimum touch target on mobile per platform guidelines.
- Primary (accent fill) for the main action of a screen, secondary (surface fill) for others,
  destructive (error colour plus icon) for delete or quit without saving.
- One primary button per screen.
- Label is a verb ("Continue", "Save"), never "OK" alone on a destructive dialog.

### Toggle

- Show on and off with position and fill and a word ("On"/"Off"), never fill colour alone.
- States: normal, focus, pressed, disabled, plus checked.

### Slider

- Track, filled part, handle, value text. Value text is always shown (numbers or percent).
- Focus outlines the whole row (label plus slider), so left and right obviously change it.
- Step size visible when it matters (volume in steps of 5 or 10 is common practice).

### Dropdown (option selector)

- On gamepad, prefer a left/right selector ("< Medium >") to a pop-up list: fewer presses and
  no nested focus. Use a pop-up list for more than about eight options (common practice).
- The open list is a small dialog: focus trapped inside, back closes it.

### Tab

- Current tab: selected style (persistent). Focused tab: focus style. They can coincide.
- Show the shoulder button glyphs (LB/RB, L1/R1) beside the tab row on gamepad.

### List item

- Full-row focus fill; secondary text in text_muted, still 4.5:1.
- New or changed items get a dot or label, not only a colour.

### Tooltip

- Appears on focus as well as hover, otherwise gamepad players never see it.
- Delay and fade from the motion table; stays while focused.

### Dialog

- Dims the screen behind (scrim). Title, body, at most three buttons.
- Default focus on the safe choice (Cancel) for destructive dialogs.

### Prompt glyph

- Show the glyph of the device in use (keyboard key, Xbox, PlayStation, Switch buttons) and
  swap when the last input device changes.
- Use the platform holders' official glyph art where required by their terms; otherwise draw
  generic glyphs (labelled shapes) in the icon style.
- Glyphs are icons: 3:1 against their background, sized with the body text.

## Panels and nine-patch

A nine-patch (9-slice) splits a panel image into nine parts: corners never scale, top and
bottom edges stretch horizontally, left and right edges stretch vertically, the centre
stretches both ways. This keeps borders crisp at every panel size.

1. Draw the panel at the smallest size it will appear, with the border and corners complete.
2. Record the slice margins (left, top, right, bottom) in px in the style guide.
3. Keep the centre plain or tileable; texture detail in the centre smears when stretched.
4. Export at 1× and 2× when the game supports high-DPI or 4K UI scaling.
5. Pixel-art panels: set margins on whole pixels and use integer scaling.

Engine names: Godot StyleBoxTexture texture margins, Unity sprite borders or USS
`-unity-slice-*`, Unreal brush Draw As Box with a margin, O3DE Image type Sliced. Details are in
the engine theming reference.

## Icon set rules

| Rule | Default | Source |
|---|---|---|
| One canvas size and padding for all icons | e.g. 64 px canvas with 4 px padding | common practice |
| One stroke width for outline icons at the base size | e.g. 4 px at 64 px | common practice |
| Export sizes | 32, 64, 128 px | art-2d (common practice) |
| Smallest size readable | silhouette recognisable at the smallest export at TV distance | common practice |
| Contrast | 3:1 against the background | WCAG 2.2 SC 1.4.11 |
| Meaning | text label or tooltip for any icon that carries meaning | Game Accessibility Guidelines |

Test the smallest size: export it, view at 100 % on the target screen from the play distance,
and ask someone who has not seen the set to name each icon.

## Theme spec JSON format

The checker reads this structure (see `assets/ui-theme.example.json`):

| Key | Type | Meaning |
|---|---|---|
| `name` | string | theme name |
| `reference_height` | number | px height the type scale is written for (default 1080) |
| `languages` | list | language codes used when `--languages` is not given |
| `fonts` | list | `family`, `role`, `licence`, `source`, `languages`, optional `fallbacks` (same keys) |
| `type_scale` | object | name to size in px |
| `colors` | object | token name to `#RRGGBB` or `#RGB` |
| `pairs` | list | `fg`, `bg` (token or hex), `use`: `body`, `large`, `non-text` or `focus` |
| `components` | object | name to `states`; optional `interactive` (true by default for button, toggle, slider, dropdown, tab, list_item) |
| state | object | `bg`, `fg`, optional `border_color`, `border_width`, `outline_color`, `outline_width` |
| `motion.normal` | object | event name to `ms`, `easing`, `type` (`fade`, `color`, `slide`, `scale`, `none`) |
| `motion.reduced` | object | same events; `ms` from 0 to the normal value; no slide, scale, spin, bounce, zoom |
| `sounds` | object | event to sound id (not checked; for `audio-sfx`) |

Fallback fonts count for glyph coverage but not toward the two-family limit, because they only
supply scripts the main font lacks.
