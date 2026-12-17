# Engine mapping for menus

Contents: what every engine needs; Godot 4; Unity 6; Unreal Engine 5; O3DE; CRYENGINE;
glyphs that follow the last device; pausing per engine; checklist.

Facts below come from each engine's official documentation (see the skill's Sources). Where a
detail could not be confirmed in the docs it is marked *unverified*; check the engine version in
use before relying on it.

## What every engine needs

Build the same six pieces in any engine:

1. **Screen stack**: one owner that pushes and pops screens; only the top screen takes input.
2. **Default focus**: a call that focuses an item when a screen opens and when it becomes the
   top again.
3. **Navigation**: directional neighbours (automatic, overridden where the layout is unusual).
4. **Back routing**: one Back/Cancel input handled by the top screen; pop or open a confirm.
5. **Pause**: a way to stop the world while the menu keeps animating and taking input.
6. **Glyphs**: an event when the active input device changes, so prompts redraw.

## Godot 4

| Need | Godot feature |
|---|---|
| Widgets and layout | `Control` nodes inside `Container` nodes (VBoxContainer, MarginContainer) |
| Look | a `Theme` resource on the root `Control`; it applies to every child control |
| Default focus | `grab_focus()` on the item; the docs example calls `$StartButton.grab_focus.call_deferred()` in `_ready()` |
| Navigation | `focus_neighbor_top/bottom/left/right`, `focus_next`, `focus_previous` (Inspector: Control > Focus); unset neighbours are guessed by the engine |
| What can be focused | `focus_mode`: `FOCUS_NONE`, `FOCUS_CLICK`, `FOCUS_ALL`; buttons default to all, labels to none |
| Input actions | built-in `ui_*` actions (`ui_up`, `ui_down`, `ui_left`, `ui_right`, `ui_focus_next`, `ui_focus_prev` in the docs; `ui_accept` and `ui_cancel` for select and back, see Project Settings > Input Map); the docs warn not to reuse them for gameplay |
| Back | handle `ui_cancel` in the top screen's `_unhandled_input` and pop the stack |
| Pause | `get_tree().paused = true`; set the menu root's `process_mode` to When Paused or Always |

Notes from the docs:

- A control loses focus when it is hidden; refocus when a screen is shown again.
- Focus is drawn only when it came from keyboard or gamepad (or `grab_focus()`), not from mouse
  or touch. This is the behaviour the skill wants: no focus ring under a mouse pointer.
- Pausing stops `_process`, `_physics_process` and `_input` on pausable nodes; animations,
  audio and particles pause with them. Signals still fire.
- Set a single `Theme` on the menu root instead of overriding styles per node, so restyles
  (`ui-art-direction`) touch one file.

Scene layout that works:

```text
MenuRoot (CanvasLayer, process_mode = Always)
└── ScreenStack (Control, script owns push/pop)
    ├── MainMenu (Control, Theme set here or on MenuRoot)
    ├── Pause
    └── Confirm
```

## Unity 6

Unity ships two runtime UI systems. The official comparison page lists features side by side
and does not name one as the default for game UI.

| Need | UI Toolkit | uGUI (Unity UI package) |
|---|---|---|
| Authoring | UXML + USS in UI Builder, a `UIDocument` with `PanelSettings` | GameObjects with `Canvas`, `RectTransform`, prefabs |
| Default focus | `element.Focus()`; the focus change completes after the current event callback | `EventSystem` **First Selected**, or `EventSystem.current.SetSelectedGameObject(go)` |
| Navigation | focus ring is a depth-first walk of the visual tree; `tabIndex` reorders, negative removes; `focusable`, `delegatesFocus` | `Selectable.navigation`: mode plus `selectOnUp/Down/Left/Right` for explicit links |
| Wrap | not a built-in option in the docs read; handle `NavigationMoveEvent` at the edges | `Navigation.wrapAround` (no row-to-row wrap in grids) |
| Back | `NavigationCancelEvent` (Escape, gamepad cancel); listen in the bubble-up phase | the input module's Cancel action; handle `ICancelHandler.OnCancel` |
| Input | Input System package UI support | `InputSystemUIInputModule` on the `EventSystem` |

Choose with the comparison page's feature list:

- uGUI still has features UI Toolkit lacks at runtime: world-space lit UI, 3D objects inside the
  UI hierarchy, serialized events such as a Button's On Click, and **custom navigation order**.
  A menu that needs hand-set gamepad neighbours or 3D models in it is simpler in uGUI.
- UI Toolkit suits flat, style-heavy, text-heavy menus (settings, lists of save slots) and
  shares styles with USS.
- Do not mix both systems in one screen; one system per screen stack.

Pause in Unity: `Time.timeScale = 0` stops scaled time; animate menus with unscaled time
(`Time.unscaledDeltaTime`, Animator Update Mode *Unscaled Time*) so the pause menu still moves.

## Unreal Engine 5

UMG (Unreal Motion Graphics) builds widgets; the **CommonUI** plugin adds what menus need on
consoles: input routing, activatable widgets and platform glyphs.

| Need | CommonUI feature |
|---|---|
| Setup | Project Settings > Engine > General Settings > Game Viewport Client Class = `CommonGameViewportClient` |
| Screens | `UCommonActivatableWidget`: only active widgets receive input; `ActivateWidget()`, `DeactivateWidget()` |
| Stack | an activatable widget stack container pushes screens; the top one is active *(container class name not on the pages read: `UCommonActivatableWidgetStack` per the API index)* |
| Default focus | override `GetDesiredFocusTarget()` to return the widget to focus on activation |
| Input mode | override `GetDesiredInputConfig()` (game, menu, or both) per screen |
| Back | a widget marked as a back handler gets `NativeOnHandleBackAction()`; the default Back action is set in `CommonUIInputData` (Project Settings > Game > Common Input Settings > Input Data) |
| Actions and prompts | a Data Table with row struct `CommonInputActionDataBase` (keyboard, gamepad, touch keys per action); `CommonButtonBase` references a row as its Triggering Input Action |
| Glyphs | one `CommonInputBaseControllerData` asset per input type or gamepad, listed per platform under Common Input Settings > Platform Input; CommonUI picks icons for the current input type |
| Routing | `UCommonUIActionRouterBase` sends input only to the highest painted tree, then to the first leaf that handles it |

Notes:

- The quickstart says input action data tables are for UI only and separate from Enhanced
  Input; gameplay bindings stay in Enhanced Input (`unreal-enhanced-input`).
- Lyra, Epic's sample project, uses CommonUI for its menus; read it for a full stack.
- Pause: `UGameplayStatics::SetGamePaused`; menu widgets keep ticking. *Unverified in this pass;
  check the API page for the engine version in use.*

## O3DE (LyShine)

O3DE builds game UI with the LyShine gem: UI canvases made in the UI Editor.

| Need | LyShine feature (Canvas Properties unless noted) |
|---|---|
| Screens | one UI canvas per screen, loaded and unloaded from script or a UI Canvas Asset Ref component |
| Default focus | **First focus element**: the element focused when the canvas loads and no mouse is detected; unset, nothing has focus until a direction is pressed, then the element nearest the top-left gets it |
| Navigation | **Handle navigation** (on by default; arrows move focus, Enter activates); per element: **Automatic**, **Custom** (set up/down/left/right by hand) or **None** |
| Stick feel | **Navigation threshold** 0.4, **Navigation repeat delay** 300 ms, **Navigation repeat period** 150 ms (defaults) |
| Modal screens | **Consume all input** on the top canvas so canvases under it get nothing |
| Pointer and touch | **Handle positional input**, multi-touch input enabled |

Turn **Handle navigation** off for canvases placed in the game world, as the docs recommend.
Back and pause have no dedicated canvas property in the pages read; bind a Back input in the
input system and close the top canvas from script.

## CRYENGINE

CRYENGINE 5 builds UI with Scaleform (Flash) content:

- Author screens in Adobe Animate with ActionScript 3, export `.swf`, convert to `.gfx` with the
  Scaleform 4 GFx exporter (5.7 LTS UI tutorial series).
- Describe each UI element in an XML file that exposes functions and events to the engine.
- Wire menus with Flow Graph or Schematyc (the 5.7 main-menu tutorial uses Schematyc); a Quit
  function is added in C++.

*Unverified:* the docs read do not describe gamepad focus, default focus or Back handling for
menus. Build focus and Back in ActionScript inside the movie and test with a gamepad; record
what the engine version in use actually supports. Scaleform licensing for shipped titles was
not confirmed; check the CRYENGINE licence.

## Glyphs that follow the last device

- Track the last device that sent input (keyboard and mouse, gamepad family, touch).
- Redraw every prompt when it changes; do not wait for the next screen.
- Hide the focus ring while the mouse moves; show it on the first directional input.
- Steam Deck Verified requires glyphs that match the active input and no keyboard or mouse
  glyphs when they are not in use.
- Engine hooks: Unity Input System `PlayerInput` controls-changed event; CommonUI controller
  data per input type; Godot `_input` event type (`InputEventJoypadButton`,
  `InputEventKey`, `InputEventScreenTouch`); O3DE and CRYENGINE: track it in script.

## Pausing per engine

| Engine | Stop the world | Keep the menu alive |
|---|---|---|
| Godot | `get_tree().paused = true` | menu root `process_mode` When Paused or Always |
| Unity | `Time.timeScale = 0` | unscaled time for menu animation and tweens |
| Unreal | set game paused | CommonUI widgets keep ticking (*unverified*) |
| O3DE | game-specific; pause your own systems | canvas keeps running |
| CRYENGINE | game-specific | Scaleform movie keeps running (*unverified*) |

For online games do not stop the world: open the menu over the running game.

## Checklist

- [ ] One stack owner; screens never open each other directly.
- [ ] Every screen sets focus on open and when it becomes top again.
- [ ] Back is handled once, by the top screen.
- [ ] Menus animate while paused.
- [ ] Prompts redraw on device change.
- [ ] Tested with mouse, keyboard, gamepad and, on mobile, touch.
