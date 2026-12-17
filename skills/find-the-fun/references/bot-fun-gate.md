# Bot fun gate

Contents: when, the harness, the log format, a round, the verdict, limits.

## When

`game.yaml` has `collaboration.mode: oneshot`. Nobody plays during the run, so the gate uses
bot playthroughs plus a fresh reviewer agent instead of first-time testers and the owner's card.
In guided mode use people; a bot gate never replaces people when they are available.

## The harness

The `playtest-harness` task of the plan builds it before the core loop:

- A debug readout of game state (position, health, resources, goal progress) the bot reads each
  frame: a global object for web games, an autoload or singleton in an engine.
- Named test scenes that start at useful points (first room, boss, last floor).
- A bot that plays with two policies: scripted (follows the intended route, proves the level can
  be finished) and random-with-goal (presses available actions with a bias toward the goal,
  shows what an unskilled player meets). Each run has a time limit; reaching it is a `timeout`.
- Headless runs: `forjia engine run --scene <scene> --seconds N` with the bot enabled, or
  Playwright for web builds (`web-game-playtest`).

## The log format

One JSON object per line in `.forjia/bot-runs/<round>/*.jsonl`:

| `event` | Fields | Meaning |
|---|---|---|
| `run_start` | `run`, `t`, `actions_available` | A playthrough starts; lists every action the player has. |
| `action` | `run`, `t`, `action` | The bot used an action. |
| `success` | `run`, `t`, `what` | A goal moment: secret found, enemy beaten, level part cleared. |
| `fail` | `run`, `t`, `what` | A setback: death, resource out, puzzle reset. |
| `stuck` | `run`, `t`, `where` | No progress for the harness's stuck time (common practice: 20 s). |
| `run_end` | `run`, `t`, `result` | `win`, `lose`, `quit` or `timeout`. |

`t` is seconds since the run started.

## A round

1. Run at least the scope minimum of bot playthroughs (jam 20, indie 50, aa 100, aaa 200;
   common practice), both policies.
2. `python scripts/summarize_bot_runs.py .forjia/bot-runs/<round>/ --json` gives the measures.
   `action_variety_rate` needs `actions_available` on `run_start`, and
   `median_seconds_to_first_success` needs `success` events; without them the gate cannot pass,
   so the harness must log both. Keep each round in its own folder so logs never mix.
3. Save three to five captures of typical moments (first success, a fail, the stuck places).
4. Write the round: `bot_runs`, `bot_log`, `measures`, observations from the numbers and the
   captures, then one decision: keep, change exactly one thing, or kill.

| Measure | Proxy for | Passing band (common practice) |
|---|---|---|
| `completion_rate` | Learnable but not trivial | 0.2 to 0.95 of runs win |
| `stuck_rate` | Readable spaces and goals | at most 0.1 |
| `action_variety_rate` | Every verb earns its place | at least 0.5 |
| `median_seconds_to_first_success` | Time to the first fun moment | recorded; lower is better between rounds |

## The verdict

A fresh `game-reviewer` reads the hypothesis, the measures and the captures and gives a
`round_decision`: `keep`, `change` (the one change) or `kill`. At the scope's round limit
(jam 2, indie 4, aa 6, aaa 6) without a keep, the decision is `kill`. Write `verdict`, `verdict_reason` and `reviewer_confirmed: true`, leave
`owner_confirmed: false`, and record the verdict in `.forjia/decisions.json` with `"auto": true`.
A `kill` verdict replans the core loop around the lesson; the run continues.

## Limits

Bots measure whether the loop is learnable, readable and varied. They do not feel fun. The
checker warns on every bot pass, and the one-shot report tells the person to watch two or three
first-time players before spending money on the game.
