# Platform rules for menus

Contents: how to use this file; public rules by platform; Quit button by platform; Back button;
pause and suspend; controller loss; launch and loading limits; text and target sizes; what is
not public; checklist.

## How to use this file

- State only rules you can source. Console certification documents for PlayStation and Nintendo
  are under NDA; this file lists public rules only. When a rule is not public, write "check the
  platform holder's requirements" in the review, never a guess.
- Xbox Requirements (XR) are public on Microsoft Learn and docs.xbox.com.
- Re-check before submission; requirement numbers and wording change.

## Public rules by platform

| Platform | Rule | Source |
|---|---|---|
| Xbox | Starts promptly and stays responsive; no static screen over 20 s; load over 2 min needs progress indication, over 3 min fails even with it | XR-001 |
| Xbox | Options set in play persist after the title is closed and relaunched | XR-003 (test 003-02) |
| Xbox | Fully navigable with a controller | XR-003 |
| Xbox | After suspend or sleep: no crash, no lost progress, no full restart; reconnect online | XR-001 (test 001-02) |
| Xbox | UI navigation and focus: predictable order, all inputs, consistent select/back, wrap only linear lists, visible focus, focus trapped in dialogs | XAG 112, 113 |
| Steam Deck | Glyphs match the active input; no keyboard/mouse glyphs when not in use | Steam Deck compatibility review |
| Steam Deck | Smallest text ≥ 9 px tall at 1280×800, 12 px recommended | Steam Deck compatibility review |
| Steam Deck | Text entry works with a controller (on-screen keyboard API or own keyboard) | Steam Deck compatibility review |
| Steam Deck | Launchers fully navigable with a controller; avoid requiring one | Steam Deck compatibility review |
| iOS | Do not quit programmatically; let the user close the app | Apple QA1561 |
| Apple platforms | Menus use the platform's default interaction (touch on iOS); buttons ≥ 44×44 pt on iOS | Apple HIG, Designing for games; Menus |
| Android TV | Back on the app's main screen returns to the Android TV home screen | TV app quality, TV-DB |
| Android TV | D-pad navigable unless a game controller is required; then all functions via standard gamepad keys | TV-DP, TV-DK |
| Android TV | Controller instructions free of branding, with a compatible layout | TV-GC |
| Any | Start the game without several levels of menus | Game Accessibility Guidelines, basic |
| Any | All settings saved and remembered | Game Accessibility Guidelines, basic |
| Any | UI reachable with the same input method as gameplay | Game Accessibility Guidelines, basic |

## Quit button by platform

| Platform | Quit to desktop item | Why |
|---|---|---|
| Windows, macOS, Linux, Steam Deck | yes, with confirm | the player has no other obvious way on PC full screen (common practice) |
| iOS, iPadOS | no | Apple QA1561: no API to quit gracefully; let the user close the app |
| Android phone | optional; common practice is none | no public Play rule found; Back on the root can open a quit confirm |
| Android TV | no Quit needed | Back on the main screen returns home (TV-DB) |
| Xbox, PlayStation, Switch | follow the platform holder; most console games omit it (common practice) | the system menu closes games; PlayStation and Nintendo rules are not public |
| Web | no | the browser tab closes the game |

The checker warns on a Quit item when `platforms` contains `ios`. For other platforms decide
with this table and record the decision.

## Back button

- PC: Escape = Back in menus and opens pause in play.
- Gamepad: B / Circle (east face button) = Back; on Switch the east button is A, so read the
  platform's confirm/back layout instead of hard-coding positions (common practice).
- Android: system Back = Back; on the root screen open the quit confirm (phone) or go home (TV).
- Web on a phone: Back is the browser's. Push a history entry on the touch that opens a screen and
  treat `popstate` as Back, or it leaves the page. The bot presses it as `phone:back`
  (`playthrough-bot`).
- Never let Back exit the game without a confirm.

## Pause and suspend

- Single-player: pause when the window loses focus, the app is suspended, or the controller
  disconnects (common practice; controller loss: Microsoft guidance).
- Online: never stop the world; open the menu over the running game.
- On resume, return to the pause menu, not to live gameplay (common practice).
- Xbox titles that require Xbox network must suspend and then terminate on connectivity loss;
  titles that do not must keep running offline (XR-074). Show a clear error, not a hang.

## Controller loss

- Single-player: pause and ask to reconnect; on Xbox, the GDK call
  `XUserFindControllerForUserWithUiAsync` shows the system's "find controller" prompt.
- If the player cancels, return to the title screen or ask again.
- Local multiplayer: pause for everyone and show which player lost a controller.

## Launch and loading limits

| Limit | Value | Source |
|---|---|---|
| Static or non-interactive screen | ≤ 20 s | XR-001 |
| Loading screen without progress indication | ≤ 2 min | XR-001 |
| Loading screen with progress indication | ≤ 3 min | XR-001 |
| Steam Deck default performance | 30 fps at 800p | Steam Deck compatibility review |
| Time to main menu, time to gameplay | set per project and measure | common practice |

Treat the Xbox limits as a floor for every platform; players leave long before them.

## Text and target sizes

| Platform | Minimum | Source |
|---|---|---|
| Steam Deck | text ≥ 9 px at 1280×800 (12 px recommended) | Steam Deck compatibility review |
| iOS / iPadOS | text 11 pt min, 17 pt default; buttons 44×44 pt default, 28×28 pt min | Apple HIG, Designing for games |
| tvOS | text 23 pt min, 29 pt default; buttons 66×66 pt default, 56×56 pt min | Apple HIG, Designing for games |
| Console/TV and PC | see `ui-hud-design` (XAG 101: 26 px console, 18 px PC at 1080p) | XAG 101 |

## What is not public

- PlayStation TRC and Nintendo lotcheck guidelines: under NDA. Do not cite numbers from them.
- Platform rules on account pickers, save-data dialogs and system error screens.
- If the person has access, ask them to check those documents for: quit, pause on system menu,
  save indicators, and required system dialogs.

## Checklist

- [ ] Quit item decided per platform from the table above.
- [ ] Back never exits without confirm.
- [ ] Pause on focus loss and controller loss (single-player); no world pause online.
- [ ] Static screens < 20 s; loads show progress.
- [ ] Glyphs match the active device on Steam Deck and every gamepad platform.
- [ ] Text sizes meet each target's minimum.
- [ ] Non-public rules listed for the person to check.
