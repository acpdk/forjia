---
name: cutscene-script
description: >
  Writes cutscene and story-scene scripts for games in Fountain screenplay format: picks the most
  playable form for each moment (walk-and-talk, playable scene, interactive cutscene, in-engine
  cutscene), gives every scene a goal and a skip rule, keeps player control loss short and ties
  every line to the dialogue line table by id. Use for a cutscene, story scene, cinematic script,
  intro or ending scene, or "write the script". Not for camera and shots (use storyboard-and-previs
  or cinematics-and-camera) or the lines of an ordinary conversation (use dialogue-writing).
---

# Cutscene script

Delivers one `.fountain` script per story scene group (`cinematics/scripts/<act>.fountain`) and
the line table of its scenes (`cinematics/lines.csv`, `dialogue-writing` format), in
the plain-text screenplay format Fountain with ForjIA notes for the game: what each speaker wants,
whether the scene can be skipped, when the player has control, playable beats and a line id on
every line. `check_script.py` proves every scene has a goal and a skip rule, every line is in the
line table with the same speaker and text, and no stretch without control runs too long. The
storyboard, camera and voice teams work from this file.

## When to use

- The game needs an intro, a story scene, a reveal, a boss introduction or an ending scene.
- A storyboard or cinematic is about to start and there is no script.
- Players skip the story, or scenes take control away for too long.

**Not this skill:** shot lists, framing and animatics (`storyboard-and-previs`); in-engine
cameras and sequencers (`cinematics-and-camera`); ordinary conversations and barks
(`dialogue-writing`); the plot and the endings (`worldbuilding-and-story`, `endings`).

## Inputs

1. The story bible (turning points, cast) and the story graph node the scene belongs to.
2. The dialogue line table and its `scenes.csv` (`dialogue-writing`) and voice sheets, if they exist:
   they say what the player already knows when the scene starts.
3. `game.yaml`: `scope`, whether lines are voiced; `docs/style-bible.md` (writing voice).
4. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should story scenes play? | mostly playable: characters talk while you walk or act, short cutscenes only for big moments / mostly cutscenes, short and skippable (more camera and animation work) / almost no scenes: the story is told by the world and short lines | *Taste.* *Always*, before step 2 |
| Can players skip story scenes? | yes, every scene, with a short recap where needed / yes, except the first time the ending plays / no (only for a very short game) | before step 3 |
| A scene needs more time without control than the limit. What do we do? | split it with a playable beat (a walk, a choice, an action) / cut lines / keep it (only for the opening or the ending) | at step 6, when the check reports it |

## Workflow

1. **List the scenes** from the story graph and the bible's turning points: one row per scene in
   `cinematics/scenes.csv` (`dialogue-writing` format): what is on screen, what the player already
   knows, and what changes in it, as you would tell a friend. A scene where nothing changes is cut or
   merged.
2. **Pick the form** per scene with the scene-style card and the forms table in
   [forms and pacing](references/forms-and-pacing.md): the most playable form that still lands
   the moment. Write the reason for each non-playable scene in its goal note.
3. **Write the scene** from `assets/scene.fountain`: heading, `[[goal: ...]]` (what each speaker
   wants), `[[skip: ...]]` (skip card), `[[control: ...]]`, action lines in present tense, cues
   and lines. Start late and end early, once the player knows who is there and what they want. Write
   the lines with the steps of `dialogue-writing`: a plain draft in the game's
   language, read as somebody who knows nothing, said aloud, voice last, then proofread. An image can
   carry a feeling; a fact the player needs later is also said in words.
4. **Mark play.** Put `[[interactive: ...]]` where the player acts, `[[control: none]]` where
   control is lost, `[[control: walk]]` or `[[control: full]]` where it comes back, and
   `[[hold: Ns]]` on action beats that take time.
5. **Tie the lines.** Give each line `[[line: id]]` with its id, speaker and text in one line
   table (`dialogue-writing` format), so voice, subtitles and translation share one source. A line
   that `dialogue/lines.csv` already holds stays there: pass that table too, with a second
   `--lines`. The others go to `cinematics/lines.csv`, with ids prefixed with the scene. Run
   `dialogue-writing`'s `check_lines.py` on it too.
6. **Check**: `forjia run cutscene-script/check_script.py cinematics/scripts/act1.fountain --lines
   cinematics/lines.csv`. Fix and rerun. Ask the long-scene card when it reports a long stretch.
7. **Hand off** the script to `storyboard-and-previs` (shots and animatic),
   `cinematics-and-camera` (in-engine sequence), `voice-and-dialogue-audio` (recording) and
   `narrative-review` (cold read and quality score).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Format | Fountain plain text, one file per act or chapter | https://fountain.io; diffable and readable by any tool |
| Spoken pace for timing | 150 words per minute | common practice for voice-over scripts |
| Action paragraph with no hold note | about 2 s | common practice estimate |
| Longest stretch without control | 120 s | common practice; same limit as `narrative-review` |
| Skippable | every scene, unless the skip note gives a reason | common practice |
| Replay | key story and instructions can be seen again (recap, log or scene replay) | common practice; Xbox Accessibility Guideline 109 (objective clarity: the player can review the current objective) |
| Scene form | the most playable form that lands the moment | common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Intro and ending only, mostly walk-and-talk; the check, the proofreading and the cold read as at any scope. |
| indie | Every story scene scripted, check passes with `--lines`. |
| aa | Script per act with a table read; storyboard from every in-engine scene; `narrative-review` per act. |
| aaa | Script database export, per-language timing checks, pickup scripts tracked by line id. |

## Review gate

- **Script check** (always): `forjia run cutscene-script/check_script.py SCRIPT.fountain --lines
  cinematics/lines.csv [--wpm 150] [--max-no-control 120] [--json]`. Pass: exit 0; every scene has
  a goal and a skip note, every line has a unique id found in the line table with the same speaker
  and text, no stretch without control over the limit, control returned before the end.
- **Quality** (always): `narrative-review` verdict passes on the lines: a cold reader understood every
  one, and `flow`, `exposition` and `ludonarrative` reach the floor.

## Gotchas

- Long scene where the hero does what the player could do → control taken for no reason → make
  it playable or cut it.
- Two characters tell each other what both know in the opening → exposition before play → open on what
  they want now, and show the past or let somebody who does not know it ask.
- An opening of mysterious lines → the player understands nothing and cares about nobody → say who this
  is and what they want in the first scene; the mystery is one question, asked clearly.
- Script and line table drift apart → voice records old text → the check compares them by id;
  change both together.
- Camera directions all over the script → the storyboard has nothing to decide → write beats, not
  shots.
- Two scenes without control back to back → the player puts the controller down → put play
  between them.
- Key information said while the player regains control → missed → say it before or show it on
  screen.

## Resources

- `assets/scene.fountain`: blank script with every note in place.
- `references/forms-and-pacing.md`: read at step 2 and step 3; forms, pacing, a before and after
  example.
- `scripts/check_script.py`: run after every edit of a script.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `cinematics-and-camera`, `cinematography`: the in-engine sequence and the camera.
