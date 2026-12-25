# Case routes

Contents: the rules every case route follows, then one pattern per case kind, then the menu
state keys.

A case route is a `playthrough-bot` route in `docs/qa/cases/<case id>.json`. Validate it with
`forjia play validate`; `qa_cases.py check --routes-only` adds the rules below. The routes of the
`screen`, `item` and `undo` cases are written by `forjia play cases` ([menu input](menu-input.md));
its `generated` key says that nobody has edited the file.

## Rules for every case

- `level` is `qa.<case id>`; `policy` is `scripted` (the default); `goal_at` is `"end"`, so the
  goal is checked once, after every step passed.
- At least one `expect` or `wait` before the first input and one after the last input
  (`press`, `hold`, `sequence`, `go`, `talk`).
- At least one key checked before the first input has a different value after the last input.
  A steady case (`undo.*`, `flow.rapid-input`) instead checks one key with the same value before
  and after.
- A case with a `state` (an item shown only then, or the focus it changes) expects those keys before
  its last input: `{"expect": {"save.exists": true}}`. No step sets state, so the route plays until
  the game is in it, and the hooks report each key as true or false.
- Leave `controls.move` out when the route never walks (`go`, `talk`, `explore`): the bot then
  skips calibration and needs no `player.position`, so menus can be tested.
- On a phone (browser games) the controls are `touch:<item or target id>`: one `press` on the item
  replaces moving the focus and accepting, and a drag is a `sequence` of two touch controls
  (`playthrough-bot`, routes). `ui.focus` stays empty, so expect `ui.screen` or the item's effect; a
  screen case on the `mobile` profile owes no focus. Back is the control `phone:back`: press it on
  each screen, and on the root one, where it must open the quit confirm and never leave the game.
- A case about a failure (a level that does not load, a save that is broken) names the error the game
  must log, in the route: `"expected_errors": ["<the file or message of this failure>"]`. Any other
  error still fails the run, and so does a run where the named one never comes.
- Expectations come from the case's `check` text: its numbers, its screens, its focus. Never
  copy what the game currently does into the expectation.

## Patterns

| Kind | Start | Steps |
|---|---|---|
| `screen` (menu) | the main scene | reach the screen from its parent; `wait` `ui.screen` and `ui.focus` (the default focus); `press` back; `wait` the back target |
| `screen` (splash, legal, loading) | the main scene | `expect` the screen; `wait` its `auto_next` screen; a second route presses accept on it and expects the same next screen. An item on it (try again after a load that failed) has its own cases |
| `item` | the main scene | reach the screen; `press` down/up until `expect` `ui.focus` names the item; `press` accept; `wait` the opened screen (or the item's effect) |
| `item` on `gameplay` | a level start | play until the event (pause button, death, level end); `wait` the screen it opens |
| `undo` | the main scene | `expect` the state the action would change (a save slot, a setting); open the confirm; `press` cancel; `press` back; `expect` the same state |
| `mechanic` | a scene that holds the mechanic | `expect` the state the rule changes (stamina, radius, speed); use the verb; `wait` or `expect` the rule's numbers |
| `limit` | the same scene | one route per limit: resource at zero (use it up first), at maximum, at a wall, during pause; `expect` that only the rule's effect happened |
| `interaction` | a scene that holds both | use both verbs in the order the result needs; `expect` the combined result |
| `flow` | the main scene | the whole flow as a player plays it; the table in the case's `check` lists each state to expect |

## Example: a mechanic case

The rule: "Sprinting doubles the speed and burns 2 stamina per second". A `hold` releases the
control when it ends, so check what the hold left behind (stamina spent) and read the doubled
speed from a `capture` or a state key the game keeps, such as `player.max_speed_seen`.

```json
{"level": "qa.mech.sprint", "start": "res://scenes/test/sprint.tscn",
 "goal_at": "end",
 "controls": {"right": "move_right", "sprint": "sprint"},
 "goal": {"stamina.amount": 96, "player.max_speed_seen": 6},
 "steps": [{"expect": {"stamina.amount": 100, "player.max_speed_seen": 3}},
           {"hold": [["move_right", "sprint"], 2.0]},
           {"expect": {"stamina.amount": 96, "player.max_speed_seen": 6}}]}
```

When a value moves every frame, expose it rounded (whole units of stamina) so an `expect` can name
it exactly.

## Example: pause freezes the world

```json
{"level": "qa.flow.pause", "start": "res://main/main.tscn", "goal_at": "end",
 "controls": {"accept": "ui_accept", "pause": "pause"},
 "goal": {"ui.screen": "gameplay", "game.paused": false},
 "steps": [{"wait": {"ui.screen": "gameplay"}, "timeout_s": 20},
           {"expect": {"game.paused": false}},
           {"press": "pause"}, {"wait": {"ui.screen": "pause", "game.paused": true}},
           {"capture": "paused"},
           {"press": "ui_accept"}, {"wait": {"ui.screen": "gameplay"}}]}
```

Add the game's clock and an enemy position to the state (`level.time`, `enemy.<id>.position`)
and expect the same values before and after a `hold` on nothing while paused, to prove time
stops.

## Menu state keys

| Key | Value |
|---|---|
| `ui.screen` | the screen id of `docs/menu-flow.json`; `gameplay` while playing |
| `ui.focus` | the focused item id; empty when nothing has focus |
| `game.paused` | true while the simulation is stopped |
| `settings.<name>` | each setting's current value, e.g. `settings.music_volume` |
| `save.<slot>` | a short summary of each save slot (level and time), for `undo` and continue |
| `<key of a when>` | true or false, for every key an item's `when` names in `docs/menu-flow.json`, on every screen |
| `app.quit_requested` | false, on every screen, until quit was confirmed, then true; in a bot run the game waits instead of closing |
