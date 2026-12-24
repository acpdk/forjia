# The completion contract

Contents: full game and demo · tech demo and prototype · events · example of a weak and a strong
contract.

`docs/completion.json` is checked by `check_completion.py plan`. Every id is lower case (letters,
digits, `-`, `_`, `.`), because the game logs it.

## Full game and demo

| Field | What to write |
|---|---|
| `deliverable` | `full-game`, or `demo` (a trial too). Must match the brief |
| `starts_at` | The `game.state` where a new game begins, usually `title` |
| `arc` | `opening`, `middle` and `climax`, each with `what` happens and `at`, a progression id of `docs/core-loop.json`, in play order |
| `win.how` | What the player does to finish. Not needed with `endless` |
| `lose` | `how` and `screen` (the `game.state` after it, also in `docs/menu-flow.json`), or `none` with the reason |
| `endings` | Each with `id`, `kind`, `how`, `shows` and `after` (the `game.state` it leads to) |
| `endings[].kind` | `win`; `story` (also `resolves`: how it answers `story.question`); `run` (closes a run of an endless game); `demo` (closes a slice); `lose` (a bad ending worth a scene) |
| `story` | When the brief has a story: `question` raised in the opening, `change` at the end |
| `endless` | Only when the person asked for a game with no end: `asked` (their words) and `record` (what a run leaves) |
| `whole_game_ending` | Demo and trial: how the whole game will end, in one sentence |
| `pieces` | One entry per genre piece: `id` and `how`, or `cut` with the reason. `replaced_by` names the built piece that does a core one's job. `later` is for a demo or a trial. `from` names the game that shows it, for a genre with no list |

## Tech demo and prototype

| Field | What to write |
|---|---|
| `deliverable` | `tech-demo` or `prototype` |
| `shows` | Each thing to see working: `id`, `what`, `pass` (a number to measure or a capture to judge) |
| `question` | Prototype only: the one question it answers |

```json
{"deliverable": "tech-demo",
 "shows": [{"id": "water", "what": "waves that move a floating boat",
            "pass": "60 fps at 1920x1080 on the reference machine; the boat follows the wave"}]}
```

## Events

The game logs them through the bot hooks, when the player sees the thing, never at load time.

| Event | When |
|---|---|
| `{"event": "ending", "id": ...}` | An ending starts |
| `{"event": "piece", "id": ...}` | A genre piece happens: a new run starts after a death, the final boss appears |
| `{"event": "shown", "id": ...}` | An item of `shows` worked |

`progress` events come from the core-loop card, and `state` events from `game.state`. Set
`game.state` to the `after` state only when the ending has finished, since `play` measures how
long it stayed.

## Weak and strong

| Field | Weak | Strong |
|---|---|---|
| `win.how` | "Survive as long as possible" | a real one, *Frostpunk*, "A New Home": keep the city alive until the storm has passed |
| `arc.middle.what` | "More enemies" | *Portal*: the tests end in an incinerator, the player escapes, and the game moves from test rooms to the maintenance areas behind them |
| `endings[0].shows` | "A victory message" | *Frostpunk*: a time-lapse of the city this player built, with the decisions they took |
| `pieces[].cut` | "No time" | `<the part of this game the piece would break, and how>` |
