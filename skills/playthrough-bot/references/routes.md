# Routes

Contents: fields, touch controls, steps, policies, examples, what a route may not do.

A route is JSON in `docs/levels/routes/<level id>.json`. `forjia play validate` checks it;
`forjia play run` plays it.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `level` | yes | The level id of `docs/levels/progression.json`; `game` for a title-to-ending route. |
| `start` | yes | Where the run begins: a Godot scene (`res://...tscn`), a Unity scene name, an Unreal map (`/Game/Maps/Level01`), or a page of the built web game (`index.html?level=1`) or a local URL, or a scene of ForjIA Engine (`scenes/main.json`). Must equal the progression entry's `start`. |
| `controls` | yes | `move` (optional when no step walks: `go`, `talk`, `explore`; a menu test has none and skips calibration): the move actions (2 to 6, any order: the bot learns their directions) or `{"axis": "<2D action>"}` for an Unreal Enhanced Input axis; other keys name one control each (`interact`, `jump`). Names are the game's own: Godot input actions, Unity Input System key names (`A`, `Space`), Unreal Input Action paths, browser key names (`ArrowLeft`, `e`), actions of ForjIA Engine (an axis `steer` is `+steer` and `-steer`), `touch:<target id>` or `phone:back` ([touch controls](#touch-controls)). |
| `goal` | yes | Flat state that means finished, e.g. `{"level.complete": true}`. Checked every tick. |
| `goal_at` | no | `any` (default): win the first tick the goal holds. `end`: check the goal only after every step passed; test cases of `feature-qa` use it so a case cannot win before its checks ran. |
| `policy` | no | `scripted` (default), `explore`, `random`, `single`. |
| `timeout_s` | no | Level time limit in game seconds (300). |
| `stuck_s` | no | Seconds without getting closer before the bot tries to unstick (8). |
| `reach` | no | Distance at which a target counts as reached (1.5), in world units. |
| `allow_deaths` | no | Deaths tolerated before the run is lost (0). |
| `seed`, `frames_per_tick`, `fps` | no | Random seed (1), frames per tick (6), physics rate (60). |
| `sound` | no | `true` plays a browser game in real time and measures the sound the player hears; `false` plays it as fast as the machine can and measures none. Default: `true` for the `game` route only. When a music state (pause, game over) is not in the `game` route, one short route with `"sound": true` holds each for at least 3 s. A route with exact holds or drags sets `false`, also when its level is `game`: in real time a slow machine makes each tick longer than planned. |
| `profile` | no | Browser games: the device of `game.yaml` `game.platform.profiles` to play on, `pc` or `mobile`. Default: the first profile. |
| `resolution` | no | `"WxH"` in the device's own pixels. A browser game uses it instead of the first resolution of its profile; the other engines open a window of that size when the run draws (`--render`). |
| `generated` | no | Written by `forjia play cases`: a digest of the route. Leave it as it is; a route you edit is never written over. |
| `expected_errors` | no | Test cases only (`level` `qa.<case id>`): up to 5 texts, each part of an error the failure under test must log (the file or message, 8 characters or more, never only a prefix such as `ERROR: page:`, an error class or what a browser says of any error). Those errors do not fail the run; any other does, and so does one that never comes. |
| `action` | `single` only | The one control a `single` run presses. |

## Touch controls

A browser game opens on the screen of its profile: `pc` is a window of the profile's first
resolution (1280x720 when `game.yaml` declares none), with a mouse; `mobile` has touch and the CSS
size of the device. A phone (long side at least 1.6 times the short one) is 360 CSS pixels on its
short side, so 1080x2400 is 360x800 at 3 pixels each; a tablet has 2 pixels per CSS pixel. A
size as wide as a phone of the profile is that phone's page between the browser's bars, at the same
scale: 1080x1848 is 360x616.
`result.json` records it: `"screen": {"profile", "resolution", "viewport", "scale", "touch"}`.

The control `touch:<target id>` is a finger at that target's place on the screen (the mouse on
`pc`). The place comes from the hook `touch(id)` or from an HTML element with
`data-forjia="<target id>"` (bridge reference, Touch); list each one in `controls` like any other.

| To do this | Write |
|---|---|
| Tap | `{"press": "touch:<id>"}` |
| Hold a finger down | `{"hold": ["touch:<id>", 0.8]}` |
| Go back, on a `mobile` profile | `{"press": "phone:back"}`: the phone's own Back button or gesture, which acts once per press (bridge reference, Touch) |
| Drag from one target to another | `{"sequence": [[["touch:<from>"], 0.1], [["touch:<to>"], 0.2]]}`: the finger slides to the second without lifting, and lifts at the end |

- The place is read when the finger goes down or starts to slide, not while it rests.
- A target with no place when the finger needs it fails a `scripted` or `explore` run at that step,
  with the reason. A `random` or `single` run goes on and lists it in `untouched`.
- `phone:back` fails the step when nothing answers it, because on a phone it leaves the game.
- There is one finger: a hold with two touch controls is refused.
- `random` and `single` need no `controls.move` when a control is a touch one.

## Steps

Each step is an object with one operation; `timeout_s` and `reach` override the route's for
that step, `note` is free text.

| Step | Example | Does |
|---|---|---|
| `go` | `{"go": "npc:guide"}`, `{"go": [12, 0, 4]}` | Walks to a target id from `forjia_targets()` or a position, steering with the move controls. |
| `talk` | `{"talk": "npc:guide"}` | Walks there, presses `interact`, and keeps pressing while `dialogue.open` is true. |
| `press` | `{"press": "jump"}` | Taps a control for one tick. |
| `hold` | `{"hold": ["move_right", 1.5]}` | Holds a control for that many seconds (runs, charged jumps). A list holds several at once: `{"hold": [["move_right", "jump"], 0.4]}` is a running jump. |
| `sequence` | `{"sequence": [[["right"], 0.4], [["right", "jump"], 0.3], [["right"], 0.5]]}` | Holds one after another without letting go between them: `right` stays down through the jump. `[[], 0.2]` lets go of everything. Use it for action games and to replay recorded input; two `hold` steps release every control for a tick in between. |
| `smooth` | `{"smooth": [["right"], 1.0]}` | Browser games: holds the controls with the uneven frame times of real screens and fails when the player trembles (the speed at which it is drawn jumps between frames). Give it a clear, flat stretch; one per game is enough. |
| `response` | `{"response": ["jump", "player.state"]}`, `{"response": ["jump", "player.state", 2]}` | Presses the control and counts the game's frames until that state key changes; fails after 3, or after the number given. The key must stay still while nothing is pressed: use one that changes in the first frame of the action, its windup included. A list presses several controls at once. `result.json` keeps each count in `responses`. Godot's bridge adds one frame of its own. |
| `wait` | `{"wait": {"door.open": true}, "timeout_s": 10}` | Waits for state (a cutscene, an elevator); stuck if it never comes. |
| `expect` | `{"expect": {"quest.guide": "done"}}` | The state must already hold; otherwise the run fails at that step. |
| `capture` | `{"capture": "after-guide"}` | Saves `captures/after-guide.png`. A browser game draws that frame by itself; the other engines need `--render`. |
| `explore` | `{"explore": {"talk": ["npc:*"], "skip": ["item:decor*"]}}` | Visits every target nearest first, talks to those matching `talk`; lists the unreachable ones. |

## Policies

- `scripted`: the steps in order; proves the intended path.
- `explore`: no steps; visits every target and talks to every `npc:*`. Proves that nothing the
  level offers is unreachable and finds soft-locks the route avoided.
- `random`: random controls half the time and steering to a random target the other half; for
  `find-the-fun` rounds, not for completion.
- `single`: one control over and over (`action`); a win is a degenerate strategy. Its seeds only
  change the moment it starts: where time does not matter, ten runs say no more than one.
- `greedy`: a simple player that reads the screen. The hook `forjia_state()` answers what that
  player would press now in the key `bot.greedy`: a control name to tap it, a list to hold those
  controls for one tick, or an empty text to wait. Only the game knows it, so the game says it; the
  bot presses it and writes the log. The hook reads only what the screen shows and changes nothing.
- `rote`: plays the route's `opening` (written as a `sequence` step) whatever the screen shows,
  then plays as `greedy`.
- `fail-first`: presses what the key `bot.fail` advises, the way to lose or waste on purpose, until
  it is empty; then plays as `greedy`. Deaths of the planned part do not count for
  `allow_deaths`, nor one that lands within 3 s of its end; `[]` waits for a later one.
  An advice that is empty from the start is an error: nothing was lost on purpose.

`slips` (0 to 0.5, default 0.1, common practice) is how often these three press another control by
mistake (none, in a game with one control), so that each seed is another player. `--seeds N` plays every policy but `scripted` and
`explore` N times.

Only `scripted` and `explore` runs count in `forjia play check`.

## Example: talk, fetch, return

```json
{"level": "level-02", "start": "res://levels/level_02/level_02.tscn",
 "controls": {"move": ["move_left", "move_right", "move_forward", "move_back"],
              "interact": "interact", "jump": "jump"},
 "goal": {"level.complete": true}, "reach": 1.2,
 "steps": [{"talk": "npc:guide"}, {"expect": {"quest.fetch": "given"}},
           {"go": "item:key"}, {"press": "interact"}, {"expect": {"inventory.key": true}},
           {"talk": "npc:guide"}, {"wait": {"lift.arrived": true}, "timeout_s": 40},
           {"go": "exit:level-03"}]}
```

## What a route may not do

No step sets state, teleports, spawns, loads a checkpoint or runs a console command; the
validator refuses `set`, `teleport`, `warp`, `cheat`, `command`, `console`, `eval`, `exec`,
`call`, `spawn`, `give`, `god`, `noclip`, `kill` and `load_checkpoint`. A run in which the game
reports `debug.cheats: true` never passes. A route that cannot finish without one of these has
found a bug in the level.
