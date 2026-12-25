# Screens and flows

Contents: the screen set; boot and legal; title and main menu; pause; confirm dialogs; save and
load slots; game over and results; credits; loading and transitions; the screen stack and Back;
focus rules; input devices; menu style options; writing the flow spec.

## The screen set

Which screens this game has and what each one holds come from its own rules, saves and platforms,
never from a list: for each screen write what the player can want to do there, and give each
want one item. The table says only when a kind is needed and what must be possible on it.

| Screen | Kind in the spec | Needed when | What the player must be able to do there |
|---|---|---|---|
| Boot / splash | `boot`, `splash` | the engine or a licence shows one | wait, or skip what may be skipped |
| Legal / health notice | `legal` | the platform or rating asks for it | read it |
| Privacy policy | `legal` | the game ships on Android or iPhone, or sends player data (`privacy-policy`) | open it from the title or the settings, read the text or follow its link, go back |
| Title ("press any button") | `title` | the platform must identify the player and controller | press the button that names the active device |
| Main menu | `main_menu` | always | start playing, reach the settings, leave where the platform allows it |
| Settings | `settings` | always | change what `settings-and-options` lists for the game |
| Pause | `pause` | play can be interrupted | go on, reach the settings, leave the session |
| Confirm | `confirm` | an action loses something | back out without losing it |
| Load / save slots | `load`, `save` | the player manages saves | tell the slots apart, choose, delete |
| Game over / results | `game_over`, `results` | an attempt or a level closes on a screen | see what happened, go on |
| Credits | `credits` | always (`release-checklist` needs them) | speed them up, leave |
| Loading | `loading` | a load is long enough to see | know that it advances; try again or leave when it can fail |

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
- Order the rest by how often a player of this game needs each. Apple's menu guidance also says to
  list frequent items first.
- New Game when a save exists: ask which slot, or confirm the overwrite of the single save.
- Quit: only where the platform allows it (see the platform rules reference); always confirm.
- Settings must be reachable from the first menu (XAG 112: settings reachable from first launch).
- Back on the main menu opens the quit confirm on PC, or does nothing on platforms without Quit.
- Keep the menu to one level where possible; Apple's menus guidance advises limiting submenu depth
  to one level and about five items per submenu.

## Pause

- Opens with Start/Options/Menu on gamepad and Escape on keyboard; the same button closes it.
- Default focus: the item that goes on playing. Back does the same.
- An item that throws progress away (restart, leave) opens a confirm that says what is lost.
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

- Default focus: the item that goes on (a new attempt, the next part).
- Show why it ended before anything else.
- Back goes to the main menu only if nothing is lost; otherwise confirm.

## Credits

- Reachable from a menu and after the ending.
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

1. List the screens this game needs (table at the top) and what the player can want on each.
2. For each screen: kind, items in focus order, default focus, back target. An item shown only in
   some states says so in `when`, and `default_focus` is then a list.
3. Point every destructive item at a confirm screen.
4. Run the checker; fix until it passes; note presses to gameplay in the review.
