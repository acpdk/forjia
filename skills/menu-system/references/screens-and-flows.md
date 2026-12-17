# Screens and flows

Contents: the screen set; boot and legal; title and main menu; pause; confirm dialogs; save and
load slots; game over and results; credits; loading and transitions; the screen stack and Back;
focus rules; input devices; menu style options; writing the flow spec.

## The screen set

| Screen | Kind in the spec | Jam | Indie | AA/AAA |
|---|---|---|---|---|
| Boot / splash | `boot`, `splash` | engine splash only | studio logo, skippable | publisher and middleware logos, skippable after first run |
| Legal / health notice | `legal` | none | if the platform or rating needs it | per platform and region |
| Title ("press any button") | `title` | skip it | optional | common on console: it identifies the player and controller |
| Main menu | `main_menu` | Play, Quit | Continue, New Game, Load, Settings, Extras, Quit | plus online, store, news |
| Settings | `settings` | volume, fullscreen | full set (`settings-and-options`) | per platform |
| Pause | `pause` | Resume, Restart, Quit to menu | plus Settings, Load | plus online status, help |
| Confirm | `confirm` | quit only | every destructive action | same, with what is lost spelled out |
| Load / save slots | `load`, `save` | none (auto save) | auto + manual slots | cloud sync state per slot |
| Game over / results | `game_over`, `results` | Retry, Menu | stats, Retry, Menu | rewards, share, next |
| Credits | `credits` | text list | scrolling, skippable | from the credits database, legal lines |
| Loading | `loading` | none or a fade | tip, progress | background streaming, hidden loads |

## Boot and legal

- Order: engine splash → studio/publisher logos → legal or health notice (if required) → title.
- Let the player skip logos after the first launch (common practice); never skip a notice the
  platform or rating board requires.
- Start loading the main menu and shaders during the logos, not after.
- Xbox Requirement XR-001 fails a non-interactive pause or static screen over 20 seconds.

## Title and main menu

- **Continue first** when a save exists, focused by default; it loads the most recent save.
  The Game Accessibility Guidelines (basic) ask that the game can be started without several
  levels of menus.
- Order the rest by frequency: Continue, New Game, Load, Settings, Extras (credits, gallery),
  Quit. Apple's menu guidance also says to list frequent items first.
- New Game when a save exists: ask which slot, or confirm the overwrite of the single save.
- Quit: only where the platform allows it (see the platform rules reference); always confirm.
- Settings must be reachable from the first menu (XAG 112: settings reachable from first launch).
- Back on the main menu opens the quit confirm on PC, or does nothing on platforms without Quit.
- Keep the menu to one level where possible; Apple's menus guidance advises limiting submenu depth
  to one level and about five items per submenu.

## Pause

- Opens with Start/Options/Menu on gamepad and Escape on keyboard; the same button closes it.
- Default focus: Resume. Back = Resume.
- Items: Resume, Settings, (Load), Restart checkpoint (confirm), Quit to Main Menu (confirm,
  saying what progress is lost).
- Open pause automatically when the window loses focus or the controller disconnects in
  single-player. Microsoft's controller-loss guidance: pause and ask the player to reconnect.
- **Online games cannot pause the world.** The menu opens over the running game, the
  character keeps existing and other players keep playing; say so in the menu header.
- Keep the menu animating while the world is paused (unscaled time).

## Confirm dialogs

Use one confirm screen type for every destructive action:

| Action | Question | Safe default | Say what is lost |
|---|---|---|---|
| Quit game | Quit to desktop? | Cancel | unsaved progress since the last save |
| Quit to menu | Return to main menu? | Cancel | progress since checkpoint |
| Overwrite save | Overwrite Slot 2? | Cancel | the old save's chapter and play time |
| Delete save | Delete Slot 2? This cannot be undone. | Cancel | everything in the slot |
| Unsaved changes | Apply changes? | Apply | the changes, if discarded |
| Reset settings | Reset all settings? | Cancel | custom bindings and options |

- Focus moves into the dialog on open and cannot leave it (XAG 113).
- Back = Cancel. The destructive button is never focused by default.
- Label buttons with verbs ("Delete", "Keep"), not "Yes"/"No".
- Skip the confirm when nothing is lost (quit right after a save) and say "Progress saved".

## Save and load slots

| Model | Good for | UI |
|---|---|---|
| Auto save + 3 manual slots | story games, RPGs | slot list with chapter, location, play time, date, thumbnail |
| Single auto save | action, roguelike, mobile | no slot screen; Continue and New Game (confirm overwrite) |
| Free saves (unlimited) | long PC RPGs, sims | scrolling list, newest first, delete and rename |

- Show a saving indicator while writing and never let the player quit during it.
- An empty slot reads "Empty", not a blank row. A corrupt slot says so and offers delete.
- Save rules, formats and cloud sync belong to `save-systems`.

## Game over and results

- Default focus: Retry (or Continue from checkpoint).
- Show why the run ended in one line, then stats.
- Back goes to the main menu only if nothing is lost; otherwise confirm.

## Credits

- Reachable from Extras and after the ending.
- Auto-scroll; let the player speed up (hold) and leave (Back) at any time.
- Credits text comes from the project's credits file, localised like any other string.

## Loading and transitions

- Budget two times and measure them on the slowest target (common practice):
  **time to main menu** (launch → first interactive menu) and **time to gameplay**
  (Continue → control of the character).
- Hard limits that exist: Xbox XR-001 fails a static screen over 20 s, a load over 2 minutes
  without progress indication, or over 3 minutes with one.
- Under about 1–2 s, a fade is enough; longer loads show progress or a spinner (common practice).
- Tell the player when a load they waited on finishes and needs input (XAG 114: context changes
  the player did not start are announced).
- Screen transitions: short fades or slides, the same type everywhere; respect the reduced
  motion setting (`accessibility`). Timing and easing belong to `game-feel`.
- Never block input during a transition longer than the transition.

## The screen stack and Back

- Every screen is pushed on a stack; Back pops it. "previous" in the spec means pop.
- Back/B/Escape always goes one level up. It never leaves the game: at the root it opens the
  quit confirm or does nothing.
- Only the top screen takes input; the screen under a modal gets no focus and no clicks.
- When a screen becomes top again, restore the focus it had (common practice).
- Show where the player is in deep menus (XAG 114: Main Menu > Settings > Audio).
- Use the same prompts on every screen: confirm and back in the same place (XAG 112).

## Focus rules

- A default focus on every screen with items. Without it a gamepad player sees nothing selected.
- A visible focus indicator that is not a faint glow (XAG 113).
- Wrap only linear lists (top to bottom and back); do not wrap grids (XAG 112). Offer a setting
  to turn wrap off where you can.
- Focus order follows reading order; repeated items keep the same position on every screen.
- Mouse hover moves focus; do not show both a hover and a different focused item.

## Input devices

- Every menu works with mouse, keyboard alone and gamepad alone (XAG 112, Game Accessibility
  Guidelines basic: same input method as gameplay), and touch on mobile.
- Touch targets at least 44×44 pt on iOS (Apple HIG); keep them spaced.
- Glyphs follow the last used device and change immediately.
- Text entry with a gamepad: use the platform's on-screen keyboard or a built-in one.

## Menu style options

| Style | What it is | Cost | Example |
|---|---|---|---|
| Simple list over the game's world | menu items over a live or still scene | low; reuses the game scene | many action games |
| Full-screen art | menu on an illustration or video | medium; needs key art | story and visual novels |
| Diegetic | the menu is an object in the world (a book, a radio) | high; harder to read and to navigate | *Dead Space* style UI |

Diegetic menus still need a flat fallback for settings and accessibility.

## Writing the flow spec

1. List screens from the table at the top for the chosen scope.
2. For each screen: kind, items in focus order, default focus, back target.
3. Point every destructive item at a confirm screen.
4. Run the checker; fix until it passes; note presses to gameplay in the review.
