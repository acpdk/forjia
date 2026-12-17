# Layout and flow

Contents: scaling settings per engine; anchors and containers; safe areas; focus navigation;
the screen stack; event-driven HUD; pause and time.

## Scaling settings per engine

**Godot 4.x** (Project Settings → Display → Window → Stretch):

| Setting | Choose | Effect |
|---|---|---|
| Mode | `canvas_items` | UI scales with the window |
| Aspect | `expand` | extra space on other aspect ratios; `keep` letterboxes |
| Scale mode | `fractional`, or `integer` for pixel art | integer keeps pixel UI crisp |
| Viewport size | 1920×1080 | the reference resolution |

**Unity 6** (`CanvasScaler` on each Canvas; UI Toolkit: the same on `PanelSettings`):

- UI Scale Mode: Scale With Screen Size; Reference Resolution 1920×1080.
- Screen Match Mode: Match Width Or Height, Match 0.5 (1.0 if vertical must never clip).

**Unreal 5** (UMG): DPI scaling rule by shortest side with a curve set for 1080p = 1.0; anchors on
every widget; Safe Zone widget around the HUD.

## Anchors and containers

Anchor each element to the edge or corner it belongs to, and let containers (rows, columns, grids)
place children. A hard-coded position is correct at one resolution only. Set the pivot to the same
corner as the anchor so elements grow inward.

## Safe areas

The OS reports a safe rectangle that excludes notches, rounded corners and TV overscan. Inset only
critical UI; decorative art may bleed.

```text
anchorMin = (safe.x / screenW, safe.y / screenH)
anchorMax = ((safe.x + safe.w) / screenW, (safe.y + safe.h) / screenH)
```

Re-apply on resolution and orientation change, not once at start-up.

- Godot: `DisplayServer.get_display_safe_area()`; only mobile platforms report a real safe area,
  so apply it when `OS.has_feature("mobile")`.
- Unity: `Screen.safeArea`; recompute when the screen size or orientation changes.
- Consoles: follow the platform's title-safe guidance from its certification documents.

## Focus navigation

1. Focus one control whenever a screen opens and when a screen above it closes.
2. Fix neighbours explicitly where the automatic guess is wrong.
3. Make the focus style distinct from hover and visible on every background.
4. Decide wrap or stop at list ends, on purpose.
5. Trap focus inside modals: disable focus and mouse on the screen below. In Godot 4.5+ use
   `focus_behavior_recursive` and `mouse_behavior_recursive` on the covered screen;
   `set_process_input(false)` does not stop GUI input.
6. Mouse movement may change the selection but must never leave nothing selected.
7. Unity UGUI with the Input System needs `InputSystemUIInputModule` instead of
   `StandaloneInputModule`.

## The screen stack

Model screens as a stack: push for overlays (pause → settings → confirm), pop for back. Only the
top screen is interactive; the screen below gets its focus back when the top pops. This replaces
booleans like `is_paused` and `in_settings`, which break on the third overlay. Back (Esc, B, circle)
always pops, except on the root screen where it asks to quit.

## Event-driven HUD

Gameplay emits events (`health_changed(current, max)`); the HUD subscribes and updates only on
change. Set the initial value once when connecting, because events do not replay. Polling game state
every frame couples the UI to gameplay internals and wastes work.

## Pause and time

- Godot: `get_tree().paused = true` and the menu's `process_mode = PROCESS_MODE_ALWAYS`.
- Unity: if pausing with `Time.timeScale = 0`, menu animations must use unscaled time.
- During hit-stop (see `game-feel`), UI tweens also run on unscaled time.
