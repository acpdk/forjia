# The core-loop card

Contents: why a card before code · fields · how to fill each · a weak and a strong card.

## Why a card before code

A model asked to "make it fun" writes features. The card makes it state, before any code, what
the player repeats, why that is fun, which shipped games prove it, and how it avoids the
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
| `references` | shipped games that do this loop well: `game`, `what_it_does_well`, `lessons` (catalogue ids); jam 1, indie 2, aa and aaa 3 |
| `anti_patterns` | every core anti-pattern answered: a sentence saying how the loop avoids it, or `{"accepted": "reason"}` |

The core anti-patterns are `same-loop-same-context`, `obvious-best-choice`, `flat-intensity`,
`floaty-or-laggy-controls`, `cheap-deaths-long-restarts`, `grind-as-filler` and
`unskippable-tutorial`. Add any other catalogue id the design touches.

## How to fill each

1. Copy `assets/core-loop.json`; replace every value.
2. Write `loop` from the player's hands, not the system's view: "jump the gap", not
   "the physics resolves".
3. `why_fun` names the feeling, not the feature. "Players enjoy the double jump" is a feature;
   "players enjoy saving themselves at the last moment" is a feeling.
4. Find references with `python <skills>/design-lessons/scripts/lessons.py find --area core-loop`
   (also `pacing`, `game-feel` and the genre). Each reference names the lesson it proves.
5. For each choice, if `best_when` is "always", it is not a choice: give it a cost or cut it.
6. For each anti-pattern, say the concrete move ("restart the room in under 3 s"), never
   "we will be careful".
7. Run `python scripts/fun_review.py loop docs/core-loop.json --scope SCOPE` until it exits 0.

## A weak and a strong card

| Field | Weak | Strong |
|---|---|---|
| `why_fun.text` | "Fun exploration with cool upgrades" | "Players enjoy rationing lamp oil because every detour into the dark is a bet that a secret is worth the light" |
| `choices[0].best_when` | "always useful" | "the gauge is above half, or the room shows a glowing crack" |
| `variation[0]` | "more enemies" | "after 3 loops: moths drawn to the light" |
| `progression[1]` | "level 2" | "longer corridors and the first moths; oil refills are rarer" |
| `anti_patterns.flat-intensity` | "pacing will be good" | "each floor ends in a calm lit stairwell after the darkest room" |
