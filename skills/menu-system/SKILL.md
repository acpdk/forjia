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

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should the main menu look like? | a simple list over the game's world, cheap and fast to load / full-screen art behind the menu, needs key art / in the world itself, like a book or radio you use (immersive, costs more, harder to read) | *Taste.* *Always*, before step 2 |
| What is on the first menu? | everything the player can do from there, with going on with a saved game first / only starting and the settings, the rest one level down / a "press any button" title screen first, then the menu (one more press) | *Always*, before step 2 |
| How do saves work for the player? | one auto save plus 3 slots / a single auto save, no slot screen / save anywhere, unlimited saves | before step 2, when `save-systems` has not decided |
| What happens when the player pauses? | the world stops and the menu opens (single-player) / the menu opens but the game keeps running (required online) / no pause, only a quick menu (arcade and jam games) | *Always* when `multiplayer` is online or mixed, otherwise before step 4 |

## Workflow

1. **List the screens** this game needs and what the player can want on each, from its rules, saves
   and platforms; [screens and flows](references/screens-and-flows.md) says when a kind is needed.
2. **Fix the main menu.** Ask the style, first-menu and saves cards. Continue goes first and
   takes the default focus when a save exists. Decide Quit per platform with
   [platform rules](references/platform-rules.md).
3. **Write the flow spec.** Copy [the blank spec](assets/menu-flow.json) to `docs/menu-flow.json`;
   the format is in [the format guide](assets/menu-flow-format.md). For every screen: kind,
   items in focus order, default focus, back target (`previous` pops the stack). An item shown only
   in some states has `when`; the default focus may then be a list, and the first item shown gets
   it; list states that cannot happen in `never`. Point every
   quit, overwrite, delete, reset or discard at a confirm screen whose default focus is Cancel.
4. **Set the pause rules.** Ask the pause card. Single-player: pause the world on Start/Esc,
   window focus loss and controller loss. Online: open the menu over the running game and set
   `"online": true`, `"pauses_world": false`.
5. **Run the checker**: `forjia run menu-system/check_menu_flow.py docs/menu-flow.json`. Fix every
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
| jam | The fewest screens the game can be played, paused and left with; focus everywhere; checker passes. |
| indie | Every screen the game's saves, endings and loads need; glyph switching; captures per device; times to menu and gameplay measured. |
| aa | Title screen with player and controller identification on console; controller-loss flow; per-platform Quit; automated focus test per screen. |
| aaa | Platform certification pass per console (non-public rules checked by the team); online menus over live play; telemetry on menu drop-off and load times. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Flow is complete | `forjia run menu-system/check_menu_flow.py docs/menu-flow.json --json` | exit 0; `presses_to_gameplay` within the limit |
| Every screen focused | automated UI test opening each screen (`forjia engine test --suite ui`) | a focused control on open and after each dialog closes |
| Works with each device | `forjia engine capture` of every screen after keyboard, gamepad, mouse and touch input | correct glyphs in each PNG; focus ring visible only after directional input |
| Back never exits | test log pressing Back repeatedly from gameplay | ends on the quit confirm or the main menu, never the desktop |
| Every button works in the game | `forjia run feature-qa/qa_cases.py check docs/qa/test-plan.json --only screen,item,undo,flow` on the bot runs of each case (`feature-qa`) | exit 0: every screen opens with its focus and back target, every item does what the flow says, every cancel changes nothing |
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

## Resources

- [Screens and flows](references/screens-and-flows.md): read at steps 1–4 for each screen's
  contents, confirms, slots, the stack, focus rules and loading.
- [Engine mapping](references/engine-mapping.md): read at steps 6–7 for Godot, Unity, Unreal
  (CommonUI), O3DE (LyShine) and CRYENGINE.
- [Platform rules](references/platform-rules.md): read at steps 2, 4 and 8 for Quit, Back,
  pause, controller loss, loading limits and sizes per platform.
- [Blank flow spec](assets/menu-flow.json) and [format guide](assets/menu-flow-format.md):
  copy and fill at step 3.
- `scripts/check_menu_flow.py`: run at step 5 and after every menu change. `--help`, `--json`,
  `--max-presses N`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `loading-and-streaming`: making loads shorter and hiding shader warm-up.
- `accessibility`: menu narration, reduced motion, text scaling and the full checklist.
- `game-feel`: gameplay feedback; menu motion and transitions belong to `ui-art-direction`.
