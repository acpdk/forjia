# Menu input

Contents: what the file is for, its keys, what the written routes check, the captures, the cases
that stay by hand.

`docs/menu-flow.json` already says which screens exist, what each item opens, where the focus
starts and where Back goes. `docs/qa/menu-input.json` adds the little it cannot say: which controls
the game uses, and how play reaches a screen that no button opens. From the two,
`forjia play cases` writes the routes of the `screen`, `item` and `undo` cases, and
`forjia play screens` captures every screen at every resolution.

Copy [the blank](../assets/menu-input.json) and fill it in. Leave out what the game does not have.

## Keys

| Key | Required | Meaning |
|---|---|---|
| `start` | yes | Main scene, map or page, as in a bot route |
| `controls.<device>` | yes | `pc`, `mobile` or both. `accept`, `back`, `next` and `previous` by the game's own names. On a browser phone leave `mobile` empty: the bot taps `touch:<item id>` and goes back with `phone:back`. Add any other control that the steps below use when a step walks (`move`, `interact`) |
| `screens.<screen>` | no | For a screen that is not one list: `next` and `previous` when that screen uses others, or `presses`, the exact presses from the default focus to each item (`{"<item>": ["<control>"]}`), for grids, tabs and several columns |
| `events."<gameplay screen>.<item>"` | for each item of a gameplay screen | How play causes it: `steps` (route steps, or one list per device: `{"pc": [], "mobile": []}`), `timeout_s` (30) and, when a test page or scene brings it sooner, a `start` of its own |
| `states` | for each `when` of the menu flow | A list of `when` (the state keys, as in the menu flow), `steps` that play until the game is in it, `screen` where they end (the first menu when left out), `start`, `timeout_s` |
| `items."<screen>.<item>"` | for an item that opens nothing or changes something | `before` and `after`: the state keys it changes, from the design. `keep`: what a cancelled action must leave as it was. `steps`: how to use it when accepting is not enough |
| `captures.<screen>` | for a screen of `docs/platform.json` that the menu flow lacks | `on`, the screen to go to first, or `start`; then `steps`, ending in a `wait` for what must be on screen |

An entry with its own `start` that presses something begins its steps with a `wait` for what that
start shows. No step sets the state: `states` and `events` are played.

## What the routes check

| Case | Route |
|---|---|
| `screen` | The shortest way there through the menus, never through an action that undoes something; every item gets the focus, forwards and backwards; Back returns to the screen and item it came from |
| `item` | The focus reaches the item; accepting it opens its screen, with that screen's default focus and pause, or changes what `after` says |
| `undo` | The confirm is opened twice, left by its cancel item and by Back; what `keep` names has not changed |

The expectations are those of the menu flow and of this file. A route that fails has found a button
that does not do what the design says: fix the game.

## Files that are yours

Each route written carries `generated`. Edit the file and the next `forjia play cases` leaves it
alone and lists it under `kept`; delete it to have it written again. Change the menu flow or this
file and run the command again: only what changed is written.

## The captures

`forjia play screens` reads the `screens` and `profiles` of `docs/platform.json`. `hud` is the
gameplay screen when the menu flow has no `hud`. Each picture waits 0.5 s for the opening animation
(common practice). It exits 1 when a screen was not reached, a picture has another size, or a
picture is one flat colour; the old picture of a screen it could not reach is removed. `--screens`
takes only some screens and `--profile` one device.

## Cases that stay by hand

Mechanics, limits, combinations and flows need to know the game's rules. The command also lists
under `by_hand`, with what is missing, every menu case that these files do not explain; most need
one more entry here. A loading screen can pass before the bot presses anything, so its case is
always by hand.

## Errors to avoid

- **`after` copied from what the game does** → a wrong value becomes the expectation → take it from
  the design.
- **An `events` step that depends on luck** → the route wins on some runs → play a fixed seed or a
  test page that always brings the event.
- **The menu flow names an item the game does not show** → the focus never reaches it → correct
  whichever of the two is wrong, never the route.
