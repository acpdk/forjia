# Editor contract

[ForjIA Editor](https://github.com/acpdk/forjia-editor) and other programs show a game by reading the files
below and asking `forjia`. Each row is a promise: `tests/test_editor_contract.py` fails when one breaks.
Other fields of these files can change at any time.

## Rules

- **Formats only grow.** A new field is optional and keeps the number in `format`. Removing a field,
  renaming it or changing what it means needs the next number, and a change in the editor first.
- A file without `format` is of format 1: games made before the number do not have it.
- A list of names below can get a new one without a new number. A program that meets
  a name it does not know still shows the rest.
- ForjIA writes these files. Another program only reads them, except `.forjia/board.json`, which is the
  editor's and ForjIA does not read.

## Files

| File | Fields |
|---|---|
| `game.yaml` | `game.name`, `game.pitch`, `engine.name` (`forjia` is ForjIA Engine); all of it in [its schema](../schemas/game.schema.json) |
| `.forjia/plan.json` | `format`, `phases`, and for each of `tasks`: `id`, `title`, `phase`, `role`, `status`, `depends`, `accept`, `attempts` |
| `docs/levels/progression.json` | `format`, and for each of `levels`, in play order: `id`, which is also the id of the task that builds it, `purpose`, `remember`, `intensity` from 0 to 1, and `start`, the scene where it begins. `remember`, `intensity` and `start` may be missing or `null`. A trial has tasks for its first levels only |
| `result.json`, at any depth under `.forjia/bot-runs/` (several routes played together share a folder) | `format`, `level`, `policy`, `passed`, `reason`, `seconds`. Its pictures are the `.png` files in `captures/` beside it. Only a run whose `policy` is `scripted` or `explore` speaks for or against its level, and only the newest of each. `level` can also be `game` (the whole game) or begin with `qa.` (a test case) |

## Names

| Field | Names |
|---|---|
| `phase` | `setup`, `design`, `prototype`, `fun-gate`, `production`, `systems`, `polish`, `release` |
| `role` | `designer`, `programmer`, `artist`, `audio`, `ui`, `qa`, `reviewer`, `guardian`, `orchestrator` (a stop of a phased run, where the person answers) |
| `status` | `todo`, `doing`, `review`, `done`, `failed`, `skipped`, `handoff` |
| `policy` | `scripted`, `explore`, `random`, `single`, `greedy`, `rote`, `fail-first` |
| `purpose` | `teach`, `develop`, `twist`, `test`, `rest`, `story` |
| stage | `kickoff`, `plan`, `design`, `fun`, `played`, `depth`, `ending`, `delivery`, `finished` |
| state of a stage | `passed`, `current`, `failing`, `pending` |
| state of a level | `passed`, `failed`, `unplayed` |

## Commands

| Command | In `data` |
|---|---|
| `forjia flow status --all --root FOLDER` | For each of `stages`, in order: `id`, `state`, and `problems` (the first 8) when it was checked. A guided game, a prototype and a tech demo have fewer stages. `ok` is false while a stage fails; an error has no `stages` |
| `forjia flow status --root FOLDER` | For each of `levels`, in play order: `id`, `state`, `reason`, `seconds` and `result`, the file of that run from the game's folder. This is ForjIA's own verdict: a program that shows it does not need to work it out from `result.json`. `seconds` and `result` are `null` without a run; `levels` is `null` while a file cannot be read |
