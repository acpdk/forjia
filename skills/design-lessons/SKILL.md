---
name: design-lessons
description: >
  Consults a sourced catalogue of design lessons from game history: patterns that worked
  (teaching through level design, telegraphed attacks, assist modes, cosmetic-only sales) and
  anti-patterns that failed (unskippable tutorials, cheap deaths, grind, pay-to-win, loot
  boxes, FOMO, saves that lose progress, crunch). Finds lessons by area and genre, backs
  decision-card options with example games, and reviews a design for anti-patterns with a
  script. Covers mechanics, levels, art, sound, animation, camera and controls. Use for "what do great games do here", "learn from the classics" or "is this a bad
  idea". Not for inventing mechanics (use mechanics-design) or prototyping (use find-the-fun).
---

# Design lessons

Bring the best of game history into every design choice and keep its known mistakes out.
Deliver lesson-backed options for the decision cards other skills ask (each with an example
game and a source), a design review in which every known error of this kind of game has its
answer, and a record of which
lessons the project applied. `assets/market.json` adds what was new in games that sold and in
games that failed, with figures, for choosing the idea itself, and what stores and studies measured
about players, for later decisions such as languages, controls or a demo. The catalogue is `assets/lessons.json`: 81 lessons in 21 areas,
each with a citation and a `verified` flag.

## When to use

- Another skill is about to ask a design decision card and needs proven options.
- The person asks "how did great games solve this", "learn from the classics", "what should
  we copy", "is this a bad idea".
- A design document, level plan or monetisation plan needs a review before it is built.
- Choosing reference games for a new project.
- A milestone review needs to check production risks (crunch, feature creep, late core).

**Not this skill:** inventing and specifying mechanics (`mechanics-design`); prototyping and
testing whether a mechanic is fun (`find-the-fun`); the detailed work each lesson points to
belongs to the skill named in its `skill` field (`level-design`, `combat-design`,
`economy-and-balancing`, `ux-onboarding`, `accessibility` and others).

## Inputs

- `game.yaml`: `genre`, `scope`, reference games if recorded.
- `.forjia/decisions.json`: read first; never re-ask a recorded card.
- The pillars from `design-pillars`; a lesson that fights a pillar loses.
- The design to review: GDD section, level plan, feature list or store plan.
- Decide yourself and say what you chose: which areas to search, the nearest genres, how many lessons to show (2–4).

## Decision points

Decision cards (`decision-cards`). Show one example game per option from the catalogue.

One-shot or phased run: ask none; take the option the brief or pillars imply, else the recommended
one, and record it with `"auto": true`. A reviewer agent or a bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which games should we learn from for this project? | three games proposed from the catalogue that match the genre, each with the lesson it teaches / your own favourite games, which I map to lessons / none: use the lessons without naming reference games | *Always*, at step 1 of a new project |
| How strict should I be with known bad ideas? | block and propose an alternative each time (the person can still keep it with a reason) / warn and let you decide each time / note them only, no prompt | at step 1, before the first review |
| How should the game make money? | sell the game at a price, no in-game purchases / in-game purchases at shown prices, cosmetics only, nothing that changes play / paid random items (loot boxes): some countries restrict them; shown with the regulator cases, and recorded in the mechanics sheet's `allowed_by_owner` (`mechanics-design`) | *Always*, before any store, currency or loot design (step 5) |
| What should the game do when the player fails? | retry fast with nothing lost (like *Super Meat Boy*) / checkpoint before each challenge with a short walk back / harsh loss on purpose, recorded as an accepted exception | at step 3 when the design has death or failure |

## Workflow

1. **Set the frame.** Read the inputs. Ask the reference-games and strictness cards. For
   proposals, run `forjia run design-lessons/lessons.py find --genre GENRE --verified-only` and pick
   three games that cover different areas.
2. **Find lessons for the decision at hand.** Map the decision to an area; run
   `forjia run design-lessons/lessons.py find --area AREA --genre GENRE --kind pattern` (add
   `--text WORDS` to narrow). The first time, read
   [reading and applying lessons](references/reading-and-applying-lessons.md).
3. **Back the card.** Pick 2–4 patterns that give really different options. Write each
   option's consequence from `how_to_apply` and add the example game in brackets. Check the
   same area's anti-patterns: an option that triggers one says so. Ask the failure card here
   when the design has death or failure.
4. **Adapt, do not copy.** Keep each lesson's reason and fit the move to this game. Drop a
   lesson whose reason does not apply; say why in one line.
5. **Monetisation gate.** Before any store, currency, loot or battle-pass design, ask the
   money card. Show the regulator sources from the `monetisation` area for the last option.
6. **Review the design.** Write `docs/design-review.json` with the game's `genres` and run
   `forjia run design-lessons/lessons.py review docs/design-review.json`: it prints every known error that
   can happen in this game. Format and rules in
   [reading and applying lessons](references/reading-and-applying-lessons.md), Reviewing a design.
7. **Answer each one**: what this game does about it, or `{"accepted": "reason"}` when the person
   keeps it (strictness answer). Where the design has the error, change the design first. Rerun
   until it exits 0.
8. **Record.** Put lesson ids in each decision's record (`decision-cards`) and keep a table
   in `docs/design-lessons.md`: lesson id, where applied, evidence.
9. **Hand off.** Send each applied lesson to the skill in its `skill` field for the
   detailed work, and to `playtesting` to confirm it works in this game.
10. **Grow the catalogue** only from primary sources (same reference, Adding a lesson); run
    `forjia run design-lessons/lessons.py check` after every edit.

## Defaults

| Item | Default | Source |
|---|---|---|
| Lessons per card | 2–4, one example game each | `decision-cards` format |
| Lessons with legal risk | show the regulator source before any choice | Belgian Gaming Commission 2018; UK DCMS 2022; FTC 2022 |
| Trust | verified entries stated plainly; unverified ones marked "(unverified)" | this catalogue |
| Strictness | block and propose an alternative | common practice |
| Reference games | three, from different areas, same genre | common practice |
| Review timing | before greybox, before store work, at each milestone | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One reference game; one-line answers; favour lessons that cost nothing to build. |
| indie | Three reference games; full review before greybox and before any store work; record lessons applied. |
| aa | Review every level plan and system spec; production lessons at each milestone; `--verified-only` for monetisation and accessibility. |
| aaa | As aa, plus review per feature team and a catalogue extension with the studio's own postmortems, each sourced and checked. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Catalogue is valid | `forjia run design-lessons/lessons.py check --json` | exit 0; ids unique; every entry sourced |
| Every known error is answered | `forjia run design-lessons/lessons.py review docs/design-review.json --json` | exit 0; each answer names what the game does, or why the person keeps the error |
| Money stance recorded | `.forjia/decisions.json` | the money card answered before store design |
| Lessons recorded | `docs/design-lessons.md` | every applied lesson has an id, place and evidence |

## Gotchas

- **Card shows five lessons** → catalogue used as a menu → keep 2–4 real options.
- **"Miyamoto said the Goomba..."** → detail beyond the source → state only the summary's
  claim; the source covers the tutorial intent, not enemy details.
- **Answers that say "avoided"** → nothing to check later → name the place, number or rule.
- **A lesson fights the pillars** → move copied without its reason → check the reason first.
- **Unverified lesson stated as fact** → trust level dropped → say "(unverified)".
- **A loot box design slips through** → store work started before the money card → step 5
  gates all store work.
- **A famous game mocked as the bad example** → tone → name the problem; the game is
  evidence.

## Resources

- [Reading and applying lessons](references/reading-and-applying-lessons.md): read at
  steps 2–4, 6–8 and 10 for fields, trust levels, card building, the design review, combinations,
  conflicts and adding a lesson.
- `scripts/market.py`: `principles` (what worked, with no names: before writing ideas), `games`
  (each game, what was new, how it went, source: to compare an idea that exists), `stores --about
  TOPIC` (figures of Steam, Epic, itch.io and studies, when that decision comes; `stores --help` lists the
  topics), `check`. Add a game or a figure to [the market file](assets/market.json) only with a page
  that says it.
- [The catalogue](assets/lessons.json): the data, each entry with its source; search it with
  `find`, never read it whole; edit only with a checked source.
- `scripts/lessons.py`: `find`, `check`, `review`; `--json`; exit 0 ok, 1 problems, 2 bad
  input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `fun-review`: cites these lessons in the core-loop card and the fun scores.
- `narrative-structure`: story shape; cutscene and branching choices.
