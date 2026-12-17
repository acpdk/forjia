# Engine theming

Contents: the mapping rule; Godot; Unity (UI Toolkit, then uGUI); Unreal (UMG, Slate brushes,
CommonUI); O3DE LyShine; CRYENGINE (uncertain); font fallbacks per engine; checking the result.

## The mapping rule

The theme spec JSON is the source of truth. Map each token once into the engine's theme
asset, then style widgets only through that asset. A colour typed directly on one button is a
bug: it will not change when the theme changes and it escapes the checker.

| Spec | Godot | Unity UI Toolkit | Unreal | O3DE LyShine |
|---|---|---|---|---|
| colour tokens | Theme colours, or StyleBox colours | USS custom properties (`--accent`) in a TSS | a style asset or a data asset of linear colours | state action Color per state |
| states | StyleBox per state name | pseudo-classes | brush per state in the widget style | Hover, Pressed, Disabled state actions |
| fonts | Theme fonts and font sizes | `-unity-font-definition`, `font-size` | Font asset (composite), text styles | text component font, Font state action |
| nine-patch panels | StyleBoxTexture margins | `-unity-slice-*` | brush Draw As Box, Margin | Image type Sliced |
| motion | Tween in code | USS `transition-*` | UMG animations | UI Animation (sequences) |

Versions move fast: confirm names in the editor you have open before writing code.

## Godot (4.x)

- Make one `Theme` resource (`ui/theme/game_theme.tres`) and set it project-wide in
  Project Settings `gui/theme/custom`. Every Control inherits it.
- Theme items have six kinds: colours, constants, fonts, font sizes, icons and styles
  (StyleBoxes).
- Button style names: `normal`, `hover`, `pressed`, `disabled`, `focus` (plus
  `hover_pressed` and `_mirrored` variants for right-to-left). The `focus` StyleBox is drawn
  over the base StyleBox, so make it an outline or a partly transparent box; the Godot class
  reference warns that removing it (StyleBoxEmpty) harms keyboard and controller navigation.
- `StyleBoxFlat` (engine-drawn panels): `bg_color`, `border_width_left/top/right/bottom`,
  `border_color`, `corner_radius_*`, `expand_margin_*`, `shadow_color`, `shadow_size`,
  `shadow_offset`, `anti_aliasing`, `draw_center`, `skew`.
- `StyleBoxTexture` (nine-patch art): `texture`, `texture_margin_left/top/right/bottom` (the
  3×3 slices), `axis_stretch_horizontal/vertical` (stretch or tile), `region_rect`,
  `modulate_color`, `draw_center`.
- Variants: set `theme_type_variation` on a Control (for example `PrimaryButton` based on
  `Button`) instead of overriding colours on the node.
- Fonts: a `FontFile` or `FontVariation` per role; add CJK and other scripts to the font's
  `fallbacks` array so missing glyphs come from the fallback.
- Motion: `create_tween()` with `set_trans()` and `set_ease()`; run menu tweens while the tree
  is paused (process mode always, see `ui-hud-design`).
- Focus trick for StyleBoxFlat outlines: `draw_center = false`, border width 3–4 px, colour
  the focus token, and `expand_margin_*` 2–4 px so the outline sits outside the button.

```gdscript
# Build a focus outline in code when generating the theme from the spec.
var focus := StyleBoxFlat.new()
focus.draw_center = false
focus.border_color = Color("#FFD27A")
focus.set_border_width_all(4)
focus.set_expand_margin_all(3)
focus.set_corner_radius_all(6)
theme.set_stylebox("focus", "Button", focus)
```

## Unity

### UI Toolkit (recommended for new menus)

- A Theme Style Sheet (TSS) is a USS file treated as a theme; it usually `@import`s other USS
  files. Start from `@import url("unity-theme://default");` so built-in controls keep working,
  then override. Assign it to the Panel Settings asset; Unity's manual notes that this does
  not make it global, so reference it in UXML or C# too.
- Use one TSS per platform or language set when they differ (bigger text on console, CJK
  fonts for Asian languages); the manual names these as uses for TSS.
- States are pseudo-classes: `:hover`, `:active` (pressed), `:focus`, `:disabled`,
  `:enabled`, `:checked` (toggles, radio buttons). There is no `:selected`; use `:checked`.
  Custom pseudo-classes are not supported, so use USS classes for "selected tab" or "error".
- Nine-slice: `-unity-slice-left/top/right/bottom`, `-unity-slice-scale`,
  `-unity-slice-type` (sliced or tiled), or sprite borders set in the Sprite Editor.
- Fonts: `-unity-font-definition` to a Font Asset; give the Font Asset a fallback list for CJK.
- Motion: `transition-property`, `transition-duration`, `transition-timing-function`
  (`ease-out-cubic`, `ease-out-back` and others), `transition-delay`.

```css
:root { --surface: #1B2230; --accent: #F2A93B; --on-accent: #1A1206; --focus: #FFD27A; }
.menu-button { background-color: var(--surface); border-width: 2px; font-size: 22px;
  transition-property: background-color, scale; transition-duration: 0.1s, 0.1s; }
.menu-button:focus { background-color: var(--accent); color: var(--on-accent);
  border-color: var(--focus); border-width: 4px; }
.menu-button:active { scale: 0.96 0.96; }
.reduced-motion .menu-button { transition-duration: 0s; }
```

### uGUI (older Canvas UI)

- Selectable components (Button, Toggle, Slider, Dropdown) have a Transition: None, Color
  Tint, Sprite Swap or Animation, with colours or sprites per state (Normal, Highlighted,
  Pressed, Disabled; newer versions add Selected). In uGUI "Highlighted" is hover and
  "Selected" is gamepad focus: style Selected strongly.
- Nine-slice: set sprite borders in the Sprite Editor and Image Type Sliced.
- Put state colours in one ScriptableObject and apply it from code, so the theme stays in one
  place.

## Unreal

- UMG Button style (`FButtonStyle`) has brushes for `Normal`, `Hovered`, `Pressed`,
  `Disabled`, foreground colours per state, padding, and hovered, pressed and clicked sounds.
  It has no focused brush. By default Slate draws only a thin focus outline, so gamepad focus
  needs its own visual: change the style or show a focus frame from `OnFocusReceived` /
  `OnFocusLost`, or use CommonUI.
- Slate brushes: Draw As `Box` (nine-slice with a Margin), `Border` (edges only), `Image`
  (margin ignored).
- CommonUI style assets: `CommonButtonStyle` holds brushes `normal_base`, `normal_hovered`,
  `normal_pressed`, `selected_base`, `selected_hovered`, `selected_pressed`, `disabled`,
  text styles per state (`CommonTextStyle`), and slate sounds for hover, press and click.
  `CommonBorderStyle` styles panels. CommonUI routes gamepad focus to the hovered look; check
  this in your engine version, since community reports differ.
- Fonts: a Font asset with Runtime cache uses a Composite Font: a Default Font Family plus
  Sub-Font Families chosen by character range (for example a CJK font for Japanese).
- Motion: UMG Widget Animations with curves; drive a "reduced motion" variant by playing a
  shorter fade animation instead.

## O3DE (LyShine)

- Interactive components (Button, Check Box, Slider, Text Input, Dropdown) share a States
  group for Hover, Pressed and Disabled. Each state holds state actions that override the
  visual component: Color, Alpha, Sprite and Font, each with a Target element.
- Normal is the visual component's own settings. Gamepad and arrow-key movement between
  elements is set by the Navigation properties (Automatic, Custom, None), and the canvas sets a
  First Focus Element. There is no separate Focus state in the States group; we believe the
  focused element shows its Hover state, so make Hover strong enough to be the focus look and
  verify it with a gamepad in your version.
- Nine-patch: Image component Image Type `Sliced`; set the slice lines in the Sprite Editor.
- Keep shared colours in a script or prefab so they are not typed per element.

## CRYENGINE (uncertain)

The CRYENGINE 5 documentation describes UI built with Scaleform: content authored in Flash
(and, for 5.7 LTS, Adobe Animate), loaded as UI Elements and driven from Flow Graph UI nodes,
with a font-embedding step. We could not confirm the current Scaleform licensing or whether a
newer UI path replaces it. Before planning a CRYENGINE UI, read the engine version's UI pages
and `engine-cryengine`; keep the theme spec as the source and apply tokens in the authoring
tool by hand.

## Font fallbacks per engine

| Engine | Where |
|---|---|
| Godot | Font `fallbacks` array |
| Unity | Font Asset fallback list |
| Unreal | Composite Font sub-font families by character range |
| O3DE | font family per language; verify in your version |
| CRYENGINE | embedded fonts in the Scaleform movie (uncertain) |

## Checking the result

1. Generate or update the engine theme from the spec (by hand or a small editor script).
2. Open a test scene with every component in every state (a "UI zoo" screen).
3. Capture it: `forjia engine capture --resolution 1920x1080` and `1280x720`.
4. Compare to the mock-up sheet: same colours, borders and focus look; no default-engine grey.
5. Navigate the zoo with a gamepad only; every focused element is obvious at a glance.
