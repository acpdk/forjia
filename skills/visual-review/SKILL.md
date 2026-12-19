---
name: visual-review
description: >
  Reviews game captures against the concept art and the style bible with a vision-capable
  reviewer: odd poses, proportions that do not match the character sheet, lighting that differs
  from the concept (blown highlights, crushed shadows, wrong key light), off-style colours. Use
  for "does it look like the concept?", "the characters look wrong", lighting checks or an art
  sign-off. Not for whether the game feels generic (game-soul) or a single texture or mesh
  budget (the art skills' gates).
---

# Visual review

Catch what looks wrong on screen before a person sees it: a broken pose, a head too big for the
character sheet, a scene lit nothing like its concept. A script measures what numbers can show
and lays each capture beside its concept on one small sheet; a reviewer agent with vision judges
the rest against a fixed rubric and writes a verdict a script checks. The outcome is
`.forjia/visual/review.json` with a verdict per capture and rubric item, and
`forjia review visual-verdict` passing.

## When to use

- After art, character, lighting or level-dressing tasks, before the reviewer accepts them.
- On the captures of bot runs (`playthrough-bot --render`) and the platform review.
- When someone says a character, pose or scene "looks off" or "does not match the concept".

**Not this skill:** whether the game reads as generic or as another game (`game-soul`); palette
alone (`forjia review palette`); silhouettes of a cast (`forjia review silhouettes`); mesh and
texture budgets (`forjia review mesh|texture`).

## Inputs

- Captures at the resolution of the target device (`verify` step 3, `playthrough-bot` capture
  steps, `platform-profile` captures).
- Concept art in `art-source/concept/` (named after the level or character it shows, so the
  sheet pairs them), `docs/style-bible.md`, character sheets in `docs/characters/`.
- `.forjia/decisions.json`. Thresholds and sheet sizes are yours: use the defaults below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person is done by a fresh reviewer agent or a bot run instead
(autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A capture differs from its concept on purpose (a night version, a snow level): accept it? | accept it and write the reason in the lighting note (recommended when the bible allows the variant) / repaint the concept to match / relight the scene to the concept | At step 4 when a measured lighting flag is intended |
| A character fails proportions against its sheet: fix the model or the sheet? | fix the model to the sheet (recommended) / update the sheet when the new proportions read better, then re-review every capture of that character | At step 5 |

## Workflow

1. **Captures.** Same camera, seed and resolution as earlier rounds; at least the start, a
   character close-up and the hardest lighting of each level.
2. **Prepare.** `forjia review visual CAPTURES --concept art-source/concept/` (add `--bible` if
   the bible is elsewhere). It pairs each capture with its concept (by name, else by the
   closest exposure and colour), measures exposure, contrast, colour temperature and the bible
   palette, writes `sheet-<name>.jpg` (capture left, concept right, about 900 visual tokens) and
   `review.json`. Verdicts of captures that did not change are kept.
3. **Look.** A fresh reviewer with vision opens each sheet, never the full-size capture unless
   a detail needs it, and judges the four rubric items ([rubric](references/rubric.md)): pose,
   proportions, lighting, style.
4. **Write verdicts** in `review.json`: for each item `{"result": "pass" | "fail" | "n/a",
   "where": "...", "note": "..."}`. A `fail` names where (character, body part, area of the
   frame) and what is wrong; `n/a` says why (no character in the shot). Passing lighting over a
   measured flag needs a note with the reason.
5. **Check.** `forjia review visual-verdict .forjia/visual/review.json`. Every failure becomes a
   fix for the task that owns that file; after the fix, recapture and repeat from step 2.

## Defaults

| Item | Default | Source |
|---|---|---|
| Blown highlights | more than 3% of pixels at full white | common practice |
| Crushed shadows | more than 10% of pixels at full black | common practice |
| Brighter or darker than concept | mean luminance differs by more than 0.20 (0..1) | common practice |
| Contrast | standard deviation of luminance differs by more than 0.12 | common practice |
| Colour temperature | mean red minus blue differs by more than 0.15 | common practice |
| On palette | 70% of pixels near a bible colour | `forjia review palette` |
| Sheet | each panel fits 640x360 | sized for cheap reading (Claude bills 28x28-pixel patches) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | The title screen and one capture per level. |
| indie | Start, a character close-up and the hardest light of every level; every character once. |
| aa | Plus every cutscene key frame and each character in each outfit; a second reviewer on fails. |
| aaa | Plus per-platform captures and every build compared with the last; a fail blocks the build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Sheets and measures | `forjia review visual CAPTURES --concept art-source/concept/` | exit 0, or every flag answered in a verdict note |
| Verdicts complete and passing | `forjia review visual-verdict .forjia/visual/review.json` | exit 0 |

## Gotchas

- **The reviewer passes everything** → it judged the capture alone → it must compare with the
  concept panel and the character sheet, item by item, and say where for each fail.
- **A pose looks fine in one frame and broken in motion** → one capture hides it → capture three
  frames of the animation (start, middle, end) for characters in action.
- **Proportions drift slowly** → each capture judged against the last → judge against the
  character sheet and the concept, never against the previous build.
- **A dark level fails "darker than concept" every time** → the concept is the day version →
  pair it with a night concept, or note the variant (decision card).
- **Paying again for unchanged shots** → recaptured with a new seed → keep camera, seed and
  resolution; unchanged files keep their verdicts.

## Explain to the user

"I put each screenshot next to its concept art and had a separate reviewer check poses, body
proportions, lighting and style against your style guide. The numbers catch over-bright or
crushed lighting; the reviewer catches the rest and says exactly where. It is a careful second
look, not a replacement for your own eye on the final art."

## Resources

- [rubric](references/rubric.md): what to look for in each item, with the usual failures. Read at
  step 3.
- `forjia review visual` and `forjia review visual-verdict`: exit 0 pass, 1 problems, 2 bad
  input, 3 Pillow missing (`forjia[images]`).

## Related skills

- `game-soul`: the style bible and whether the game looks like another game.
- `character-design`, `character-modeling`, `animation`: the sheets and fixes for pose and
  proportion failures.
- `lighting-and-mood`, `color-grading-and-post`: fixes for lighting failures.
- `art-style-profiles`: the style family the bible follows.
- `playthrough-bot`, `verify`: where the captures come from.

## Sources

- Luminance weights (Rec. 709): https://www.itu.int/rec/R-REC-BT.709
- Claude image tokens (28x28-pixel patches): https://platform.claude.com/docs/en/build-with-claude/vision
- Last verified: 2026-12-19.
