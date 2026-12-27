# Fun gate file format

The gate lives at `.forjia/fun-gate.json` in the game project. Copy
[fun-gate.json](fun-gate.json) (blank), fill every value, and run
`forjia run find-the-fun/check_fun_gate.py .forjia/fun-gate.json`. The router runs the same script with
`--require-passed` before any content production. One JSON object, UTF-8 (a byte-order mark is
accepted), at most 2 MB.

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | no (warns) | working title |
| `scope` | string | yes | `jam`, `indie`, `aa` or `aaa`, as in `game.yaml`; sets the tester minimum and the round time-box |
| `pillars` | list of strings | no | pillar ids from `docs/design.md`; when present, every hypothesis pillar must be one of them |
| `hypotheses` | list | yes (may be empty while open) | one entry per core loop, see below |
| `rounds` | list | yes (may be empty while open) | one entry per test round, numbered 1..n in order |
| `verdict` | string | yes | `open` (still testing), `passed` (move to vertical slice) or `killed` (stop or pivot) |
| `verdict_reason` | string | for `killed`; warns when missing on `passed` | what was learned and why |
| `mode` | string | no | `people` (default) or `bot` (one-shot runs: bot playthroughs replace testers) |
| `owner_confirmed` | boolean | yes in people mode | `true` only after the person chose the verdict on the verdict card |
| `reviewer_confirmed` | boolean | bot mode | `true` only after a fresh reviewer agent gave the verdict |
| `notes` | string | no | free text, ignored |

## Hypothesis

| Key | Type | Meaning |
|---|---|---|
| `id` | string, unique | `H1`, `H2`... |
| `loop` | string | for the reader: `core`, `session`, `meta` |
| `sentence` | string | "Players enjoy X because Y", one sentence |
| `pillars` | list of strings | pillar ids it serves; at least one hypothesis must name one |
| `aesthetics` | list of strings | for the reader: target MDA aesthetics |

## Round

| Key | Type | Meaning |
|---|---|---|
| `round` | whole number | 1 for the first round, then 2, 3... |
| `date` | string | `YYYY-MM-DD`; never earlier than the round before |
| `build` | string | `paper`, `greybox` or `engine_prototype` (placeholder art only) |
| `hypotheses` | list of strings | for the reader: hypothesis ids tested |
| `testers` | whole number | people who played; at least jam 3, indie 5, aa 8, aaa 12 (common practice) |
| `first_time_testers` | whole number | testers who had never seen the game; at least 1, at most `testers` |
| `tester_sources` | list | any of `self`, `team`, `friends_family`, `community`, `audience`, `colleagues`; `["self"]` alone means only the author played |
| `observations` | list of strings | what testers did and said, not opinions about fixes |
| `measures` | object | see below |
| `decision` | string | `keep`, `change` or `kill`; `pending` in the last round of an `open` gate, while its reviewer has not decided |
| `greedy_rule` | string | bot mode: how the greedy bot chooses, in one sentence; the skill gap and the choice shares measure that rule too |
| `change` | string, or a list of exactly one string | change rounds only: the one change the next round tests; `;` or a line break means several changes and fails |
| `reason` | string | why this decision, from the observations and measures |
| `bot_runs` | whole number | bot mode, instead of the tester keys: playthroughs; at least jam 20, indie 50, aa 100, aaa 200 (common practice). `paper` builds are refused |
| `bot_log` | string | bot mode: the JSONL file or folder the measures come from |

## Measures

Any key ending in `_rate` must be 0–1. Keys starting with `median_minutes` or `minutes_`, or
ending in `_minutes`, must be ≥ 0. The counts `explained_goal`, `asked_to_play_again` and
`finished_test` must be whole numbers no larger than `testers`. Other keys are kept for the
reader.

| Key | Meaning |
|---|---|
| `voluntary_replay_rate` | share of testers who started another go without being asked (required for `passed`) |
| `median_minutes_played` | median minutes played before stopping on their own (required for `passed`) |
| `explained_goal` | testers who could explain the goal back in their own words (required for `passed`) |
| `minutes_to_first_fun` | median minutes until the first visible fun moment (laugh, lean in, "oh!") |
| `asked_to_play_again` | testers who asked to play again after the session |
| `finished_test` | testers who finished the test level or task |
| `return_next_day_rate` | longer tests only: share who came back the next day on their own |

Bot mode measures, from `scripts/summarize_bot_runs.py` (keys with `seconds` must be ≥ 0):

| Key | Meaning |
|---|---|
| `completion_rate` | share of runs that won; 0.2–0.95 for `passed` (required) |
| `stuck_rate` | share of runs with a stuck event or a timeout, random runs apart; at most 0.1 for `passed` (required) |
| `action_variety_rate` | mean share of available actions each run used; at least 0.5 for `passed` (required) |
| `median_seconds_to_first_success` | median seconds to the first success event (required) |
| `median_seconds_played` | median run length |
| `skill_gap` | win rate of `greedy` runs minus `random` runs, -1 to 1; at least 0.1 for `passed` (required): playing well must pay off |
| `single_action_win_rate` | win rate of the action that wins most among the `single` runs (one action over and over, at least 10 runs each); at most 0.1 for `passed` (required) |
| `exploit_gain` | win rate of the better of the `rote` and `fail-first` runs minus the `greedy` one, -1 to 1; at most 0.05 for `passed` when those runs were played |
| `unbalanced_choices` | options taken in over 80% or under 5% of a choice group's picks; 0 for `passed` when the game logs choices |

Runs of the `single`, `rote` and `fail-first` policies are left out of every other measure.

## Rules for the verdict

- `passed` (people): last round decision `keep`; the three required measures in the last round;
  at least one round not tested only by the author. `--require-passed` also needs
  `owner_confirmed: true`.
- `passed` (bot): last round decision `keep`; the six required bot measures in the last round,
  inside their bands. Always warns that no person has played. `--require-passed` also needs
  `reviewer_confirmed: true`.
- `killed`: last round decision `kill` and a `verdict_reason`.
- `open`: any state; warns when the last round already decided keep or kill.
- More rounds than the time-box (jam 2, indie 4, aa 6, aaa 6; common practice) warns: ask
  whether to keep iterating.
