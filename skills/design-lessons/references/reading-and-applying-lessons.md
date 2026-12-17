# Reading and applying lessons

Contents: entry fields; trust levels; choosing lessons for a decision card; showing an
example game; reviewing a design; writing the design description; recording what was
applied; adapting instead of copying; when lessons conflict; common mistakes.

## Entry fields

Every entry in `assets/lessons.json` has:

| Field | Meaning |
|---|---|
| `id` | kebab-case name; use it in cards, reviews and records |
| `kind` | `pattern` (worked) or `anti-pattern` (failed) |
| `area` | one of 13 areas, from `onboarding` to `production` |
| `title` | the lesson in a few words |
| `summary` | what the source says, paraphrased, one or two sentences |
| `when_to_use` / `why_it_fails` | when a pattern fits; why an anti-pattern hurts |
| `how_to_apply` / `how_to_avoid` | the concrete move to make in this project |
| `examples` | games with title and year; `"verified": false` marks an illustration only |
| `source` | `citation`, usually `url`, sometimes `also` for supporting sources |
| `verified` | true when the source was opened and supports the summary |
| `genres` | genres it fits; `any` fits every genre |
| `triggers` | anti-patterns only: tags `review` matches against a design |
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
2. Run `python scripts/lessons.py find --area AREA --genre GENRE --kind pattern`.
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

1. Read the design document, level plan or feature list.
2. Translate each feature into trigger tags from the anti-patterns reference. A design
   with paid random crates gets `loot-box`; one with a 30-second unskippable intro before a
   boss gets `unskippable-cutscene` and `cutscene-before-boss-retry`.
3. Write the tags into `docs/design-review.json` (format below).
4. Run `python scripts/lessons.py review docs/design-review.json`.
5. For each problem: propose the `how_to_avoid` move as the first option, ask the strictness
   card if not already answered, and record the result.
6. Rerun until it exits 0, with every remaining anti-pattern either fixed or accepted with a
   reason.

## Writing the design description

```json
{
  "name": "Lantern Keeper, level 3",
  "genre": "platformer",
  "features": ["far-checkpoint", "escort-mission", "autosave-each-room"],
  "accepted": [
    {"id": "escort-with-weak-ai", "reason": "the escorted lantern cannot die and waits"}
  ]
}
```

- `features` is required. Tags are lowercase kebab-case; capital letters are lowered.
- Positive tags (like `autosave-each-room`) are allowed; they match nothing and appear as a
  warning so you can see a typo.
- `accepted` holds anti-patterns the person keeps on purpose, each with a reason.
- A plain list of tags also works for quick checks.

## Recording what was applied

- Each decision card answered with a lesson goes into `.forjia/decisions.json` through
  `decision-cards`; put the lesson ids in the choice text or notes
  ("lessons: respectful-assist-mode, invisible-forgiveness").
- Keep a short table in `docs/design-lessons.md`: lesson id, where it was applied (level,
  system, screen), and the evidence (playtest note, review run).
- Keep accepted anti-patterns in the design description so the next review remembers them.

## Adapting instead of copying

A lesson is a reason plus a move. Keep the reason; change the move to fit the game.

- *Super Mario Bros.* World 1-1 teaches by layout. In a narrative game, the "layout" is the
  first scene: the first choice should be safe and its result visible.
- *DOOM*'s push-forward combat removes the safe waiting strategy. In a tower defense game the
  same reason might mean rewarding early wave calls rather than removing cover.
- Assist modes in a platformer adjust speed and invincibility. In a card game the same reason
  might mean undo, a hint or a longer turn timer.

When the reason does not apply to the project, the lesson does not apply. Say so and drop it.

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
| Every review is clean | Tags were not written for risky features | Tag monetisation, saves and tutorials first |
| The same anti-pattern is flagged each run | Accepted without being recorded | Add it to `accepted` with the reason |
| An unverified lesson presented as fact | Trust level dropped | Add "(unverified)" or "common practice" |
| A lesson fights the pillars | Applied without the reason | Check the reason against the pillars first |
