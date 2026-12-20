---
name: design-lessons
description: >
  Consults a sourced catalogue of design lessons from game history: patterns that worked
  (teaching through level design, telegraphed attacks, assist modes, cosmetic-only sales) and
  anti-patterns that failed (unskippable tutorials, cheap deaths, grind, pay-to-win, loot
  boxes, FOMO, saves that lose progress, crunch). Finds lessons by area and genre, backs
  decision-card options with example games, and reviews a design for anti-patterns with a
  script. Use for "what do great games do here", "learn from the classics" or "is this a bad
  idea". Not for inventing mechanics (use mechanics-design) or prototyping (use find-the-fun).
---

# Design lessons

Bring the best of game history into every design choice and keep its known mistakes out.
Deliver lesson-backed options for the decision cards other skills ask (each with an example
game and a source), a design review that flags anti-patterns by script, and a record of which
lessons the project applied. The catalogue is `assets/lessons.json`: 73 lessons in 16 areas,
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
- Decide yourself and say what you chose: which areas to search, which trigger tags describe
  each feature, how many lessons to show (2–4).

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option. Show one example game per option from the catalogue.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which games should we learn from for this project? | three games proposed from the catalogue that match the genre, each with the lesson it teaches / your own favourite games, which I map to lessons / none: use the lessons without naming reference games | *Always*, at step 1 of a new project |
| How strict should I be with known bad ideas? | block and propose an alternative each time (the person can still keep it with a reason) / warn and let you decide each time / note them only, no prompt | at step 1, before the first review |
| How should the game make money? | sell the game at a price, no in-game purchases / in-game purchases at shown prices, cosmetics only, nothing that changes play / paid random items (loot boxes): some countries restrict them; shown with the regulator cases, and recorded in the mechanics sheet's `allowed_by_owner` (`mechanics-design`) | *Always*, before any store, currency or loot design (step 5) |
| What should the game do when the player fails? | retry fast with nothing lost (like *Super Meat Boy*) / checkpoint before each challenge with a short walk back / harsh loss on purpose, recorded as an accepted exception | at step 3 when the design has death or failure |

## Workflow

1. **Set the frame.** Read the inputs. Ask the reference-games and strictness cards. For
   proposals, run `python scripts/lessons.py find --genre GENRE --verified-only` and pick
   three games that cover different areas.
2. **Find lessons for the decision at hand.** Map the decision to an area; run
   `python scripts/lessons.py find --area AREA --genre GENRE --kind pattern` (add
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
6. **Review the design.** Translate features into trigger tags from
   [anti-patterns by area](references/anti-patterns-by-area.md); write
   `docs/design-review.json`; run `python scripts/lessons.py review docs/design-review.json`.
7. **Act on each flag.** Follow the strictness answer: block with the `how_to_avoid` move as
   the first option, warn, or note. Kept anti-patterns go in `accepted` with a reason. Rerun
   until it exits 0.
8. **Record.** Put lesson ids in each decision's record (`decision-cards`) and keep a table
   in `docs/design-lessons.md`: lesson id, where applied, evidence.
9. **Hand off.** Send each applied lesson to the skill in its `skill` field for the
   detailed work, and to `playtesting` to confirm it works in this game.
10. **Grow the catalogue** only from primary sources, with
    [sources and further reading](references/sources-and-further-reading.md); run
    `python scripts/lessons.py check` after every edit.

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
| jam | One reference game; review only onboarding, difficulty and save tags; favour lessons that cost nothing to build. |
| indie | Three reference games; full review before greybox and before any store work; record lessons applied. |
| aa | Review every level plan and system spec; production lessons at each milestone; `--verified-only` for monetisation and accessibility. |
| aaa | As aa, plus review per feature team and a catalogue extension with the studio's own postmortems, each sourced and checked. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Catalogue is valid | `python scripts/lessons.py check --json` | exit 0; ids unique; every entry sourced |
| Design has no unhandled anti-pattern | `python scripts/lessons.py review docs/design-review.json --json` | exit 0; every hit fixed or accepted with a reason |
| Money stance recorded | `.forjia/decisions.json` | the money card answered before store design |
| Lessons recorded | `docs/design-lessons.md` | every applied lesson has an id, place and evidence |

## Gotchas

- **Card shows five lessons** → catalogue used as a menu → keep 2–4 real options.
- **"Miyamoto said the Goomba..."** → detail beyond the source → state only the summary's
  claim; the source covers the tutorial intent, not enemy details.
- **Every review is clean** → risky features were never tagged → tag money, saves, tutorials,
  cutscenes and failure first.
- **The same flag every run** → kept but not recorded → add it to `accepted` with a reason.
- **A lesson fights the pillars** → move copied without its reason → check the reason first.
- **Unverified lesson stated as fact** → trust level dropped → say "(unverified)".
- **A loot box design slips through** → store work started before the money card → step 5
  gates all store work.
- **A famous game mocked as the bad example** → tone → name the problem; the game is
  evidence.

## Explain to the user

"I checked your design against a list of lessons from well-known games: ideas that worked,
like teaching through the first level, and mistakes that hurt games, like loot boxes or saves
that lose progress. Each lesson comes with the game it comes from and a source. Where your
design matched a known mistake, I suggested a fix; anything you chose to keep is written down
with your reason."

## Resources

- [Reading and applying lessons](references/reading-and-applying-lessons.md): read at
  steps 2–4 and 6–8 for fields, trust levels, card building, the design description format
  and conflicts.
- [Patterns by area](references/patterns-by-area.md): read at steps 1–3 for the patterns
  per area and useful combinations.
- [Anti-patterns by area](references/anti-patterns-by-area.md): read at steps 6–7 for why
  each fails, the trigger tags and accepted exceptions.
- [Sources and further reading](references/sources-and-further-reading.md): read when the
  person asks "is that true?", and at step 10 to add a lesson.
- [The catalogue](assets/lessons.json): the data; edit only with a checked source.
- `scripts/lessons.py`: `find`, `check`, `review`; `--json`; exit 0 ok, 1 problems, 2 bad
  input.

## Related skills

- `mechanics-design`: invents and specifies mechanics; this skill backs its options.
- `find-the-fun`: prototypes and tests whether a mechanic is fun.
- `fun-review`: cites these lessons in the core-loop card and the fun scores.
- `design-pillars`: the pillars every lesson is checked against.
- `level-design`: guidance, gating, pacing and environmental storytelling in detail.
- `combat-design`: telegraphs, attack phases and difficulty numbers.
- `economy-and-balancing`: currencies, sinks, loot and monetisation numbers.
- `ux-onboarding`: the first hours and teaching plan.
- `narrative-structure`: story shape; cutscene and branching choices.
- `accessibility`: the full guideline checklist behind the accessibility lessons.
- `playtesting`: proves a lesson works in this game.
- `decision-cards`: how every question here is asked and recorded.

## Sources

The catalogue cites each source per lesson; the main ones are:

- Developer accounts: Miyamoto on World 1-1 (Game Developer, 2015); Hayashida on
  kishōtenketsu (Nintendo Life, 2012); Valve on Portal test chambers (Game Informer, 2010)
  and on the Half-Life 2 design process (GDC slides); Team Meat's *Super Meat Boy*
  postmortem (Game Developer, 2011); id Software, GDC 2018; Miyazaki (Game Informer, 2011).
- Research: Chen, "Flow in Games", CACM 2007; Zagal, Björk, Lewis, "Dark Patterns in the
  Design of Games", FDG 2013.
- Regulators and platforms: Belgian Gaming Commission ruling (PC Gamer, 2018-04-25); UK
  DCMS loot box response (2022-07-17); FTC Epic Games settlements (2022-12-19); App Store
  guideline 3.1.1 (PC Gamer, 2017-12-21).
- Accessibility: Game Accessibility Guidelines (basic and intermediate tiers); Naughty Dog
  on *The Last of Us Part II* (PlayStation Blog, 2020).
- Full list with URLs: [sources and further reading](references/sources-and-further-reading.md).
- Last verified: 2026-12-17. Not verified, and marked `verified: false`: the World of Warcraft
  rest-system article, the book-based lessons (Rogers, Adams and Dormans, Hodent) and
  `unfair-hitboxes` (common practice; only its *Celeste* fix is sourced).
