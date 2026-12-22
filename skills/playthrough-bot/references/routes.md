# Routes

Contents: fields, steps, policies, examples, what a route may not do.

A route is JSON in `docs/levels/routes/<level id>.json`. `forjia play validate` checks it;
`forjia play run` plays it.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `level` | yes | The level id of `docs/levels/progression.json`; `game` for a title-to-ending route. |
| `start` | yes | Where the run begins: a Godot scene (`res://...tscn`), a Unity scene name, an Unreal map (`/Game/Maps/Level01`), or a page of the built web game (`index.html?level=1`) or a local URL. Must equal the progression entry's `start`. |
| `controls` | yes | `move` (optional when no step walks: `go`, `talk`, `explore`; a menu test has none and skips calibration): the move actions (2 to 6, any order: the bot learns their directions) or `{"axis": "<2D action>"}` for an Unreal Enhanced Input axis; other keys name one control each (`interact`, `jump`). Names are the game's own: Godot input actions, Unity Input System key names (`A`, `Space`), Unreal Input Action paths, browser key names (`ArrowLeft`, `e`). |
| `goal` | yes | Flat state that means finished, e.g. `{"level.complete": true}`. Checked every tick. |
| `goal_at` | no | `any` (default): win the first tick the goal holds. `end`: check the goal only after every step passed; test cases of `feature-qa` use it so a case cannot win before its checks ran. |
| `policy` | no | `scripted` (default), `explore`, `random`, `single`. |
| `timeout_s` | no | Level time limit in game seconds (300). |
| `stuck_s` | no | Seconds without getting closer before the bot tries to unstick (8). |
| `reach` | no | Distance at which a target counts as reached (1.5), in world units. |
| `allow_deaths` | no | Deaths tolerated before the run is lost (0). |
| `seed`, `frames_per_tick`, `fps` | no | Random seed (1), frames per tick (6), physics rate (60). |
| `sound` | no | `true` plays a browser game in real time and measures the sound the player hears; `false` plays it as fast as the machine can and measures none. Default: `true` for the `game` route only. When a music state (pause, game over) is not in the `game` route, one short route with `"sound": true` holds each for at least 3 s. |
| `action` | `single` only | The one control a `single` run presses. |

## Steps

Each step is an object with one operation; `timeout_s` and `reach` override the route's for
that step, `note` is free text.

| Step | Example | Does |
|---|---|---|
| `go` | `{"go": "npc:keeper"}`, `{"go": [12, 0, 4]}` | Walks to a target id from `forjia_targets()` or a position, steering with the move controls. |
| `talk` | `{"talk": "npc:keeper"}` | Walks there, presses `interact`, and keeps pressing while `dialogue.open` is true. |
| `press` | `{"press": "jump"}` | Taps a control for one tick. |
| `hold` | `{"hold": ["move_right", 1.5]}` | Holds a control for that many seconds (runs, charged jumps). A list holds several at once: `{"hold": [["move_right", "jump"], 0.4]}` is a running jump. |
| `sequence` | `{"sequence": [[["right"], 0.4], [["right", "jump"], 0.3], [["right"], 0.5]]}` | Holds one after another without letting go between them: `right` stays down through the jump. `[[], 0.2]` lets go of everything. Use it for action games and to replay recorded input; two `hold` steps release every control for a tick in between. |
| `smooth` | `{"smooth": [["right"], 1.0]}` | Browser games: holds the controls with the uneven frame times of real screens and fails when the player trembles (the speed at which it is drawn jumps between frames). Give it a clear, flat stretch; one per game is enough. |
| `wait` | `{"wait": {"door.open": true}, "timeout_s": 10}` | Waits for state (a cutscene, an elevator); stuck if it never comes. |
| `expect` | `{"expect": {"quest.keeper": "done"}}` | The state must already hold; otherwise the run fails at that step. |
| `capture` | `{"capture": "after-keeper"}` | Saves `captures/after-keeper.png` (needs `--render`). |
| `explore` | `{"explore": {"talk": ["npc:*"], "skip": ["item:decor*"]}}` | Visits every target nearest first, talks to those matching `talk`; lists the unreachable ones. |

## Policies

- `scripted`: the steps in order; proves the intended path.
- `explore`: no steps; visits every target and talks to every `npc:*`. Proves that nothing the
  level offers is unreachable and finds soft-locks the route avoided.
- `random`: random controls half the time and steering to a random target the other half; for
  `find-the-fun` rounds, not for completion.
- `single`: one control over and over (`action`); a win is a degenerate strategy.

Only `scripted` and `explore` runs count in `forjia play check`.

## Example: talk, fetch, return

```json
{"level": "level-02", "start": "res://levels/level_02/level_02.tscn",
 "controls": {"move": ["move_left", "move_right", "move_forward", "move_back"],
              "interact": "interact", "jump": "jump"},
 "goal": {"level.complete": true}, "reach": 1.2,
 "steps": [{"talk": "npc:ferryman"}, {"expect": {"quest.oar": "given"}},
           {"go": "item:oar"}, {"press": "interact"}, {"expect": {"inventory.oar": true}},
           {"talk": "npc:ferryman"}, {"wait": {"boat.arrived": true}, "timeout_s": 40},
           {"go": "exit:far-shore"}]}
```

## What a route may not do

No step sets state, teleports, spawns, loads a checkpoint or runs a console command; the
validator refuses `set`, `teleport`, `warp`, `cheat`, `command`, `console`, `eval`, `exec`,
`call`, `spawn`, `give`, `god`, `noclip`, `kill` and `load_checkpoint`. A run in which the game
reports `debug.cheats: true` never passes. A route that cannot finish without one of these has
found a bug in the level.
