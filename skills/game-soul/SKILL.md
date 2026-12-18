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

## Inputs

- `.forjia/brief.json` `soul`: `seed`, `core_emotion`, `odd_rule`, `personal_details`, `banned`,
  `seed_source` (format in `game-orchestrator`, brief format reference).
- `game.yaml` (genre, dims, art style) and the brief's `references`, which become neighbours or
  are moved out of games.
- `.forjia/decisions.json`: kickoff answers. Never re-ask one.
- Decide yourself and say what you chose: the neighbours list, the media of the references, the
  palette hex values, which artifacts the screenshot test judges.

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

## Workflow

1. **Read the soul.** Load the brief's `soul`. Guided and missing: ask the cards above. Follow
   [methods](references/methods.md) for the seed, emotion and rule.
2. **Push past the obvious.** For premise, protagonist, mechanic, palette, music and title,
   write five obvious options, discard them, choose from beyond them and explain the choice from
   the seed. Save as `.forjia/soul/obvious.json` ([example](assets/obvious.json)). Run
   `python scripts/check_soul.py obvious .forjia/soul/obvious.json`.
3. **Write the style bible.** Copy [the template](assets/style-bible.md) to
   `docs/style-bible.md` and fill it: tone, palette, writing voice with a sample line, sound,
   music (one score: 2 to 8 instruments, key and mode, tempo range, a motif every cue quotes),
   cohesion rules (one checkable rule per domain at least for art, scenery, ui, music and sfx,
   so every part looks and sounds like the same game; art rules build on the brief's
   `style_family` profile from `art-style-profiles`), at least four references from three
   media outside video games, the neighbours (best-known games of the genre and look, never
   copied), a seed trace for every system, the person's banned phrases. Run
   `python scripts/check_soul.py bible docs/style-bible.md`.
4. **Hand it to every creative task.** Workers read the bible before any creative choice and
   name their first idea before using a later one ([methods](references/methods.md),
   specificity).
5. **Guard each task.** As the guardian, judge every designer, artist, audio and ui task with
   the guardian's verdict list in [methods](references/methods.md), and its cohesion: the rules
   of its domain, and whether it sits beside the finished work of the other domains as one game. Run
   `python scripts/check_soul.py text --bible docs/style-bible.md <changed text files>` and read
   [clichés](references/cliches.md) against the changed design, art and sound.
6. **Fix or allow.** A flagged cliché is replaced, or, when it serves the seed, listed under
   "Allowed on purpose" with its id and reason (one-shot: the guardian decides and records it).
7. **Screenshot test.** On the style test render (`.forjia/soul/style-test.json`), and again
   before release on the title screen, one capture per level, the ending, one text excerpt and
   one music clip (`.forjia/soul/screenshot-test.json`), run the screenshot test and
   `python scripts/check_soul.py screenshots <file>`. Each failed item becomes a fix task for the
   task that owns the artifact.
8. **Cohesion review.** Before release, list the title, every level, HUD, menus and ending
   captures, every music cue and the effects as artifacts in `.forjia/soul/cohesion.json`
   ([example](assets/cohesion.json)), judge each against every cohesion rule of its domains with
   the evidence seen, and run `python scripts/check_soul.py cohesion .forjia/soul/cohesion.json
   --bible docs/style-bible.md --levels docs/levels/progression.json`. Each broken rule becomes a
   fix task for the task that owns the artifact.
9. **Report.** The final report opens with the seed, the core emotion and the odd rule, and
   lists every cliché allowed on purpose.

## Defaults

| Item | Default | Source |
|---|---|---|
| Obvious options discarded per key decision | 5 | common practice |
| Key decisions | premise, protagonist, mechanic, palette, music, title | common practice |
| References outside games | at least 4, from at least 3 media | common practice |
| Neighbours named | at least 3 | common practice |
| Palette | 4 to 8 colours; never all below 0.2 HSV saturation | common practice |
| Seed trace | at least 5 systems | common practice |
| Screenshot test set | style test render; then title, one capture per level, ending, one text, one music clip | common practice |
| Music in the bible | 2 to 8 instruments, a key and mode, a tempo range, one motif | common practice |
| Cohesion rules | at least one per domain for art, scenery, ui, music, sfx; numbered `art-1`, `music-1`... | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Seed, emotion and odd rule; a one-page bible; text scan; screenshot test on the style test and at the end. |
| indie | Full bible and obvious list; guardian on every creative task; screenshot test twice. |
| aa | As indie, plus every named character and place passes the specificity rules. |
| aaa | As aa, plus a capture of every cinematic and every character in the final screenshot test. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Past the obvious | `python scripts/check_soul.py obvious .forjia/soul/obvious.json` | exit 0 |
| Style bible | `python scripts/check_soul.py bible docs/style-bible.md` | exit 0 |
| No clichés in text | `python scripts/check_soul.py text --bible docs/style-bible.md <every existing folder or file with player-facing text>` | exit 0, `data.hits` empty; a missing path is exit 2 |
| Not a look-alike | `python scripts/check_soul.py screenshots .forjia/soul/style-test.json`, then `.forjia/soul/screenshot-test.json` | exit 0 |
| One game, one style | `python scripts/check_soul.py cohesion .forjia/soul/cohesion.json --bible docs/style-bible.md --levels docs/levels/progression.json` | exit 0 |
| Guardian | the `game-guardian` verdict JSON for each creative task | `accept` |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Every AI game is named Elara, Kael or Eldoria | Model default names | `ai-default-names` cliché; names from the seed's place or family |
| The art looks like the genre's most famous game | References were all games | References from outside games; the famous games go to Neighbours |
| The obvious list is padded with silly options | Box-ticking | Five options a real designer would pitch first; the guardian checks |
| The seed shows only in the intro text | Seed treated as lore | Seed trace: every system explains itself from it |
| Quirks everywhere and the game stops making sense | Oddness for its own sake | One odd rule; specificity serves the core emotion |
| A cliché was the person's own idea | The check cannot know | "Allowed on purpose" with the reason; it is a choice then |
| The run stops to ask about a cliché | Guided habit | One shot: the guardian decides and records it |
| The text scan finds nothing to check | Lines are hard-coded in scripts | Keep player-facing text in data files (`localization`); the scan reads data, not code |
| Each level, the HUD and the music look or sound like a different game | Every task followed its own skill's defaults; free assets from many packs | The bible's Music and Cohesion sections bind every domain; the guardian judges cohesion; step 8 judges the whole game |

## Explain to the user

"I built your game from the true thing you told me at the start, so every system, from the
controls to the music, can be explained from it. For each big choice I wrote down the five ideas
anyone would have, threw them away and chose past them, and a separate reviewer rejected
anything generic or that looked like a well-known game."

## Resources

- [methods](references/methods.md): seed, emotion, odd rule, obvious options, specificity,
  screenshot test, guardian verdict. Read at steps 1, 2, 5 and 7.
- [clichés](references/cliches.md): the clichés seen in choices. Read at step 5.
- [style bible template](assets/style-bible.md): copy at step 3.
- [obvious options example](assets/obvious.json): the format of step 2.
- [cohesion review example](assets/cohesion.json): the format of step 8.
- [vetoed clichés](assets/cliches.json): the patterns the text scan uses; edit to change them.
- `scripts/check_soul.py`: `obvious`, `bible`, `text`, `screenshots`, `cohesion`. `--json`;
  exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `gamedev-start`: asks the seed, core emotion and odd rule in the kickoff round.
- `game-orchestrator`: runs the `soul-bible` and `soul-review` tasks and the guardian.
- `design-pillars`: turns the core emotion into aesthetics and pillars.
- `game-visuals`, `ui-art-direction`: art and interface direction inside the bible.
- `dialogue-writing`, `worldbuilding-and-story`: voice and world from the bible.
- `audio-design`, `music-production`: sound from the bible.

## Sources

- Hunicke, LeBlanc, Zubek, "MDA: A Formal Approach to Game Design and Game Research" (2004),
  target aesthetics: https://users.cs.northwestern.edu/~hunicke/MDA.pdf
- Jesse Schell, *The Art of Game Design: A Book of Lenses*, the lens of the essential experience.
- Oulipo, constrained writing as a source of form: https://en.wikipedia.org/wiki/Oulipo
- Brian Eno and Peter Schmidt, *Oblique Strategies*, constraints to leave the first idea:
  https://en.wikipedia.org/wiki/Oblique_Strategies
- Last verified: 2026-12-18.
