---
name: fun-review
description: >
  Reviews whether a game is fun to play with a fresh reviewer that did not build it: a
  core-loop card written before any code (loop, why it is fun, references, anti-patterns
  answered, a progression), play rules measured on bot logs (first action, first win, dead
  time, repetition, retry time, spikes), depth proven in play (every step, variation and
  choice reached), then ten dimensions scored 0-4 against a rubric
  backed by industry lessons. Use for "is it fun?", "it's boring", "the mechanics feel off",
  a mechanics quality gate or "avoid the classic mistakes". Not for the keep-or-kill gate
  (use find-the-fun) or writing the rules (use mechanics-design).
---

# Fun review

A model cannot feel fun, but it can apply what developers and players learned the hard way and
measure what play shows. This skill does that in three checks. Before code, a core-loop card
(`docs/core-loop.json`) states the loop, why it is fun, which shipped games prove it, and how it
avoids the anti-patterns of the `design-lessons` catalogue; `fun_review.py loop` refuses an
incomplete card, including one without a progression (the steps where the game grows: levels,
waves, unlocks, harder rules) or without ids on its choices, variations and steps. After each bot
round, `fun_review.py play` measures the logs against fixed play rules, and on the whole game
`fun_review.py depth` proves every step, variation and choice of the card happens in play, so
an impressive first screen with nothing behind it fails. Then a fresh reviewer that did not build the game scores ten dimensions against the
[rubric](references/rubric.md), citing lesson ids, and `fun_review.py verdict` checks the scores
are complete, backed by evidence, and not above what a failed rule allows. The outcome is
`.forjia/fun/review.json` with a score, evidence, gap and lessons per dimension.

## When to use

- After `design-pillars` and `mechanics-design`, before the `core-loop` code: the card.
- In every `find-the-fun` round (people or bot), alongside its measures: `play` and the scores.
- After each `polish` pass and before the final review: the whole game, same rules.
- When someone says the game is boring, repetitive, unfair or "feels off".

**Not this skill:** the keep, change or kill decision and its gate file (`find-the-fun`);
writing the rules and numbers (`mechanics-design`, `economy-and-balancing`); juice and polish
work itself (`game-feel`); the lesson catalogue (`design-lessons`); writing quality
(`narrative-review`); whether a level can be finished (`playthrough-bot`).

## Inputs

- `docs/design.md` (pillars, aesthetics, core loop) and `docs/mechanics.json`.
- `game.yaml`: `scope`, `genre`. `.forjia/decisions.json`: never re-ask a recorded card.
- Bot logs in `.forjia/bot-runs/<round>/` in the `find-the-fun` bot log format, with captures.
- The `design-lessons` catalogue, read by the script from the sibling skill folder.
- Decide yourself and say what you chose: which extra anti-patterns to answer, which captures to
  take, the review file path.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a play session, a sign-off) is done by a fresh reviewer agent
or a bot run instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which games should the core loop learn from? | the ones I propose from the lesson catalogue, each with what it does well / your favourite games, which I map to lessons / no reference games, only the lessons | *Always*, at step 2 |
| How good must the game feel before we build content? | competent everywhere (floor 2) / close to the target everywhere (floor 3; more rounds) / only nothing broken (floor 1; jam) | At step 6, the first time |
| A play rule fails on purpose (a slow horror opening, a hard boss). Keep it? | fix it to pass the rule / keep it as a recorded exception, with the reason, for this one place / change the design so the moment works another way | At step 5, when a failure looks intended |

## Workflow

1. **Read the design.** Pillars, aesthetics and loop from `docs/design.md`; rules from
   `docs/mechanics.json`. No pillars yet: run `design-pillars` first.
2. **Write the core-loop card before any code.** Copy [the example](assets/core-loop.json) to
   `docs/core-loop.json` and fill it as [the card guide](references/core-loop-card.md) says.
   Find references with `python <skills>/design-lessons/scripts/lessons.py find --area
   core-loop --genre GENRE` (also `pacing`, `game-feel`). Ask the reference-games card.
3. **Check the card.** `python scripts/fun_review.py loop docs/core-loop.json --scope SCOPE`.
   Exit 0 lets the `core-loop` task start; fix every problem first.
4. **Build and play the smallest loop.** The greybox comes from `prototype-fast` or the
   `core-loop` task; the bot plays it as `find-the-fun` says, into `.forjia/bot-runs/<round>/`.
5. **Measure play.** `python scripts/fun_review.py play .forjia/bot-runs/<round>/ --out
   .forjia/fun/review.json`. Each failed rule names its lessons and caps a dimension at 2. Ask
   the exception card when a failure looks intended; an accepted exception goes in
   `docs/design-lessons.md` with its reason and the rule stays failed for that round.
6. **Start a fresh reviewer.** An agent that did not build the loop: the `reviewer` role in a
   one-shot run, otherwise a new subagent with only this skill, the rubric, the card, the logs
   and the captures. It writes its name in `reviewer`, plays or watches a run, and scores every
   dimension with `score`, `evidence`, `gap` and `lessons`. Ask the floor card the first time.
7. **Check the verdict.** `python scripts/fun_review.py verdict .forjia/fun/review.json --floor
   2`. The three widest gaps become the candidates for the round's single change
   (`find-the-fun`, one change per round).
8. **Iterate on the loop before expanding.** Change one thing, replay, repeat from step 5 with a
   new fresh reviewer, until `play` and `verdict` pass. No levels, final art, music or story is
   built on a loop that has not passed both.
9. **Keep checking.** After each `polish` pass and before the final review, run steps 5–7 on
   the new logs; a dimension that drops is a fix for the pass that caused it.
10. **Prove the depth.** The game logs `{"event": "progress", "id": ...}` at each progression
    step, `{"event": "context", "id": ...}` when each variation first appears, and `{"event":
    "choice", "group": <choice id>, "option": ...}` (`playthrough-bot` hooks). On the full-game
    bot runs: `python scripts/fun_review.py depth docs/core-loop.json .forjia/bot-runs`. The
    delivery gate (`release-checklist`) and `forjia flow` run it too.

## Defaults

| Item | Default | Source |
|---|---|---|
| Loop steps and length | 3–5 steps, 5–300 s per pass | `design-pillars` default (common practice) |
| First action | at most 10 s after the start (median of runs) | common practice |
| First success | at most 60 s after the start | common practice |
| Longest stretch with no success, fail or choice | at most 90 s | twice the 30–45 s relax phase of the Left 4 Dead director (Booth 2009); common practice |
| Same success in a row (same `what` and room) | at most 10 | common practice; Halo varied each short loop's context (Griesemer, 2011) |
| Fail to next action | at most 5 s (median) | common practice; `instant-retry` lesson (*Super Meat Boy*) |
| Difficulty spike | a room with at least 5 fails and 3 times the median fails per room | common practice |
| Context changes in the card | jam 1, indie 2, aa 3, aaa 4 | common practice |
| Progression steps in the card | jam 3, indie 4, aa 5, aaa 6 | common practice: a game that never grows after its first minute reads as a demo |
| Depth in play | every progression step and variation logged, every choice taken two ways, 3 successes in one run, 2 kinds of success | common practice |
| Reference games in the card | jam 1, indie 2, aa and aaa 3 | common practice; `design-lessons` proposes three |
| Floor per dimension | 2 (competent) | this skill's rubric |
| Cap on a dimension whose rule failed | 2 | this skill |
| Dimensions marked n/a | at most 2 | this skill |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Card with 1 reference and 1 variation; `play` each round; the reviewer writes notes on core loop, first minute and feel and skips `verdict`. |
| indie | Full card; `play` and `verdict` at floor 2 every round and after each polish pass. |
| aa | Floor 2, and 3 on `core_loop`, `feel` and `choices`; a second reviewer on any score of 4; review per level group. |
| aaa | Floor 3; review per feature team and per level; scores tracked per build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Card before code | `python scripts/fun_review.py loop docs/core-loop.json --scope SCOPE` | exit 0 |
| Play rules | `python scripts/fun_review.py play .forjia/bot-runs/<round>/ --out .forjia/fun/review.json` | exit 0 |
| Depth in play | `python scripts/fun_review.py depth docs/core-loop.json .forjia/bot-runs` | exit 0 |
| Scores complete and honest | `python scripts/fun_review.py verdict .forjia/fun/review.json --floor 2` | exit 0, `reviewer` is not the builder |

## Gotchas

- **The builder scores its own loop 4 everywhere** → it judges the intent, not the play → a
  fresh agent scores, and every score names a log, measure or capture.
- **`why_fun` lists features** ("double jump, crafting") → the feeling was never named → write
  "players enjoy X because Y" with one aesthetic.
- **Every choice is "always good"** → no trade-off → give each option a cost or a situation
  where another wins (`interesting-decisions`).
- **Content added to fix a boring loop** → more of the same is not variety → change one thing
  in the loop and replay; content waits (`undecided-core-until-late`).
- **Variety is only new colours** → the change does not touch a decision → each `variation`
  must change what the player decides.
- **`play` passes but people are bored** → bots measure rhythm and fairness, not delight → the
  report says so; watch two or three first-time players before spending money.
- **A stunning first screen, then nothing** → the effect was built, the game was not → the
  card's progression and variations must show in play: `depth` fails until the bot reaches
  them.
- **No `success` events in the log** → the harness does not log wins → add them
  (`playthrough-bot` bridge); the round cannot pass without them.
- **A horror opening fails `first_success`** → the rule is generic → ask the exception card;
  never raise the limit for the whole game.

## Explain to the user

"Before writing code, I wrote down what the player repeats, why it should be fun, which known
games do it well, and how it avoids mistakes players have complained about for years. Then the
bot played it and a separate reviewer, who did not build it, scored ten things that make games
fun, like the first minute, choices, rhythm and fairness. The scores show what to change next,
one thing at a time, before we build levels on top."

## Resources

- [rubric](references/rubric.md): scale, anchors and lessons per dimension. Read at step 6.
- [core-loop card](references/core-loop-card.md): fields, how to fill them, weak and strong
  examples. Read at step 2.
- [example card](assets/core-loop.json) and [example review](assets/review.json): copy at
  steps 2 and 6.
- `scripts/fun_review.py`: `loop` (step 3), `play` (step 5), `verdict` (step 7); `--json`; exit
  0 pass, 1 problems, 2 bad input.

## Related skills

- `design-lessons`: the catalogue of patterns and anti-patterns the card and scores cite.
- `design-pillars`: pillars, aesthetics and the first core loop sentence.
- `mechanics-design`: the rules sheet; choices and difficulty fixes go there.
- `find-the-fun`: the keep, change or kill gate; this review feeds each round.
- `game-feel`: fixes for a low `feel` score.
- `level-design`: fixes for `pacing` and spikes found per room.
- `playthrough-bot`: the bot runs and the events the rules read.
- `game-orchestrator`: the reviewer role that runs this review in a one-shot run.

## Sources

- Hunicke, R., LeBlanc, M., Zubek, R. "MDA: A Formal Approach to Game Design and Game
  Research", AAAI Workshop on Challenges in Game AI, 2004 (the eight aesthetics):
  https://users.cs.northwestern.edu/~hunicke/MDA.pdf
- Kietzmann, L. "Half-Minute Halo: An Interview with Jaime Griesemer", Engadget, 2011-07-14:
  https://www.engadget.com/2011-07-14-half-minute-halo-an-interview-with-jaime-griesemer.html
- Alexander, L. "GDC 2012: Sid Meier on how to see games as sets of interesting decisions",
  Game Developer, 2012-03-07:
  https://www.gamedeveloper.com/design/gdc-2012-sid-meier-on-how-to-see-games-as-sets-of-interesting-decisions
- Booth, M. "The AI Systems of Left 4 Dead", Valve, AIIDE 2009:
  https://cdn.fastly.steamstatic.com/apps/valve/2009/ai_systems_of_l4d_mike_booth.pdf
- Swink, S. *Game Feel*, Morgan Kaufmann, 2008 (not opened; the `feel` anchors are common
  practice).
- Last verified: 2026-12-20.
