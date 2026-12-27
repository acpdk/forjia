# The core-loop card

Contents: why a card before code · fields · how to fill each · a weak and a strong card.

## Why a card before code

A model asked to "make it fun" writes features. The card makes it state, before any code, what
the player repeats, why that is fun, which shipped games do each part of it well, and how it avoids the
mistakes players have complained about for decades. `fun_review.py loop` refuses an
incomplete card, and the `core-loop` task waits for it.

## Fields

| Field | What to write |
|---|---|
| `game`, `scope` | as in `game.yaml` |
| `pillars` | the pillar ids from `docs/design.md` |
| `loop` | 3–5 objects `{"step", "verb"}`: what the player does, in order, until the loop closes |
| `loop_seconds` | how long one pass takes (5–300 s) |
| `why_fun` | `text` ("players enjoy X because Y"), one `pillar`, one MDA `aesthetic` |
| `first_minute` | `plan`, `first_action_s` (at most 10), `first_success_s` (at most 60) |
| `choices` | each choice in the loop: `id`, `tradeoff`, `best_when`, `feedback`; the game logs `{"event": "choice", "group": <id>, "option": ...}` |
| `variation` | context changes with `id`, `after_loops` and `change`: jam 1, indie 2, aa 3, aaa 4; the game logs `{"event": "context", "id": <id>}` when each first appears |
| `progression` | the steps where the game grows (a level, a wave, an unlock, a harder rule), each with `id` and `change`: jam 3, indie 4, aa 5, aaa 6; the game logs `{"event": "progress", "id": <id>}` when the player reaches each |
| `questions` | what the player wants to find out, each with `id`, `ask` (their question, ending in "?"), `answer`, and the `progression` ids where it `opens` and `closes`; at every step but the last one is open. The game logs `{"event": "question", "id": <id>, "state": "open"}` when the player first meets what makes them wonder, and `"closed"` when the game answers |
| `references` | shipped games that do a part of this loop well, never the game this one follows: `game`, `what_it_does_well`, `lessons` (catalogue ids); jam 1, indie 2, aa and aaa 3 |
| `anti_patterns` | every core anti-pattern answered: a sentence saying how the loop avoids it, or `{"accepted": "reason"}` |

The core anti-patterns are `same-loop-same-context`, `obvious-best-choice`, `flat-intensity`,
`floaty-or-laggy-controls`, `cheap-deaths-long-restarts`, `grind-as-filler` and
`unskippable-tutorial`. Add any other catalogue id the design touches.

## How to fill each

1. Copy `assets/core-loop.json`; replace every value.
2. Write `loop` from the player's hands, not the system's view: "jump the gap", not
   "the physics resolves".
   The loop passes through the decision of `docs/signature-rule.json`, and that decision is one of
   the `choices`: a loop without it is the genre's.
3. `why_fun` names the feeling, not the feature. "Players enjoy the double jump" is a feature;
   "players enjoy saving themselves at the last moment" is a feeling.
4. Find references with `python <skills>/design-lessons/scripts/lessons.py find --area core-loop`
   (also `pacing`, `game-feel` and the genre). Each reference names the lesson it proves.
   A reference teaches how well a part is done; it never gives the loop its idea.
5. For each choice, if `best_when` is "always", it is not a choice: give it a cost or cut it.
6. For each anti-pattern, say the concrete move ("restart the room in under 3 s"), never
   "we will be careful".
7. Write `questions` from what the player sees, not from the plot: people wonder about a gap in
   something they half understand, so show enough to make them ask, and answer at a later step. A
   question may be about a rule ("what does this lever undo?") as well as a story.
8. Run `python scripts/fun_review.py loop docs/core-loop.json --scope SCOPE --curiosity` until it
   exits 0.

## A weak and a strong card

The strong column reads a shipped game, *Balatro* (2024), as a card. Learn how exact it is; never
take its theme or its rules.

| Field | Weak | Strong |
|---|---|---|
| `why_fun.text` | "Fun cards with cool upgrades" | "Players enjoy bending a poker hand because each joker makes the same cards worth something else" |
| `choices[0].best_when` | "always useful" | "the hand already holds a pair and one discard is left" |
| `variation[0]` | "more enemies" | "every third round: a boss that switches one rule off" |
| `progression[1]` | "level 2" | "higher targets and the first shop packs; hands stay the same number" |
| `anti_patterns.flat-intensity` | "pacing will be good" | "each round ends in a quiet shop with no clock after the tightest hand" |
