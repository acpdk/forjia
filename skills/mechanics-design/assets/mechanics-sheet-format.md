# Mechanics sheet format

Copy [mechanics-sheet.json](mechanics-sheet.json) to `docs/mechanics.json` in the game project,
edit it, and run `forjia run mechanics-design/check_mechanics.py docs/mechanics.json`. One JSON object, UTF-8
(a byte-order mark is accepted), under 2 MB. Unknown keys are ignored, so add `notes` anywhere.

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | no | working title, for the reader |
| `scope` | string | yes | `jam`, `indie`, `aa` or `aaa` (from `game.yaml`); sets the verb cap and the difficulty rule |
| `status` | string | yes | `concept`, `prototype` or `production`; `production` needs every core mechanic tested |
| `pillars` | list | yes | `{"id", "name"}` copied from `docs/design.md`; ids unique |
| `verbs` | list | yes | `{"verb", "core"}`; 1–3 with `"core": true`; total ≤ cap (jam 5, indie 7, aa 10, aaa 12: common practice) |
| `mechanics` | list | yes | see below; non-empty |
| `interactions` | list | no | `{"a", "b", "result"}`: two mechanic ids and what happens when they combine; missing with 2+ mechanics warns |
| `options` | list | no | option tables, see below |
| `randomness` | list | no | `{"id", "kind", "mitigation", "notes"}` |
| `progression` | list | no | `{"id", "kind", "notes"}` |
| `rewards` | list | no | `{"id", "monetised", "random", "pay_to_win", "fake_urgency", "allowed_by_owner"}` |
| `difficulty` | object | indie+ | `modes`, `assists`, `options` (lists of strings); indie and larger need one assist or option |
| `per_device` | list | with a platform plan | `{"device", "mechanic", "change", "values"}`: one entry per sentence of the plan's `mechanics` for that device; `change` copies the sentence, `values` gives the numbers the rule has there, `mechanic` is the id when the change belongs to one |
| `notes` | string | no | anything; ignored |

## Mechanics

| Key | Type | Meaning |
|---|---|---|
| `id` | string | unique id |
| `verb` | string | a verb from `verbs` |
| `rule` | string | what the game does when the player uses the verb, with its numbers |
| `feedback` | string | what the player sees, hears or feels within a moment |
| `pillars` | list | pillar ids it serves; at least one, each must exist |
| `test` | string | `untested`, `paper`, `greybox` or `playtested` |
| `core` | boolean | `true` for the mechanic the game is built around; at least one |

## Option tables

Use one table per player choice that has numbers (weapons, wicks, classes, routes).

| Key | Type | Meaning |
|---|---|---|
| `id` | string | table name |
| `stats` | object | stat name → `"higher"` or `"lower"`: which way is better for the player |
| `choices` | list | 2–100 `{"id", "values", "trade_off"}`; `values` holds a finite number per stat |

A choice is **strictly dominated** when another choice is as good or better on every listed stat
and better on at least one; the checker fails it. Identical stats warn. List the stats the
player weighs, including cost: a weapon that is better on damage and range but costs more is
not dominated, because price is a stat.

## Randomness, progression and rewards

- `randomness[].kind`: `input` (random before the decision: a dealt hand, a generated map) or
  `output` (random after it: a hit roll, a crit). Output needs `mitigation`.
- `progression[].kind`: `skill` (the player gets better: new techniques, harder rooms) or
  `power` (the character gets stronger: stats, gear). Power with no skill entry warns.
- `rewards[]`: `pay_to_win: true` and `fake_urgency: true` always fail. `monetised: true` with
  `random: true` is a loot box and fails unless `allowed_by_owner` holds the owner's recorded
  decision (who decided, date, and the disclosure plan).

## Output

`--json` prints `{"ok", "summary", "data", "warnings", "next"}`; `data.problems` lists each
failure. Exit 0 pass, 1 problems, 2 bad input (missing file, not JSON, wrong container types,
too large or too deep).
