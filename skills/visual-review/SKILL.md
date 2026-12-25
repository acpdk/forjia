---
name: visual-review
description: >
  Reviews game captures against the concept art and the style bible with a vision-capable
  reviewer: odd poses, proportions that do not match the character sheet, lighting that differs
  from the concept (blown highlights, crushed shadows, wrong key light), off-style colours, an
  empty place, missing effects, and how far each capture is from its style's quality target or the AAA target. Use for "does it
  look like the concept?", "the characters look wrong", "does it look AAA?", "is the pixel art
  good enough?", lighting checks or an art sign-off. Not for whether the game feels generic
  (game-soul) or a single texture or mesh budget (the art skills' gates).
---

# Visual review

Catch what looks wrong on screen before a person sees it: a broken pose, a head too big for the
character sheet, a scene lit nothing like its concept. A script measures what numbers can show
and lays each capture beside its concept on one small sheet; a reviewer agent with vision judges
the rest against a fixed rubric and writes a verdict a script checks. The outcome is
`.forjia/visual/review.json` with a verdict per capture and rubric item, and
`forjia review visual-verdict` passing. Each capture is also scored 0 to 4 on the pillars of
the game's quality target: its style family's target (six pillars, `art-style-profiles`), or the
eight pillars of the AAA look when the brief sets `visual_target: aaa`. The verdict says how
far it is from that target.

## When to use

- After art, character, lighting or level-dressing tasks, before the reviewer accepts them.
- On the captures of bot runs (`playthrough-bot --render`) and the platform review.
- When someone says a character, pose or scene "looks off" or "does not match the concept".

**Not this skill:** whether the game reads as generic or as another game (`game-soul`); palette
alone (`forjia review palette`); silhouettes of a cast (`forjia review silhouettes`); mesh and
texture budgets (`forjia review mesh|texture`).

## Inputs

- Captures in play, not in a pose: at least one while the main action happens, so effects show.
- Captures at the resolution of the target device (`verify` step 3, `playthrough-bot` capture
  steps, `platform-profile` captures).
- Concept art in `art-source/concept/` (named after the level or character it shows, so the
  sheet pairs them), `docs/style-bible.md`, character sheets in `docs/characters/`.
- `.forjia/decisions.json`. Thresholds and sheet sizes are yours: use the defaults below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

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
   palette, writes `sheet-<name>.jpg` (capture left, concept right, about 900 visual tokens; a portrait capture is kept 960 px high so its text reads) and
   `review.json`. Verdicts of captures that did not change are kept. Add `--target T`, where T
   is the brief's `visual_target` when set, else its `style_family`: each capture also gets
   the measures the target caps (detail, value spread, saturation, colours, pixel grid) and an
   empty score per pillar. When `docs/style-references/` holds the person's reference
   captures, add `--references docs/style-references`: their measured band replaces the
   default caps.
3. **Look.** A fresh reviewer with vision opens each sheet, never the full-size capture unless
   a detail needs it, and judges the six rubric items ([rubric](references/rubric.md)): pose,
   proportions, lighting, style, world (is the place in use or empty?) and effects (does the
   game answer the player?). A pass on the last two names what it saw. With a target it also scores each pillar from 0 to 4 with the
   [style rubric](references/style-rubric.md) (the [AAA rubric](references/aaa-rubric.md) for
   `aaa`), against the written target and the person's references, never against the last
   build.
4. **Write verdicts** in `review.json`. `author` names who made the art and `reviewer` who looked:
   two different agents, or the check refuses the review. In a run the task's worker does steps 1
   and 2 and signs `author`; its reviewer does 3 and 4 and signs `reviewer`. For each item `{"result": "pass" | "fail" | "n/a",
   "where": "...", "note": "..."}`. A `fail` names where (character, body part, area of the
   frame) and what is wrong; `n/a` says why (no character in the shot). Passing lighting over a
   measured flag needs a note with the reason. Target scores go in the capture's `target.scores`:
   `{"score": 0-4 | "n/a", "evidence": "...", "gap": "..."}`; every score under 4 names what
   is missing.
5. **Check.** `forjia review visual-verdict .forjia/visual/review.json`. Every failure becomes a
   fix for the task that owns that file; after the fix, recapture and repeat from step 2. With a
   target, the envelope's `data.target` gives the percent reached and the three widest gaps:
   copy them into the task report and say them plainly (rubric, Reporting the gap).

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
| AAA cap on detail | a score of 3 or 4 needs 18% of pixels on a strong edge | six reference captures measured 21 to 31% |
| AAA cap on light and fog | a score of 3 or 4 needs a value spread of 0.55 | six reference captures measured 0.58 to 0.89 |
| Style target caps | per family: the measure and threshold in `art-style-profiles`' `style-targets.md` reference (the profile's capture check) | common practice |
| Caps with the person's references | the references' band with a 15 % margin replaces the default | the AAA margin (0.18 against 0.21) |
| Target when the brief sets none | the brief's `style_family` | this skill |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | The title screen and one capture per level. |
| indie | Start, a character close-up and the hardest light of every level; every character once. |
| aa | Plus every cutscene key frame and each character in each outfit; a second reviewer on fails. |
| aaa | Plus per-platform captures and every build compared with the last; a fail blocks the build. Every level scored against the target and the percent tracked per build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Sheets and measures | `forjia review visual CAPTURES --concept art-source/concept/` | exit 0, or every flag answered in a verdict note |
| Verdicts complete and passing | `forjia review visual-verdict .forjia/visual/review.json` | exit 0, signed by a `reviewer` who is not the `author` |
| Target scores honest | same command | exit 0: every pillar scored, each gap named, no score above the measured caps |

## Gotchas

- **The reviewer passes everything** → it judged the capture alone → it must compare with the
  concept panel and the character sheet, item by item, and say where for each fail.
- **A pose looks fine in one frame and broken in motion** → one capture hides it → capture three
  frames of the animation (start, middle, end) for characters in action.
- **Proportions drift slowly** → each capture judged against the last → judge against the
  character sheet and the concept, never against the previous build.
- **A dark level fails "darker than concept" every time** → the concept is the day version →
  pair it with a night concept, or note the variant (decision card).
- **Target scores drift up round after round** → each round judged against the last build →
  score against the written target and the anchors; same captures, camera and seed.
- **"Looks great" on a clean indie scene** → tidiness mistaken for the target → a frame with
  bare floors, one tiled material or no fog is a 1 or 2 on those pillars, however polished.
- **Pixel art scores 4 on palette from a JPEG** → compression adds colours and blurs the grid →
  capture pixel art, retro and voxel games as PNG at a whole-number scale.
- **The person's references are screenshots of another game** → the reviewer copies them →
  score the traits the references share, never their characters, places or HUD.
- **Paying again for unchanged shots** → recaptured with a new seed → keep camera, seed and
  resolution; unchanged files keep their verdicts.

## Explain to the user

"I put each screenshot next to its concept art and had a separate reviewer check poses, body
proportions, lighting and style against your style guide. The numbers catch over-bright or
crushed lighting; the reviewer catches the rest and says exactly where. It is a careful second
look, not a replacement for your own eye on the final art."

With a target: "Each screenshot also got a score from 0 to 4 on the things that make your
chosen style look its best (eight for a AAA look). The total says honestly how far we are from
that goal and which three gaps would close it fastest. Send me screenshots of the look you want
and the scores will follow your references."

## Resources

- [rubric](references/rubric.md): what to look for in each item, with the usual failures. Read at
  step 3.
- [style rubric](references/style-rubric.md): how to score any style target, the person's
  references, writing scores. Read at step 3 with a target other than `aaa`.
- [AAA rubric](references/aaa-rubric.md): the 0 to 4 scale and anchors per pillar. Read at
  step 3 when the review runs with `--target aaa`.
- `forjia review visual` and `forjia review visual-verdict`: exit 0 pass, 1 problems, 2 bad
  input, 3 Pillow missing (`forjia[images]`).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `character-design`, `character-modeling`, `animation`: the sheets and fixes for pose and
  proportion failures.
- `lighting-and-mood`, `color-grading-and-post`: fixes for lighting failures.
- `art-style-profiles`: the style family the bible follows, its target (`style-targets.md`
  reference) and the AAA target (`aaa-target.md` reference) the scores are judged against.
