# Bot fun gate

Contents: when, the harness, the log format, a round, what wins, the verdict, limits.

## When

`game.yaml` has `collaboration.mode: oneshot` or `phased`. Nobody plays during the run, so the gate uses
bot playthroughs plus a fresh reviewer agent instead of first-time testers and the owner's card.
In guided mode use people; a bot gate never replaces people when they are available.

## The harness

The `playtest-harness` task of the plan builds it before the core loop:

- A debug readout of game state (position, health, resources, goal progress) the bot reads each
  frame: a global object for web games, an autoload or singleton in an engine.
- Named test scenes that start at useful points (first room, boss, last floor).
- A bot that plays with six policies, named in `policy` on `run_start`:
  - `scripted`: follows the intended route; proves the level can be finished.
  - `random`: random-with-goal, presses available actions with a bias toward the goal; shows
    what an unskilled player meets.
  - `greedy`: a simple player that reads only what the screen shows (the debug readout minus
    hidden state) and takes the action that looks best one step ahead. The gap between its
    wins and the random wins is the skill gap: if thinking does not beat mashing, the loop has
    no mastery to offer.
  - `single`: repeats one action over and over (at least 10 runs, each with its own seed, per action
    the player decides to take, a skill included). An action that only works after another (a target
    picked, a cost earned, a turn ended) is played with the shortest fixed sequence that makes it legal, the same every time and
    chosen without reading the state; `repeats` on `run_start` names the action it is about. An
    action that is waiting for its cooldown is tried again until it works. An action
    that wins here is a degenerate strategy that empties every choice; one win in few runs is luck.
  - `rote`: plays one fixed opening whatever the screen shows, then plays as `greedy`. Try the
    openings a player would copy from a guide: the same first moves every time, in every level.
  - `fail-first`: loses, wastes or lets go on purpose at the start, wherever the rules give
    something back for it (a refill, an easier try, a catch-up bonus), then plays as `greedy`.
    When either wins more often than `greedy`, the best plan is not to play the game.
  Each run has a time limit; reaching it is a `timeout`.
- Headless runs: `forjia play run ROUTE` (`playthrough-bot`) plays any engine through its
  controls with any of the six policies and writes this log format; `--seeds
  16` plays a route 16 times, each with its own seed, side by side. `greedy`, `rote` and `fail-first`
  need the game's own knowledge, so the game's hooks advise the next control in `bot.greedy` and
  `bot.fail` (`playthrough-bot`, routes, Policies) and the bot presses it. Never write a player that
  writes this log by itself: `forjia flow` refuses evidence that its tools did not write.

## The log format

One JSON object per line in `.forjia/bot-runs/<round>/*.jsonl`:

| `event` | Fields | Meaning |
|---|---|---|
| `run_start` | `run`, `t`, `actions_available` | A playthrough starts; lists every action the player has. |
| `action` | `run`, `t`, `action` | The bot used an action. |
| `choice` | `run`, `t`, `group`, `option`, `options` | The bot picked `option` from the `options` offered in a choice (upgrade, route, card, wick). |
| `setup` | `run`, `t`, `kind`, `value` | What this run plays with, both as strings: the character, the difficulty level (`"3"`, not `3`), the starting kit. The game logs it through its hooks (`forjia_events()`), once per `kind`, when it is settled. |
| `success` | `run`, `t`, `what` | A goal moment: secret found, enemy beaten, level part cleared. |
| `fail` | `run`, `t`, `what` | A setback: death, resource out, puzzle reset. Add `room` (a room id of the level spec) so `level-design` can compare deaths with the planned intensity. |
| `stuck` | `run`, `t`, `where` | No progress for the harness's stuck time (common practice: 20 s). |
| `run_end` | `run`, `t`, `result` | `win`, `lose`, `quit` or `timeout`; `error: true` when the run broke, so it is not measured. |
| `state` | `run`, `t`, `state` | A game state begins (title, a level id, pause, ending); the audio map names the states. |
| `audio` | `run`, `t`, `kind`, `file` | `kind` `music` (with `playing` false when it stops) or `sfx` (with the `trigger` event). `check_audio_map.py` (`audio-to-engine`) proves music and sound from these. |

Other events (`step`, `calibrated`, `capture`, the game's own) may stand in the same file; the summary
counts them in `other_events`. `t` is seconds since the run started, at the moment the event happens: a harness that plays an action
whole gives each of its events its own time, never the action's start, or `retry_time` and the quiet
times of `fun-review` are wrong. `run_start` also carries `policy`, and in a `single` run may carry `repeats`; `stuck` may carry
`room` like `fail`.

## A round

1. Run at least the scope minimum of bot playthroughs (jam 20, indie 50, aa 100, aaa 200;
   common practice), split between `scripted`, `random` and `greedy`, plus at least ten `single` runs
   per available action, ten `rote` and ten `fail-first` runs (common practice). These last three do not
   count toward the minimum.
2. `forjia run find-the-fun/summarize_bot_runs.py .forjia/bot-runs/<round>/ --json` gives the measures.
   `action_variety_rate` needs `actions_available` on `run_start`, and
   `median_seconds_to_first_success` needs `success` events; without them the gate cannot pass,
   so the harness must log both. Keep each round in its own folder so logs never mix.
3. Save three to five captures of typical moments (first success, a fail, the stuck places).
4. Write the round: `bot_runs`, `bot_log`, `measures`, observations from the numbers and the
   captures, `greedy_rule`, and `decision: "pending"` with the verdict `open`: the reviewer's
   decision replaces it (keep, change exactly one thing, or kill), and the gate never passes before.

| Measure | Proxy for | Passing band (common practice) |
|---|---|---|
| `completion_rate` | Learnable but not trivial | 0.2 to 0.95 of runs win |
| `stuck_rate` | Readable spaces and goals | at most 0.1, over the `scripted` and `greedy` runs; `random` runs, which cannot read, are reported apart as `random_stuck_rate` |
| `action_variety_rate` | Every verb earns its place | at least 0.5 |
| `median_seconds_to_first_success` | Time to the first fun moment | recorded; lower is better between rounds |
| `skill_gap` | Mastery: playing well pays off | at least 0.1 (greedy wins minus random wins) |
| `single_action_win_rate` | No degenerate strategy | at most 0.1, for the action that wins most; `single_actions` lists each. An action with under 10 `single` runs says "too few runs", and the measure is left out until it has them |
| `exploit_gain` | Reading the game beats a copied opening and a planned failure | at most 0.05 (the better of `rote` and `fail-first` wins minus `greedy` wins) |
| `unbalanced_choices` | Every option is a real choice | 0 when the game logs choices (no option above 80% or below 5% of a group's picks once it has 20) |

A low skill gap is fixed in the mechanics, not the bot: add a trade-off, a readable threat or a
choice whose best answer depends on the situation (`mechanics-design`, step 5). A single-action
win means one verb solves everything: give it a cost or a counter. An unbalanced choice gets a
trade-off or is cut. An exploit that pays loses its reward: the opening meets a situation it does
not fit, or failing gives back less than it costs.

A measure of balance also measures the bot. Read `share_by_policy` of an unbalanced choice, and the
`greedy_rule`, before the game is changed: an option that only the greedy runs take, because its rule
always puts that one first, is a flaw of the rule. Correct the rule, or play a second greedy bot that chooses
by another one, and change the game only for what both show.

## What wins

`unbalanced_choices` counts picks. An option taken as often as the others can still win or lose the run,
so read `win_rates` too when the game has upgrades, characters or difficulty levels:

- `options`: greedy runs that took the option the first time it was offered against those that left it,
  with `gain` (the difference in win rate) and `verdict`: `stronger` or `weaker` when the 95% interval
  leaves out zero, `no clear difference`, or `too few runs` (under 20 on a side; common practice).
  Runs are compared with others that were offered as many options.
- `setups`: the win rate of each character, difficulty level or kit, one policy at a time. Play the same
  number of runs of every combination. Characters should come close; difficulty levels should fall in
  order.

Play a round apart for `options`, in its own folder, and take only `win_rates` from it: the comparison is
fair only when chance picks the option (a rule that takes healing when it is hurt makes healing look weak),
and chance would spoil `skill_gap` and `unbalanced_choices` of the round of the gate. In that round
`bot.greedy` picks among the offered options at random and plays the rest as always. The hook is read
every tick, so it keeps its pick until the choice is made. It draws from a source that differs in each
run: with a fixed seed of the game every run picks the same.

The bridge of ForjIA Engine sends only the name, the entity and the place of an event, so a game made with
it logs neither `choice` nor `setup`, and `win_rates` stays empty.

Before you change a number:

- Read the interval, not the rate. 40 runs that win half of the time leave about 15 points on each side,
  so two characters 10 points apart may be equal.
- `no clear difference` does not prove that two are equal. A run that left an option may take it at a later
  offer, which makes a real gain look smaller.
- With 20 options, one looks strong or weak by luck alone. Play the ones with a verdict again with other
  seeds, and change what both rounds show.
- An option may win less and be worth keeping, because it changes how the run plays. Raise it until it is
  a real choice; do not make them all equal.

No gate fails on `win_rates`: which gap is right is a design decision.

## The verdict

A fresh `game-reviewer` reads the hypothesis, the measures and the captures and gives a
`round_decision`: `keep`, `change` (the one change) or `kill`. At the scope's round limit
(jam 2, indie 4, aa 6, aaa 6) without a keep, the decision is `kill`. Write `verdict`, `verdict_reason` and `reviewer_confirmed: true`, leave
`owner_confirmed: false`, and record the verdict in `.forjia/decisions.json` with `"auto": true`.
A `kill` verdict replans the core loop around the lesson; the run continues.

## Limits

Bots measure whether the loop is learnable, readable, varied, rewards skill and has no
degenerate strategy. They do not feel fun. The
checker warns on every bot pass, and the one-shot report tells the person to watch two or three
first-time players before spending money on the game.
