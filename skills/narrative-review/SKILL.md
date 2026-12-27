---
name: narrative-review
description: >
  Reviews game writing: a cold reader who has seen only the text says what each line means, corrects
  its language and marks what nobody would say aloud, then a fresh judge compares that with what was
  meant and scores sense, language, voice, flow, barks, choices and seven more from 0 to 4 against a
  fixed rubric; bot logs show repeated lines, long stretches without control and missing objectives.
  Use for "is the writing good?", "the dialogue makes no sense", "bad grammar", "nobody talks like
  that", "the dialogue is flat" or a story sign-off. Not for writing the lines (use dialogue-writing) or clichés and look-alikes
  (use game-soul).
---

# Narrative review

Judge whether a player can follow the writing, and then whether it is good. Three different agents do
it: the writer; a **cold reader**, who gets only the text as the player meets it and says what it
understood; and a **judge**, who compares that with what the writer meant and scores thirteen
dimensions against the [rubric](references/rubric.md). Whoever has seen the story reads what is not
on the page, so they cannot answer for the player. The outcome is
`.forjia/narrative/review.json` with `narrative_review.py verdict` passing, and
`narrative_review.py play` passing on the bot logs.

## When to use

- After dialogue, quest, cutscene-script or game-text tasks, before the reviewer accepts them.
- Before a story milestone or release: the whole game's writing at once.
- When someone says the conversations make no sense, sound like a bad translation or are flat.

**Not this skill:** writing or fixing the lines (`dialogue-writing`, `cutscene-script`,
`game-text`); clichés, banned phrases and look-alikes (`game-soul`); subtitle fit and ids alone
(`dialogue-writing` check); whether the level can be finished (`playthrough-bot`).

## Inputs

- Line tables with their `scenes.csv` (`dialogue-writing` format), cutscene scripts
  (`cutscene-script`), the game-text table (`game-text`).
- For the judge, only after the comparison (step 4): the story bible and `docs/style-bible.md`.
- Bot logs in `.forjia/bot-runs/` (one folder per run, `forjia play run --out`) with `pace`, `line`, `control` and `objective` events
  (`playthrough-bot`, bridge reference).
- `.forjia/decisions.json`. Thresholds are yours: take the defaults below and say what you chose.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How good must the writing be before we move on? Every line is understood and correct whatever the answer. | competent everywhere (floor 2) / close to the target everywhere (floor 3; more rewrite rounds) / clear and correct, the rest as it comes (floor 1) | At step 6, the first time |
| The review says a story scene runs too long without play. What do we do? | split it with a playable beat (walk-and-talk, a choice, an action) / cut lines until it fits / keep it and accept the gap (only for the ending or one turning point) | At step 7, when `play` reports a long stretch |

## Workflow

1. **Export (the writer).** `forjia run narrative-review/narrative_review.py export dialogue/ cinematics/
   --writer <who wrote it>`. It writes `.forjia/narrative/cold-read.md`: every scene in order of
   play, what is on the screen, who speaks and the words, with the reader's instructions. It refuses
   a scene with no row in `scenes.csv` and a line with no `meaning`, and leaves both columns, the
   ids and the `context` out of the page.
2. **Read cold.** Start a fresh agent on a strong model (`game-reader` in a one-shot run) with the
   text of that page as its whole prompt: no file, no story, no hint of what you hope for. It writes
   what is going on in each scene, what each line says and refers to, or `unclear`, corrects every
   language fault, and gives the spoken form of a line that is correct but nobody would say (`aloud`).
   When two people already heard talk again, the page hides the names of their last scene and the
   reader says who speaks. Keep its JSON as it came:
   `forjia run narrative-review/narrative_review.py record .forjia/narrative/cold-read.md --file <answer>`.
   Never fill in or soften an answer. The command refuses one that is incomplete or from a writer.
   In a one-shot run the orchestrator does this step: `orchestrate.py order PLAN ID --for reader`, then
   `verdict PLAN ID --by reader`.
3. **Send back what was not followed.** `forjia run narrative-review/narrative_review.py read
   .forjia/narrative/cold-read.md` lists each unclear line, each line said for no reason a player can
   tell, each language fault and, when they are more than one line in ten, those nobody would say;
   fewer are a warning. The writer rewrites them (an unclear scene whole, from its plain draft; stiff
   lines by saying the scene aloud again), exports again, and somebody new reads. A correction or a
   spoken form the writer refuses for a reason, such as somebody who talks like a book on purpose, stays
   with that reason in the column `keep`. What a third reader still cannot follow goes back to its plain
   draft, with no voice on top.
4. **Compare (the judge).** `forjia run narrative-review/narrative_review.py prepare dialogue/ cinematics/
   text/game-text.csv --out .forjia/narrative/review.json` measures the text and writes
   `comparison.md`: what the writer meant beside what the reader understood. Read it before the story
   or the bible. Write each line understood in another way than meant, each `on_screen` that explains
   its scene instead of showing it and each `keep` you disagree with in `comparison.different`
   (`"<line id>": "<the difference>"`), and sign `comparison.judge`. Each entry goes back to the writer.
5. **Score** `sense` and `language`, then `voice` from the scene read with its names hidden or, when
   there was none, from two scenes whose names you cover; then the rest in play order with the captures
   of bot runs, then the game text. For each dimension write `score` (0–4 or `"n/a"`), `evidence` (line
   ids, files, log lines) and `gap` (one concrete change), using the rubric anchors and the flags of
   `prepare`, which cap a dimension at 2.
6. **Check the verdict.** `forjia run narrative-review/narrative_review.py verdict
   .forjia/narrative/review.json --floor 2`. Ask the floor card the first time. It refuses a review
   with no complete cold read of this very text, a line still open, a reader or a judge who wrote it,
   and `sense` or `language` under 3. Each failure and each of the three widest gaps becomes a fix
   for the task that owns the file.
7. **Check play.** `forjia run narrative-review/narrative_review.py play .forjia/bot-runs/<task>/`. The bot keeps
   each line on screen as long as a player needs, at 180 words per minute, and logs that pace as a
   `pace` event (`{"event": "pace", "wpm": 180}`): the shares of time below mean nothing for a bot that
   skips text. It fails past the limits on repeats, control and objectives below. Ask the long-scene
   card when it reports a long stretch.
8. **Rewrite and repeat** from step 1 until steps 6 and 7 pass.

## Defaults

| Item | Default | Source |
|---|---|---|
| `sense` and `language` | 3 of 4 at every scope, never `n/a`, no line left open | this skill |
| Lines nobody would say aloud | at most 1 in 10; a single one never goes back | common practice |
| Names hidden | 3 of 4 lines given to who says them, else `voice` is capped | common practice |
| Floor of the other dimensions | 2 (competent) | this skill's rubric |
| Cap on a flagged dimension | 2 until the flag is fixed | this skill |
| Long spoken line | more than 25 words | common practice |
| Long lines allowed | at most 10% of spoken lines | common practice |
| Wall of text | 4 or more lines in a row by one speaker | common practice |
| Same sentence length | mean words per line of speakers with 5+ lines within 15% of each other: a hint for the judge, never a cap | common practice |
| Lopsided choices | longest option more than twice the shortest | common practice |
| Repeat window | the same line twice inside 60 s | common practice |
| Longest stretch without control | 120 s | common practice |
| Share of the run without control | at most 25% | common practice |
| In control with no objective | at most 60 s | common practice; Xbox Accessibility Guideline 109 asks that the current objective is always available |
| Reading pace of the bot | 180 words per minute, stated in the output; over 250 fails | `dialogue-writing` (BBC subtitle guideline); `visual-novel` |
| Objective text | at most 80 characters | `quest-design` default (one HUD line; common practice) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | The whole review, floor 2: one cold reader, one judge. |
| indie | The same; the cold read of each translated language too, by somebody who reads it. |
| aa | Floor 3 on voice and flow; a second judge on any score of 4; one cold read per act. |
| aaa | Floor 3; review per chapter and per localised language; scores tracked per build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Read cold | `forjia run narrative-review/narrative_review.py read .forjia/narrative/cold-read.md` | exit 0: a reader who is not a writer understood every line, corrected none and would say nearly all |
| Measures and flags | `forjia run narrative-review/narrative_review.py prepare TABLE... --out .forjia/narrative/review.json` | exit 0; every flag fixed or its dimension scored at most 2 |
| Scores complete and honest | `forjia run narrative-review/narrative_review.py verdict .forjia/narrative/review.json --floor 2` | exit 0 |
| Writing works in play | `forjia run narrative-review/narrative_review.py play .forjia/bot-runs/<task>/` | exit 0 |

## Gotchas

- **The judge finds everything clear and players do not** → it read the story or the `meaning` first →
  the cold read comes before everything.
- **The reader guesses kindly** → it was told the premise → give it the page and not one word more.
- **The writer edits `meaning` to match what was understood** → the scene loses what it needs → the
  judge reads each pair against the `purpose` of its scene.
- **The writer scores its own text 4 everywhere** → it reads intent, not text → a fresh agent
  scores, and every score quotes line ids.
- **Scores drift up** → each round judged against the last → score against the rubric anchors only.
- **A plain line is marked down for being plain** → the judge looks for quotable lines → judge voice
  over the scene, not per line.
- **Barks repeat in play although the table has variants** → the runtime picks the same one → fix the
  picker (shuffle, no immediate repeat, cooldown) in `dialogue-systems`.
- **Free roaming fails the objective check** → it has no objective → give it one, so the player always
  knows a next step.

## Resources

- [rubric](references/rubric.md): the 0–4 scale and anchors per dimension, how to write scores.
  Read at step 4, before scoring.
- `scripts/narrative_review.py`: `export`, `record`, `read` (the cold read, kept by `cold_read.py`),
  `prepare`, `verdict`, `play`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `worldbuilding-and-story`: the ludonarrative map and environmental storytelling plan.
- `game-orchestrator`: the reviewer role that runs this review in a one-shot run.
