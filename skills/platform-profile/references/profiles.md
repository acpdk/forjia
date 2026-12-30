# Device profiles

Contents: what changes between PC and mobile, axis by axis; the platform plan format; the UI
dump format; capture names; resolutions and aspect ratios; per-engine scaling settings.

## What changes, axis by axis

| Axis | PC (default: 1920x1080, landscape) | Mobile (phone or tablet) |
|---|---|---|
| Input | Keyboard and mouse always, gamepad too; every action bound on both; rebinding in settings | Touch only; every action reachable with one or two thumbs; no hover; no chord of three fingers; gestures (tap, hold, drag, swipe) replace extra buttons; a floating stick where the thumb lands rather than a fixed one (Apple HIG, game controls) |
| Mechanics | Precise aim, many simultaneous actions, fast reactions with a mouse | Fewer simultaneous actions, aim help or automatic aim, larger hit windows, actions merged into one control (hold for a strong version), no input that needs pixel precision |
| UI | Text at least 18 px at 1080p (XAG 101); hover allowed when focus does the same; dense HUD fine | Targets at least 48 dp with 8 dp between (Android; Apple asks 44 pt, 28 pt for menus); text at least 18 px per 100 dpi (XAG 101); all controls inside the safe area; thumb zones low on the sides, menus at the top (Apple HIG); controls hidden when not usable |
| Session | 30–90 min sittings, manual and checkpoint saves (common practice) | Short sessions, at most 10 min each, a meaningful step in that time; autosave on every room and whenever the app leaves the screen; resume exactly there (common practice) |
| Levels | Long levels with optional depth | Levels or rooms of a few minutes, each ending at a save; the level's length never exceeds the session |
| Performance | 60 fps at the base resolution on the reference machine | 30 or 60 fps cap the phone holds through a 10 min soak with 20–30 % of the frame free (engine-optimization, mobile-and-handheld); memory and download budgets set; mid-range phone first |
| Orientation | Landscape | Portrait or landscape, chosen once at kickoff and locked |
| Resolutions | The base plus the ones the person asked (1440p, 4K, 720p, ultrawide) | At least two screen shapes 15 % apart: a tall phone (about 20:9) and a tablet or 16:9 phone; in a phone browser also the page left between its bars |
| Audio | Headphones or speakers | Often muted: every sound cue also has a visual cue; haptics on hits and presses |
| Onboarding | Show the key or button glyph of the active device | Show the gesture, on the spot, the first time it is needed |

Aim help is first larger hit windows, or a target the player picked. A crosshair that moves by itself to
the target nearest to the centre, or follows it when firing, is patented (`patent-check`, techniques).

A mobile profile that only changes the input scheme is the PC game on a small screen: the plan
check refuses it (same session, levels, UI or performance on both).

## Platform plan format

`docs/platform.json`, one profile per device in the brief, written by the `platform-plan` task.
Start from [the blank plan](../assets/platform.json).

| Field | Meaning |
|---|---|
| `screens` | Top level: every screen of the game (`title`, `hud`, `pause`, `settings`, `ending`...); the `ui` and `captures` checks need each at every resolution of every profile |
| `device` | `pc` or `mobile` |
| `orientation` | `landscape` or `portrait`, as in the brief |
| `resolutions` | Every resolution the brief asked, plus any the plan adds; the first is the base the UI is laid out at |
| `browser_page` | Mobile with a `web` target: which of `resolutions` is the page between the browser's own bars (as wide as a phone listed, at most 85 % of the height of the squarest one; 88 % in landscape) |
| `scaling` | One sentence: how the view and the UI fill other sizes and aspect ratios |
| `safe_area` | Mobile: `true`, controls stay inside the system's safe area |
| `reference_screen` | Mobile: the test phone, `{"resolution": "1080x2400", "dpi": 480}`; at most 360 dp wide (width in px * 160 / dpi), so a control that fits it fits every common phone. Optional `ppi`: its real pixels per inch from the maker's data sheet, when lower than `dpi`; the minimum text is judged on it |
| `input.schemes` | `keyboard_mouse`, `gamepad` (PC); `touch` (mobile) |
| `input.actions` | Every game action, one binding string per scheme; mobile adds `touches` (fingers at once) |
| `ui` | `min_text_px` (at the base resolution, or at the reference dpi on mobile), `hover`, and on mobile `min_target_dp`, `min_spacing_dp` |
| `session` | `minutes` `[min, max]`, `interruptible`, `save` |
| `performance` | `fps`, and on mobile `headroom_pct`, `soak_minutes`, `memory_mb`, `download_mb` |
| `levels` | `minutes` `[min, max]` to finish one level or room |
| `mechanics` | How the rules change on this device, one sentence each; never empty on mobile |

## UI dump format

`forjia play screens` writes one JSON per screen and resolution to `.forjia/platform/ui/`, beside
its captures, in browser games and Godot. It measures the page's elements or the scene's `Control`
nodes and `TouchScreenButton`: what is hidden, scrolled away or under a menu is left out, and cells
that touch are one `grid` when their parent has `role="grid"` (browser) or is a `GridContainer` with
no separation (Godot). It does not see UI painted inside a canvas or with `_draw`, and it names the
screens where it found nothing. For those, and in the other engines, a small debug script of the
game walks its UI and writes the same file; `play screens` never replaces a file without its
`made_by`. A window has no notch, so its `safe_area` is zero: prove the safe area on a phone.

```json
{"screen": "hud", "device": "mobile", "resolution": "1080x2400", "dpi": 480,
 "safe_area": [0, 132, 0, 102],
 "elements": [
   {"id": "main-button", "kind": "button", "rect": [820, 2050, 180, 180]},
   {"id": "cells", "kind": "grid", "rect": [0, 700, 1080, 900], "columns": 6, "rows": 5},
   {"id": "score", "kind": "text", "rect": [60, 160, 400, 90], "text_px": 88}]}
```

`kind` is `button` (anything the player presses or clicks), `grid`, `text` or `icon`. A `grid` is one control made of equal adjacent cells the player
presses: give its `columns` and `rows`, never a button per cell. Its cells
need 28 dp and no space between them; the 8 dp apply around the whole grid. A cell under 48 dp
shows which one is pressed before the finger lifts. `rect` is
`[x, y, width, height]` in screen pixels. `safe_area` is `[left, top, right, bottom]` insets in
pixels (Godot `DisplayServer.get_display_safe_area()`, Unity `Screen.safeArea`); mobile only.
`dpi` is the density of the device the resolution stands for: at the width of the reference resolution it
must equal the plan's `reference_screen.dpi`, and it is never below 160, since a low dpi shrinks
every required size. Mark on-screen touch controls `button`, so their size and spacing are
checked.

## Capture names

`.forjia/platform/captures/<device>-<W>x<H>-<screen>.png`, for example
`mobile-1080x2400-hud.png`. `forjia play screens` takes them all: the bot walks the menus with
`docs/menu-flow.json` and `docs/qa/menu-input.json` (`feature-qa`, menu-input reference) and
captures every screen of the plan's `screens` at every resolution of every profile. A screen the
menu flow does not have goes in `captures` of that file, never in a capture script of the game.

## Resolutions and aspect ratios

- 1920x1080 is the most common primary display in the Steam Hardware Survey, which is why it is
  the PC default (Steam Hardware Survey, 2026). What else players own and hold: `forjia run
  design-lessons/market.py stores --about hardware`, or `--about controls`.
- Common PC additions: 2560x1440, 3840x2160, 1280x720 (low-end laptops), 2560x1080 and
  3440x1440 ultrawide, 1280x800 (Steam Deck).
- Common phone shapes: 1080x2400 (20:9), 1170x2532 (about 19.5:9), 1080x1920 (16:9), and
  1536x2048 (4:3 tablet). Swap width and height for landscape.
- Lay the UI out at the base resolution and anchor it to edges and corners; never stretch the
  game to fill a different aspect ratio (common practice).

## Per-engine scaling settings

| Engine | Base size and scaling | Orientation and safe area |
|---|---|---|
| Godot | `display/window/size/viewport_width` and `viewport_height` = base; stretch mode `canvas_items`, aspect `expand` | `display/window/handheld/orientation`; `DisplayServer.get_display_safe_area()` |
| Unity | Canvas Scaler "Scale With Screen Size", reference resolution = base, match 0.5 | Player Settings default orientation; `Screen.safeArea` |
| Unreal | DPI scaling curve in Project Settings > User Interface, base = shortest side of the base | Mobile orientation in Android/iOS settings; `SSafeZone` widget |
| three.js | Canvas sized to the window with `devicePixelRatio` capped at 2; UI in CSS with `env(safe-area-inset-*)` | `screen.orientation.lock` only in fullscreen; a rotate prompt otherwise |
