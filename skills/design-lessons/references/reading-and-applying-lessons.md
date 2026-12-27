# Reading and applying lessons

Contents: entry fields; trust levels; choosing lessons for a decision card; showing an
example game; reviewing a design; recording what was applied; adapting instead of copying;
combining patterns; when lessons conflict; common mistakes; adding a lesson.

## Entry fields

Every entry in `assets/lessons.json` has:

| Field | Meaning |
|---|---|
| `id` | kebab-case name; use it in cards, reviews and records |
| `kind` | `pattern` (worked) or `anti-pattern` (failed) |
| `area` | one of 21 areas (`lessons.py find --help` lists them) |
| `title` | the lesson in a few words |
| `summary` | what the source says, paraphrased, one or two sentences |
| `when_to_use` / `why_it_fails` | when a pattern fits; why an anti-pattern hurts |
| `how_to_apply` / `how_to_avoid` | the concrete move to make in this project |
| `examples` | games with title and year; `"verified": false` marks an illustration only |
| `source` | `citation`, usually `url`, sometimes `also` for supporting sources |
| `verified` | true when the source was opened and supports the summary |
| `genres` | genres it fits; `any` fits every genre |
| `triggers` | anti-patterns only: the signs that the error is in a game |
| `skill` | the ForjIA skill that owns the detailed work |

The catalogue's `last_verified` date says when the sources were last checked.

## Trust levels

1. **Verified entry, verified example.** State it plainly: "Valve built each Portal chamber
   around one goal."
2. **Verified entry, unverified example.** The lesson is sourced; the game is an
   illustration. Say "for example, *Half-Life 2*'s Citadel" without claiming the source
   said so.
3. **Unverified entry.** The idea comes from a book or page not opened. Present it as
   common practice and say it is not checked: "a common level design rule (unverified)".

Never upgrade a trust level in conversation. If the person asks "is that true?", give
the citation and the trust level, nothing more.

## Choosing lessons for a decision card

1. Read the decision the other skill is about to ask (level guidance, difficulty,
   monetisation...). Map it to one or two areas.
2. Run `forjia run design-lessons/lessons.py find --area AREA --genre GENRE --kind pattern`.
   Add `--text WORDS` to narrow, `--verified-only` when the stakes are high (money,
   accessibility, legal).
3. Pick 2-4 patterns that lead to really different options. Two patterns that say the
   same thing make one option, not two.
4. Prefer lessons whose example games share the project's genre or the reference games
   the person chose.
5. Check the anti-patterns of the same area: an option that triggers one must say so in
   its consequence line.

## Showing an example game

Each option gets one example in brackets, like the card format asks: "(like *Celeste*'s
assist mode)". Rules:

- Use the game title in italics and the year when two games share a name.
- Use the example from the catalogue entry, not one from memory.
- Never show a game for an anti-pattern as a mockery of that game. Name the problem; the
  example game is evidence, not a target.
- When the example is marked unverified, keep it but drop any claim about what its
  developers said.

## Reviewing a design

Every known error that can happen in the game gets an answer, so none is passed over in silence.

1. Write `docs/design-review.json` with only `genres`: the nearest names of the catalogue
   (`lessons.py find --help`), several when it mixes them, `["any"]` when none fits (then every
   error counts). Run `forjia run design-lessons/lessons.py review docs/design-review.json`: it prints each
   error this game owes, its signs and one way out.
2. Answer each in one sentence that says what this game does about it, with the place, number or
   rule: "<room or moment> does <this> with <number>". "Avoided" is not an
   answer. When the design has the error today, change the design, then answer.
3. An error the person keeps on purpose is `{"accepted": "reason"}`: a survival game may want few
   lives, a horror game rare saves.
4. An area the game lacks goes in `not_in_game` with its reason, instead of one answer per error.
5. Rerun until it exits 0. The answers already in the `anti_patterns` of `docs/core-loop.json`
   count; do not repeat them.

```json
{
  "name": "<name from game.yaml>",
  "genres": ["platformer"],
  "answers": {
    "text-wall-tutorial": "each new rule appears alone in one room before two are mixed",
    "saves-that-lose-progress": {"accepted": "one save per run is the tension; quitting saves"}
  },
  "not_in_game": {"monetisation": "sold once, nothing to buy inside"}
}
```

The answers are promises: the workers read them, the reviewer returns work that breaks one, and
the delivery gate runs this review again beside the errors a bot can measure (`fun_review.py
play`). `--areas level-design,pacing` reviews only those areas, for a level plan;
`--areas production` is the milestone review of the team's own errors. Never accept
`paid-loot-boxes`, `purchases-by-minors-without-consent`, `deceptive-purchase-buttons` or
`locking-accounts-over-disputes` without showing the person the regulator source first: they
carry legal risk, not only design risk.

## Recording what was applied

- Each decision card answered with a lesson goes into `.forjia/decisions.json` through
  `decision-cards`; put the lesson ids in the choice text or notes
  ("lessons: respectful-assist-mode, invisible-forgiveness").
- Keep a short table in `docs/design-lessons.md`: lesson id, where it was applied (level,
  system, screen), and the evidence (playtest note, review run).

## Adapting instead of copying

A lesson is a reason plus a move. Keep the reason; change the move to fit the game.

- *Super Mario Bros.* World 1-1 teaches by layout. In a narrative game, the "layout" is the
  first scene: the first choice should be safe and its result visible.
- *DOOM*'s push-forward combat removes the safe waiting strategy. In a tower defense game the
  same reason might mean rewarding early wave calls rather than removing cover.
- Assist modes in a platformer adjust speed and invincibility. In a card game the same reason
  might mean undo, a hint or a longer turn timer.

When the reason does not apply to the project, the lesson does not apply. Say so and drop it.

## Combining patterns

At most four for one decision; more is a checklist, which belongs in the review.

- **A first hour:** `teach-through-the-first-level`, `four-step-mechanic-arc`,
  `start-facing-the-path`, `autosave-and-manual-save`.
- **A hard action game:** `telegraph-attacks`, `readable-attack-phases`, `invisible-forgiveness`,
  `instant-retry`, with `respectful-assist-mode` as the option the player sees.
- **A run-based game:** `input-randomness`, bad-luck protection, `player-chosen-challenge`.
- **Guidance in a level:** a landmark for the long goal, light and lines for the next step,
  breadcrumbs for jumps; use the lightest that works in tests.
- **A game that reads at once:** `readable-at-first-sight`, `mix-by-threat`,
  `show-where-the-player-is-going`.

## When lessons conflict

- **Immersion against clarity** (diegetic interface against colour or audio cues): keep the
  accessible version as an option; accessibility wins ties.
- **Challenge against forgiveness** (player-chosen challenge against assist modes): both
  can hold; challenge lives in optional goals, forgiveness in settings and hidden windows.
- **Pure odds against perceived fairness**: use bad-luck protection on the default
  difficulty and pure odds on an expert setting, and tell the player which is which.
- **Scope against a pattern**: at jam scope, prefer the patterns that cost nothing to build
  (start facing the path, telegraphs, instant retry) over options menus.

## Common mistakes

| Symptom | Cause | Fix |
|---|---|---|
| The card lists five lessons | Using the catalogue as a menu | Two to four, each a real option |
| "Miyamoto said..." with a detail he did not say | Example taken beyond the source | Quote only the summary's claim |
| Every answer sounds right and the game has the error | The answer names no place, number or rule | Say where it shows; the reviewer looks there |
| An unverified lesson presented as fact | Trust level dropped | Add "(unverified)" or "common practice" |
| A lesson fights the pillars | Applied without the reason | Check the reason against the pillars first |

## Adding a lesson

`verified: true` means the cited page was opened on the `last_verified` date and supports the
summary; a book or page not opened is `verified: false` and counts as common practice. Several
sources are press reports of talks: the summary only says what the report says.

1. Start from a primary source: the developer's talk, article or interview, a guideline, a
   regulator or a paper. A blog that repeats it is not enough.
2. Paraphrase what it says and nothing more. An example game it does not name gets
   `"verified": false`.
3. An anti-pattern needs signs in `triggers` that a reader can find in a design or a capture. If
   you cannot write how a game would show it, it is too vague for the catalogue.
4. Drop or merge a lesson that repeats another. Run `forjia run design-lessons/lessons.py check`.
