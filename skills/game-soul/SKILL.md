---
name: game-soul
description: >
  Gives a game a human soul and keeps it free of the generic: takes a personal seed, a core
  emotion and an odd rule from the person, discards the five obvious options for every key
  decision, writes a style bible with references from outside games, vetoes clichés in text and
  design, and runs a screenshot test against known games. Use for "give it soul", "it feels
  generic", "avoid clichés", "make it personal", or as the soul guardian of a one-shot run. Not
  for pillars and core loop (use design-pillars) or art direction details (use game-visuals).
---

# Game soul

A game feels human when its choices come from one person's truth and refuse the first idea
anyone would have. This skill turns the person's seed into a style bible every worker follows,
pushes every key decision past the obvious, and gives a guardian agent scripted checks to reject
what is generic: vetoed clichés, choices that sit on the obvious list, and work that could be
mistaken for a known game. The outcome is `docs/style-bible.md`, `.forjia/soul/obvious.json`
and `.forjia/soul/screenshot-test.json`, all passing `scripts/check_soul.py`.


## When to use

- After the kickoff: the brief's `soul` (seed, core emotion, odd rule) exists and the style
  bible does not (`soul-bible` task of a one-shot plan).
- Reviewing any creative task in a one-shot run as the soul guardian (`game-guardian` agent).
- Before release, the `soul-review` task: text scan and screenshot test on the whole game.
- A guided project where the person says the game feels generic, soulless or "like every other".

**Not this skill:** pillars, aesthetics and the core loop (`design-pillars`), the full art
direction (`game-visuals`), dialogue craft (`dialogue-writing`), story structure
(`narrative-structure`).

## Which part to read

| Your task | Read |
|---|---|
| Build something creative (art, level, text, sound, menu) and `docs/style-bible.md` exists | this page only |
| `soul-bible`, `soul-review`, the soul guardian, or a guided game with no bible yet | this page, then all of [making the bible and guarding it](references/bible-and-review.md) before any other step |

## Decision points

Ask each as a decision card (`decision-cards`), recommended first, always with a free "Other".
In guided mode ask them at the step named. In a one-shot run (`collaboration.mode: oneshot` or `phased`) the
seed, core emotion and odd rule were asked in the `gamedev-start` kickoff round and nothing is
asked after it: take the option the brief's soul implies, else the recommended one, record it
with `"auto": true`, and the guardian agent replaces every "the person approves" step.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What true thing of yours is this game's seed? | open answer, with three prompts: something you lived / something you are obsessed with / a real place you know well | *Always*, at step 1 if the brief has no seed |
| What should the player feel? | three emotions beyond the five obvious ones, built from the seed / one of the obvious ones on purpose | *Always*, at step 1 if the brief has no core emotion |
| Which odd rule defines the game? | three rules built from the seed and the emotion / no odd rule (the game will be closer to its genre) | *Always*, at step 1 if the brief has no odd rule |
| This choice is a cliché. Keep it? | replace it with a choice past the obvious (recommended) / keep it on purpose, with the reason, under "Allowed on purpose" | at step 6, when a check flags a cliché the person may have meant |

The step numbers are those of [making the bible and guarding it](references/bible-and-review.md).

## Workflow

For a task that builds to a finished bible:

1. **Read** `docs/style-bible.md` and the brief's `soul` before any creative choice. The bible's
   Palette, Sound, Music and Cohesion sections bind every domain.
2. **Pass the first idea.** For each name, line, shape, colour, sound or level idea, write the
   first idea down, then use a later one that the seed explains in one sentence and that is not
   on the list in `.forjia/soul/obvious.json`.
3. **Be specific.** Every named thing has one concrete, slightly imperfect detail (a repair, a
   stain, a habit); every character has a habit, a want and one thing they avoid talking about.
4. **Sit beside the rest.** Follow every cohesion rule of your domain, and compare your work with
   the finished work of the other domains: it must look and sound like the same game.
5. **Scan** any player-facing text you wrote (Review gate). A flagged cliché is replaced; when it
   serves the seed, name its id and reason in your report and the guardian decides.

## Review gate

| Check | Command | Pass |
|---|---|---|
| No clichés in text | `python scripts/check_soul.py text --bible docs/style-bible.md <text files you changed>` | exit 0, `data.hits` empty; a missing path is exit 2 |
| Guardian | the `game-guardian` verdict JSON for the task | `accept` |

The gates of the bible and of the whole game are in the reference.

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Every AI game is named Elara, Kael or Eldoria | Model default names | Names from the seed's place or family |
| Quirks everywhere and the game stops making sense | Oddness for its own sake | One odd rule; specificity serves the core emotion |
| The text scan finds nothing to check | Lines are hard-coded in scripts | Keep player-facing text in data files (`localization`); the scan reads data, not code |
| Your part looks or sounds like a different game | You followed a skill's defaults or a free pack as it came | The bible wins over every skill's defaults; recolour and rework free assets to it |

## Resources

- [making the bible and guarding it](references/bible-and-review.md): the full workflow, defaults
  and gates of the bible, the guardian, the screenshot test and the cohesion review.
- [methods](references/methods.md): seed, emotion, odd rule, obvious options, specificity,
  screenshot test, guardian verdict. Read at steps 1, 2, 5 and 7.
- [clichés](references/cliches.md): the clichés seen in choices. Read at step 5.
- [style bible template](assets/style-bible.md): copy at step 3.
- [obvious options example](assets/obvious.json): the format of step 2.
- [cohesion review example](assets/cohesion.json): the format of step 8.
- [vetoed clichés](assets/cliches.json): the patterns the text scan uses; edit to change them.
- `scripts/check_soul.py`: `obvious`, `bible`, `text`, `screenshots`, `cohesion`. `--json`;
  exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `game-visuals`, `ui-art-direction`: art and interface direction inside the bible.
- `dialogue-writing`, `worldbuilding-and-story`: voice and world from the bible.
- `audio-design`, `music-production`: sound from the bible.
