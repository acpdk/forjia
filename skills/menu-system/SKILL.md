---
name: menu-system
description: >
  Designs and builds a game's complete menu set and flow: boot and legal screens, title and main
  menu with Continue first, pause, confirm dialogs, save and load slots, game over, credits and
  loading screens, on a screen stack where Back always goes one level up, every screen has a
  default focus, glyphs follow the last device, and a checker proves the flow. Use for "make
  the menus", main menu, pause menu, "stuck in a menu", save slots or quit buttons. Not for HUD
  layout (use ui-hud-design) or the settings screen's options (use settings-and-options).
---

# Menu system

Deliver every menu a player meets from launch to quit, wired as one screen stack that works with
mouse, keyboard, gamepad and touch: a screen-flow spec checked by a script (every screen
reachable, a way back from each, default focus everywhere, confirms before anything destructive,
gameplay a few presses from launch), the screens built in the project's engine, and captures of
each screen with each input device.

## When to use

- A new game needs its title, main, pause, game-over or credits screens.
- Menus exist but a gamepad player gets stuck, Back quits the game, or nothing is focused.
- Adding save and load slots, a Continue button, confirm dialogs or loading screens.
- Porting to a console, Steam Deck or mobile and the Quit, Back or glyph rules differ.

**Not this skill:** HUD hierarchy, text size and contrast (`ui-hud-design`); the options inside
the settings screen (`settings-and-options`); colours, fonts, the menu's visual style and screen
transitions (`ui-art-direction`); save file format and cloud sync (`save-systems`); rebinding
(`input-systems`).

## Inputs

- `game.yaml`: `targets` (platforms), `scope`, `multiplayer` (online games cannot pause),
  `genre`.
- `docs/platform.json` from `platform-profile`: the input and screen sizes of each device; on
  mobile every menu works by touch and the app pausing goes to the pause menu.
- `docs/screen-flow.md` from `ui-hud-design` if it exists; reuse its screen list.
- The save model from `save-systems` if decided (slots or single auto save).
- `.forjia/decisions.json`: read it first; ask only the cards below not recorded there.
- Decide yourself and say what you chose: engine UI system, stack implementation, input routing,
  focus neighbours.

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
| What should the main menu look like? | a simple list over the game's world, cheap and fast to load / full-screen art behind the menu, needs key art / in the world itself, like a book or radio you use (immersive, costs more, harder to read) | *Always*, before step 2 |
| What is on the first menu? | Continue (when a save exists), New Game, Load, Settings, Extras, Quit / just Play and Settings (jam size) / a "press any button" title screen first, then the menu (console feel, one more press) | *Always*, before step 2 |
| How do saves work for the player? | one auto save plus 3 slots / a single auto save, no slot screen / save anywhere, unlimited saves | before step 2, when `save-systems` has not decided |
| What happens when the player pauses? | the world stops and the menu opens (single-player) / the menu opens but the game keeps running (required online) / no pause, only a quick menu (arcade and jam games) | *Always* when `multiplayer` is online or mixed, otherwise before step 4 |

## Workflow

1. **List the screens** for the scope from [screens and flows](references/screens-and-flows.md):
   boot and logos, legal notice if required, title, main menu, settings, pause, confirm, load
   and save, game over or results, credits, loading.
2. **Fix the main menu.** Ask the style, first-menu and saves cards. Continue goes first and
   takes the default focus when a save exists. Decide Quit per platform with
   [platform rules](references/platform-rules.md).
3. **Write the flow spec.** Copy [the example](assets/menu-flow.json) to `docs/menu-flow.json`;
   the format is in [the format guide](assets/menu-flow-format.md). For every screen: kind,
   items in focus order, default focus, back target (`previous` pops the stack). Point every
   quit, overwrite, delete, reset or discard at a confirm screen whose default focus is Cancel.
4. **Set the pause rules.** Ask the pause card. Single-player: pause the world on Start/Esc,
   window focus loss and controller loss. Online: open the menu over the running game and set
   `"online": true`, `"pauses_world": false`.
5. **Run the checker**: `python scripts/check_menu_flow.py docs/menu-flow.json`. Fix every
   problem; it reports the presses from boot to gameplay (default limit 3).
6. **Build the stack in the engine** with [engine mapping](references/engine-mapping.md): one
   stack owner, only the top screen takes input, focus set on open and on return, Back handled
   once by the top screen. Take the look and the screen transitions from `ui-art-direction`
   (its liveliness card and `docs/ui-theme.json`); without them, use a short fade.
7. **Make input follow the player.** Mouse hover moves focus; the focus ring shows only after
   directional input; glyphs redraw when the last used device changes; touch targets meet the
   platform minimum.
8. **Budget loading.** Measure time to main menu and time to gameplay on the slowest target.
   Load the menu during logos; show progress on loads that are not instant.
9. **Capture and test.** Walk every screen with keyboard only, gamepad only, mouse, and touch on
   mobile (`forjia engine capture` per screen). Hand the settings screen to
   `settings-and-options` and strings to `localization`.

## Defaults

| Item | Default | Source |
|---|---|---|
| First menu | Continue first and focused when a save exists | Game Accessibility Guidelines, basic (start without menu levels) |
| Presses from boot to gameplay | ≤ 3 (checker default); 2 with Continue | common practice |
| Back / B / Escape | one level up; at the root opens quit confirm or does nothing | XAG 112 (consistent back), common practice |
| Default focus | every screen; first interactive control in a dialog | XAG 113 |
| Focus in a dialog | trapped inside until it closes | XAG 113 |
| Wrap | linear lists wrap, grids do not | XAG 112 |
| Confirm default | the safe choice (Cancel, Keep) | common practice |
| Settings | reachable from the first menu and from pause | XAG 112 (accessibility settings reachable from launch); pause: common practice |
| Pause | world stops in single-player; never online | common practice |
| Static screen | ≤ 20 s; loads > 2 min need progress, > 3 min fail | Xbox XR-001 |
| Glyphs | match the active device; hide keyboard glyphs when unused | Steam Deck compatibility review |
| Quit on iOS | none; the user closes the app | Apple QA1561 |
| Touch target | ≥ 44×44 pt on iOS | Apple HIG |
| Transition | from `ui-art-direction`; else a short fade, same everywhere; none with reduced motion | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Main menu (Play, Quit), pause (Resume, Restart, Quit to menu), quit confirm, game over; gamepad focus everywhere; checker passes. |
| indie | Full set with Continue, slots, credits, loading screen; glyph switching; captures per device; times to menu and gameplay measured. |
| aa | Title screen with player and controller identification on console; controller-loss flow; per-platform Quit; automated focus test per screen. |
| aaa | Platform certification pass per console (non-public rules checked by the team); online menus over live play; telemetry on menu drop-off and load times. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Flow is complete | `python scripts/check_menu_flow.py docs/menu-flow.json --json` | exit 0; `presses_to_gameplay` within the limit |
| Every screen focused | automated UI test opening each screen (`forjia engine test --suite ui`) | a focused control on open and after each dialog closes |
| Works with each device | `forjia engine capture` of every screen after keyboard, gamepad, mouse and touch input | correct glyphs in each PNG; focus ring visible only after directional input |
| Back never exits | test log pressing Back repeatedly from gameplay | ends on the quit confirm or the main menu, never the desktop |
| Every button works in the game | `python <skills>/feature-qa/scripts/qa_cases.py check docs/qa/test-plan.json --only screen,item,undo,flow` on the bot runs of each case (`feature-qa`) | exit 0: every screen opens with its focus and back target, every item does what the flow says, every cancel changes nothing |
| Load budget | timing log of launch → main menu and Continue → gameplay on the slowest target | within the project's budget; no static screen over 20 s |

## Gotchas

- **Menu opens with nothing selected** → a gamepad player is stuck → set default focus on open and
  when the screen becomes top again.
- **Back on the main menu quits instantly** → lost players → open the quit confirm.
- **Confirm focuses "Yes"** → a double press deletes a save → focus Cancel; label buttons with
  verbs.
- **Screens open each other directly** → Back goes to the wrong place → one stack owner;
  `previous` pops.
- **Pause freezes the pause menu** → menu animation on scaled time → keep the menu processing
  while paused.
- **Pause stops an online match** → desync or unfair advantage → menu over the running game.
- **Keyboard glyphs on a gamepad** → Steam Deck review fails → redraw on device change.
- **A focus ring under the mouse pointer** → two highlights → hide focus until directional input.
- **Quit button on iOS** → looks like a crash → remove it there.
- **Continue buried under New Game** → extra presses every session → Continue first, focused.
- **Several menu layers before play** → players leave → the checker's press limit.
- **"How should the menus work?" as an open question** → a non-expert stalls → ask the cards.

## Explain to the user

"I built every menu as one stack: Back always takes you one step up and never quits by
accident, every screen starts with a button selected so a controller works, and anything you
can't undo asks first. Continue is the first button, so you're playing two presses after the
logos. A checker proves every screen can be reached and left."

## Resources

- [Screens and flows](references/screens-and-flows.md): read at steps 1–4 for each screen's
  contents, confirms, slots, the stack, focus rules and loading.
- [Engine mapping](references/engine-mapping.md): read at steps 6–7 for Godot, Unity, Unreal
  (CommonUI), O3DE (LyShine) and CRYENGINE.
- [Platform rules](references/platform-rules.md): read at steps 2, 4 and 8 for Quit, Back,
  pause, controller loss, loading limits and sizes per platform.
- [Example flow spec](assets/menu-flow.json) and [format guide](assets/menu-flow-format.md):
  copy and fill at step 3.
- `scripts/check_menu_flow.py`: run at step 5 and after every menu change. `--help`, `--json`,
  `--max-presses N`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `feature-qa`: a bot case per screen, item and flow of `docs/menu-flow.json`, played in the
  running game.
- `platform-profile`: touch and screen sizes per device.
- `loading-and-streaming`: making loads shorter and hiding shader warm-up.
- `ui-hud-design`: HUD, text size, contrast, scaling and safe areas used by every menu.
- `settings-and-options`: what goes inside the settings screen and how options save.
- `ui-art-direction`: the menus' visual style, fonts, colours, themes and screen transitions.
- `accessibility`: menu narration, reduced motion, text scaling and the full checklist.
- `game-feel`: gameplay feedback; menu motion and transitions belong to `ui-art-direction`.
- `save-systems` (upstream): save data, slots, auto save and cloud sync behind the slot UI.
- `input-systems` (upstream): input actions, rebinding and device detection behind glyphs.
- `localization`: every menu string, text expansion and pseudo-localised captures.
- `decision-cards`: how every question here is asked.

## Sources

- Xbox Accessibility Guidelines 112 (UI navigation), 113 (UI focus handling), 114 (UI context):
  https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/112
  (and /113, /114)
- Xbox Requirements XR-001 Title Stability:
  https://learn.microsoft.com/en-us/gaming/gdk/_content/gc/policies/xr/xr001
- Xbox GDK, Dealing with controller loss:
  https://devdocs.xbox.com/build/core-features/common/user/users-dealing-with-controller-loss.md
- Game Accessibility Guidelines, basic: https://gameaccessibilityguidelines.com/basic/ and
  https://gameaccessibilityguidelines.com/allow-the-game-to-be-started-without-the-need-to-navigate-through-multiple-levels-of-menus/
- Steam Deck compatibility review: https://partner.steamgames.com/doc/steamdeck/compat
- Apple QA1561, quitting an iOS app:
  https://developer.apple.com/library/archive/qa/qa1561/_index.html
- Apple HIG, Designing for games and Menus:
  https://developer.apple.com/design/human-interface-guidelines/designing-for-games and
  https://developer.apple.com/design/human-interface-guidelines/menus
- Android TV app quality: https://developer.android.com/docs/quality-guidelines/tv-app-quality
- Godot, Keyboard/Controller Navigation and Focus; Pausing games; Control class:
  https://docs.godotengine.org/en/stable/tutorials/ui/gui_navigation.html,
  https://docs.godotengine.org/en/stable/tutorials/scripting/pausing_games.html,
  https://docs.godotengine.org/en/stable/classes/class_control.html
- Unity 6, Comparison of UI systems; UI Toolkit focus and navigation events; uGUI EventSystem
  and Navigation; Input System UI input:
  https://docs.unity.com/en-us/engine/current/manual/uitoolkits/ui-system-compare,
  https://docs.unity.com/en-us/engine/6000.7/manual/uitoolkits/uielements/uie-events/uie-focus-order,
  https://docs.unity.com/en-us/engine/6000.7/manual/uitoolkits/uielements/uie-events/reference/uie-navigation-events,
  https://docs.unity3d.com/Packages/com.unity.ugui@2.0/manual/script-EventSystem.html,
  https://docs.unity3d.com/Packages/com.unity.ugui@2.0/api/UnityEngine.UI.Navigation.html,
  https://docs.unity3d.com/Packages/com.unity.inputsystem@1.20/manual/ui-input.html
- Unreal Engine, Common UI overview, quickstart, input technical guide, UCommonActivatableWidget:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-advanced-multiplatform-user-interfaces-with-common-ui-for-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/common-ui-quickstart-guide-for-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/commonui-input-technical-guide-for-unreal-engine,
  https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/CommonUI/UCommonActivatableWidget
- O3DE, UI canvas properties and First Focus Element:
  https://docs.o3de.org/docs/user-guide/interactivity/user-interface/canvases/canvas-properties/,
  https://docs.o3de.org/docs/user-guide/interactivity/user-interface/components/interactive/properties/navigation/components-firstfocus/
- CRYENGINE 5.7 UI tutorial series (Scaleform 4, Adobe Animate, Schematyc):
  https://cryengine.com/news/view/cryengine-5-7-ui-tutorial-series,
  https://www.cryengine.com/tutorials/view/game-level-design/ui-in-5-7-lts-with-adobe-animate
- Last verified: 2026-12-17 (Unity 6.7 docs, Godot stable docs, Unreal Engine 5 docs, O3DE current
  docs, CRYENGINE 5.7 LTS).
