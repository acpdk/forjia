# Editor contract

[ForjIA Editor](https://github.com/acpdk/forjia-editor) and other programs show a game by reading the files
below and asking `forjia`. Each row is a promise: `tests/test_editor_contract.py` fails when one breaks.
Other fields of these files can change at any time.

## Rules

- **Formats only grow.** A new field is optional and keeps the number in `format`. Removing a field,
  renaming it or changing what it means needs the next number, and a change in the editor first.
- A file without `format` is of format 1: games made before the number do not have it.
- A list of names below can get a new one without a new number. A program shows a name that it does not
  know as it is, and never hides the rest.
- ForjIA writes these files. Another program only reads them, except `.forjia/board.json`, which is the
  editor's and ForjIA does not read.

## Files

| File | Fields |
|---|---|
| `game.yaml` | `game.name`, `game.pitch`, `engine.name` (`forjia` is ForjIA Engine); all of it in [its schema](../schemas/game.schema.json) |
| `.forjia/plan.json` | `format`, `phases`, and for each of `tasks`: `id`, `title`, `phase`, `role`, `status`, `depends`, `accept`, `attempts` |
| `docs/levels/progression.json` | `format`, and for each of `levels`, in play order: `id`, which is also the id of the task that builds it, `purpose`, `remember`, `intensity` from 0 to 1, and `start`, the scene where it begins, when it is known |
| `.forjia/bot-runs/<run>/result.json` | `format`, `level`, `policy`, `passed`, `reason`, `seconds` when it was played. Its pictures are the `.png` files in `captures/` beside it. A `random` or `greedy` run that loses says nothing against its level |

## Names

| Field | Names |
|---|---|
| `phase` | `setup`, `design`, `prototype`, `fun-gate`, `production`, `systems`, `polish`, `release` |
| `role` | `designer`, `programmer`, `artist`, `audio`, `ui`, `qa`, `reviewer`, `guardian`, `orchestrator` (a stop of a phased run, where the person answers) |
| `status` | `todo`, `doing`, `review`, `done`, `failed`, `skipped`, `handoff` |
| `purpose` | `teach`, `develop`, `twist`, `test`, `rest`, `story` |
| stage | `kickoff`, `plan`, `design`, `fun`, `played`, `depth`, `ending`, `delivery`, `finished` |
| state of a stage | `passed`, `current`, `failing`, `pending` |

## Commands

| Command | In `data` |
|---|---|
| `forjia flow status --all --root FOLDER` | For each of `stages`, in order: `id`, `state`, and `problems` when it was checked. `ok` is false while a stage fails; an error has no `stages` |
