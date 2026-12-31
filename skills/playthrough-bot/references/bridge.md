# The bridge

Contents: hooks per engine, ForjIA Engine, touch, the protocol, recording, limits.

The bot (one brain, in `forjia`) talks to a small bridge inside the running game over a local
TCP connection. The bridge only presses input and reads three hook functions; the game decides
what they return. The bridge is never part of a release build. In a three.js game keep the hooks in
`tools/bot/`, outside `src/`, and import them only when `import.meta.env.VITE_RELEASE` is not set:
`forjia engine build --configuration release` sets it, and warns when the build still holds them.

## Hooks per engine

| Engine | Where | Shape |
|---|---|---|
| Godot 4 | Any node in the group `forjia_bot` (template: `tools/bot/forjia_bot_hooks.gd`) | `forjia_state() -> Dictionary`, `forjia_targets() -> Dictionary` (id -> Vector2/Vector3), `forjia_events() -> Array` |
| Unity 6 (Input System) | One MonoBehaviour implementing `Forjia.Bot.IForjiaBotHooks` | `ForjiaState()`, `ForjiaTargets()`, `ForjiaEvents()`; the bridge compiles only into development builds and the editor |
| Unreal 5 (Enhanced Input) | One actor implementing `IForjiaBotHooks` (C++ or Blueprint) | `GetForjiaState()`, `GetForjiaTargets()`, `GetForjiaEvents()` return JSON text; compiled out of Shipping; the module needs `Sockets`, `Networking`, `Json`, `EnhancedInput` |
| Browser (three.js or any) | `window.forjia_bot` (template: `tools/bot/forjia_bot.js`) | `state()`, `targets()`, `events()`, optional `step(frames)` for lockstep, optional `frame(dt)` for the `smooth` step: one frame as the game's own loop makes it, returning where the player's model is drawn, optional `touch(id)` for touch controls |

State keys the bot reads: `player.position` (required: `[x, y]` or `[x, y, z]`, or
`player.x`/`player.y`/`player.z`), the goal keys, `player.dead`, `dialogue.open`,
`game.state` (logged as `state` events for the audio map check), `room.id` (added to `fail`
and `stuck` events for `level-design`), and `debug.cheats` (true once any cheat or debug command
was used: the run cannot pass).

`npc.<id>.<field>` for each character (`kind`, `state`, `at`, `to`, `sees`, `clear`): the bot writes them
as one `npc` event per tick for `check_ai_run.py` (`ai-behavior-design`, checking in the game).

Menu and flow keys for the test cases of `feature-qa`, read on every screen (put the hooks in
an autoload or the main scene, not only in a level): `ui.screen` (the screen id of
`docs/menu-flow.json`, `gameplay` while playing), `ui.focus` (the focused item id),
`game.paused`, `settings.<name>` per setting, `save.<slot>` per save slot, every key an item's
`when` names in `docs/menu-flow.json`, and `app.quit_requested` (true once quit is confirmed; in a
bot run the game waits instead of closing). A route that never walks leaves out `controls.move`; the bot then skips calibration
and needs no `player.position`.

Events the game logs for the writing checks (`narrative-review play`), when the game has
dialogue or objectives:

| Event | Fields | When |
|---|---|---|
| `line` | `id` (the line table id), `speaker` | each time a dialogue line or bark starts playing |
| `pace` | `wpm` (words per minute) | once per run with dialogue: how long the harness keeps each line on screen; 180 for a review of times (`narrative-review`) |
| `control` | `player` (true or false) | when a cutscene or conversation takes control away and when it gives it back |
| `objective` | `id`, `state` (`active`, `done`, `failed`, `removed`), `text` on `active` | when an objective is shown, finished or dropped |

Event the game logs for its own rule (`signature-rule`): `rule`, with `id`, a consequence id of
`docs/signature-rule.json`, each time that consequence happens because of the player. None is
logged when a test starts the game with the rule off; those routes have the level `off.<level>`.

Events the game logs for the completion check (`game-completion`):

| Event | Fields | When |
|---|---|---|
| `ending` | `id` | an ending of `docs/completion.json` starts |
| `piece` | `id` | a genre piece of the contract happens in play |
| `shown` | `id` | tech demo and prototype: an item of `shows` worked |

## ForjIA Engine

Nothing to install or write: the program of every game has the bridge, and the hooks are what the game
already says.

| The bot reads | From |
|---|---|
| `player.position`, `player.<name>` | The entity called `player`, and its `values` |
| `game.state`, `level.complete`, `player.dead` | How the game ended: `playing`, `won` or `lost` |
| `level.name` | The level that the rules entered last; nothing in the first scene |
| Any other key, such as `dialogue.open` or `ui.screen` | The fields of `State` in `src/lib.rs`, by name: a field `open` inside a field `dialogue`. They win over the rows above |
| `menu.name`, `menu.entries`, `menu.chosen` | The open menu of the engine, its entries and the one that would be chosen. While it is open the bot reads its name as `ui.screen` and the entry as `ui.focus`: name menus and entries with the ids of `docs/menu-flow.json` |
| Targets | Every entity with a tag, as `tag:id`: `npc:guide`, `exit:door`. An `explore` route walks to all of them, so leave a pit without a tag |
| Events | What the rules emit with `world.emit` |
| Sound | The mix of `sounds.json`, measured without speakers |

- Controls are the names of `bindings.json`. An axis is two controls: `+steer` and `-steer`.
- In a menu, hold the actions of `Game::MENU_CONTROLS`, one press at a time.
- An item that the rules remove when the player touches it counts as reached.
- `--record` saves `replay.json`, an input log of what the bot pressed. Copied to `inputs/`, it proves the
  same ending with `forjia engine run --inputs` or a test, without the bot.
- A route's `start` is a scene: `scenes/main.json`. The `game` route starts at the first
  one and goes through the levels that the rules enter.

## Touch

Browser games only. A route's `touch:<target id>` control puts a finger (the mouse on a `pc`
profile) at the place of that target. Give each thing the player touches a place in one of two ways:

- **Drawn on the canvas**: `touch(id)` returns `[x, y]`, its centre now in CSS pixels of the window
  (`clientX`, `clientY`), or null when the player cannot see it. In three.js, project its world
  position with the camera and map it to the canvas rectangle, as the template does. The hook only
  reads: it never presses, selects or moves anything.
- **HTML element**: `data-forjia="<target id>"`; the finger goes to its centre while it is visible.

The bridge asks the hook first, then looks for the element. The input is real and trusted: pointer,
touch, mouse and click events reach the game as from a player, and a slide sends 12 moves spread over
the frames of its tick. If the page scrolls instead of dragging, the game gets `pointercancel` as on
a phone: set `touch-action: none` on the canvas.

**The phone's Back** (`phone:back`) goes, in this order, to:

1. the hook `back()`, when the game has one: a wrapped game gets Back from its shell and passes it to
   the same function. It returns false when the game does not take Back, and the shell would close;
2. the open modal `<dialog>`, which Chrome closes on Back;
3. the page's history: a game that pushes an entry (`history.pushState`) when it opens a screen gets
   `popstate`. Push it on the player's touch: a browser's Back skips entries added without one
   ([history intervention](https://github.com/chromium/chromium/blob/main/docs/history_manipulation_intervention.md)).

With none of them the step fails: Back would leave the game.

## Protocol

`forjia play run` listens on 127.0.0.1 with a random port and a one-time token, and starts the
game with the address (Godot: `-s bot_bridge.gd -- SCENE HOST:PORT:TOKEN`; Unity:
`-forjiaBot HOST:PORT:TOKEN -forjiaStart SCENE`; Unreal: `MAP -ForjiaBot=HOST:PORT:TOKEN`; web:
the bridge script opens the page; ForjIA Engine: `GAME bot SCENE --address HOST:PORT:TOKEN`). The bridge says hello with the token and the input actions it
knows; then each tick forjia sends the controls to hold and how many frames to advance, and the
bridge answers with the state, targets, new events and any capture. The game is paused between
ticks, so game time does not depend on the machine and a run replays the same way. A connection
without the token is refused.

Lockstep gives the game perfect frames of 1/60 s, which no screen does. A game with a fixed step
that draws the last step as it is looks steady in every bot run and trembles for the player,
because one frame holds one step and the next three. The `smooth` step plays with the frame times
of a 60 Hz screen and of a 144 Hz screen capped at 60, and fails when the player's drawn speed
changes by more than 25% between frames (common practice). Only the browser bridge has it.

The `response` step runs in every engine. It counts frames of game time, so a slow computer gives the
same number. It measures the delay of the game's own code with the inputs the bridge sends: not a gamepad,
the driver's frame queue, the screen or the speakers.

A browser page without `step(frames)` is paused and moved by its clock: timers,
`requestAnimationFrame`, `Date` and `performance.now` advance with the ticks, so a minute of play
takes seconds. CSS transitions, `Element.animate` and media files keep real time; a run that fails
on a page that waits for one is repeated in real time before it is reported (`replayed` in
`result.json`). Prefer game time for anything that changes the game's state.

## Recording

- `events.jsonl`: every action, state change, game event, stuck and the run end, in the
  bot-run format of `find-the-fun`; the route and seed replay it.
- `captures/`: `capture` steps and `_failure.png`; a browser game writes them without `--render`,
  which draws every frame and takes many times longer on a computer with no graphics card.
- Video with `--render --record`: Godot writes `replay.avi` through Movie Maker; the browser
  bridge records WebM.
- Sound with `--record`: Godot's `replay.avi` holds it. The browser bridge writes what the player hears
  to `sound-1.webm`, in real time (`sound_files` in `result.json`; one more file for each page
  load); `forjia audio report` measures it. Unity and Unreal: use the engine's own recorder in the development build.

## Limits

- One finger: a game that needs two thumbs at once cannot be played by touch yet (debt D73). Touch
  and screen profiles exist only in the browser bridge.
- `go` steers in the plane the move controls cover; height (ledges, ladders) needs `jump` or
  scripted steps.
- The Unity bridge presses keyboard keys through the Input System; games on the old Input
  Manager cannot be driven. The Unreal bridge injects Enhanced Input actions.
- The Unity and Unreal bridges work in the maintainer's own use but no automatic test runs them (debt
  D31); Godot and browser runs are tested in CI.
