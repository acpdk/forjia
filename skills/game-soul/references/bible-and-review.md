# Making the bible and guarding it

Contents: inputs, workflow, defaults, depth by scope, review gate, gotchas.

Read this whole file when your task is `soul-bible` or `soul-review`, when you are the soul
guardian, or when you set up the soul of a guided game. A task that only builds to a finished
bible does not need it. The decision cards are in `SKILL.md`.

## Inputs

- `.forjia/brief.json` `soul`: `seed`, `core_emotion`, `odd_rule`, `personal_details`, `banned`,
  `seed_source` (format in `game-orchestrator`, brief format reference).
- `game.yaml` (genre, dims, art style) and the brief's `references`, which become neighbours or
  are moved out of games.
- `.forjia/decisions.json`: kickoff answers. Never re-ask one.
- Decide yourself and say what you chose: the neighbours list, the media of the references, the
  palette hex values, which artifacts the screenshot test judges.

## Workflow

1. **Read the soul.** Load the brief's `soul`. Guided and missing: ask the cards above. Follow
   [methods](methods.md) for the seed, emotion and rule. `.forjia/soul/ideas.json` must hold the
   idea and its choice; when it does not, follow [finding the idea](ideas.md) first.
2. **Push past the obvious.** For premise, protagonist, mechanic, palette, music and title, and the
   ending of a game with a story (`content.narrative`), write the five obvious options, discard them, choose from beyond them and explain the choice
   from the seed. Save as `.forjia/soul/obvious.json` ([blank](../assets/obvious.json)) with your
   name in `author`, leave the judge's fields empty and run
   `forjia run game-soul/check_soul.py obvious .forjia/soul/obvious.json`.
   Another agent judges: in a run the guardian of `soul-bible`, in its review; in a guided game a
   fresh agent, before step 3. Before it reads the choices or the author's report it writes its own
   five obvious options per decision in `.forjia/evidence/soul-bible/guardian/blind.md`, then copies
   them to `fresh`. Then it fills `nearest`, the option of either list closest in meaning,
   whether it is the same idea in other words, and the difference, signs `judge` and runs the same
   command with `--judged`. A choice you change later loses its `fresh`, `nearest` and `judge`.
3. **Write the style bible.** Copy [the template](../assets/style-bible.md) to
   `docs/style-bible.md` and fill it: tone, palette, writing voice with a sample line (clear first:
   no rule of it may ask for a line a new player cannot follow, or a sentence with a language fault;
   where one would, sense wins), sound,
   music (one score: 2 to 8 instruments, key and mode, tempo range, a motif every cue quotes),
   cohesion rules (one checkable rule per domain at least for art, scenery, ui, music and sfx,
   so every part looks and sounds like the same game; art rules build on the brief's
   `style_family` profile from `art-style-profiles`), at least four references from three
   media outside video games (never one from `assets/repeated-ideas.json`, nor one another game of the person used), the neighbours (best-known games of the genre and look, never
   copied), a seed trace for every system, the person's banned phrases. Run
   `forjia run game-soul/check_soul.py bible docs/style-bible.md`.
4. **Hand it to every creative task.** Workers read the bible before any creative choice and
   name their first idea before using a later one ([methods](methods.md),
   specificity).
5. **Guard each task.** As the guardian, judge every designer, artist, audio and ui task with
   the guardian's verdict list in [methods](methods.md), and its cohesion: the rules
   of its domain, and whether it sits beside the finished work of the other domains as one game. A
   line is never a `fix` for being plain; one a player cannot follow is, however well it fits the bible. Run
   `forjia run game-soul/check_soul.py text --bible docs/style-bible.md <changed text files>` and read
   [clichés](cliches.md) against the changed design, art and sound.
6. **Fix or allow.** A flagged cliché is replaced, or, when it serves the seed, listed under
   "Allowed on purpose" with its id and reason (one-shot: the guardian decides and records it).
7. **Screenshot test.** On the style test render (`.forjia/soul/style-test.json`), and again
   before release on the title screen, one capture per level, the ending, one text excerpt and
   one music clip (`.forjia/soul/screenshot-test.json`), run the screenshot test and
   `forjia run game-soul/check_soul.py screenshots <file>`. Each failed item becomes a fix task for the
   task that owns the artifact.
8. **Cohesion review.** Before release, list the title, every level, HUD, menus and ending
   captures, every music cue and the effects as artifacts in `.forjia/soul/cohesion.json`
   ([blank](../assets/cohesion.json)), judge each against every cohesion rule of its domains with
   the evidence seen, and run `forjia run game-soul/check_soul.py cohesion .forjia/soul/cohesion.json
   --bible docs/style-bible.md --levels docs/levels/progression.json`. Each broken rule becomes a
   fix task for the task that owns the artifact.
9. **Report.** The final report opens with the seed, the core emotion and the odd rule, and
   lists every cliché allowed on purpose.

## Defaults

| Item | Default | Source |
|---|---|---|
| Obvious options discarded per key decision | 5 | common practice |
| Key decisions | premise, protagonist, mechanic, palette, music, title; ending when there is a story | common practice |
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
| The idea is searched and chosen | `forjia run game-soul/ideas.py check .forjia/soul/ideas.json` | exit 0 |
| Past the obvious | `forjia run game-soul/check_soul.py obvious .forjia/soul/obvious.json`; after the judge, with `--judged` | exit 0 |
| Style bible | `forjia run game-soul/check_soul.py bible docs/style-bible.md` | exit 0 |
| No clichés in text | `forjia run game-soul/check_soul.py text --bible docs/style-bible.md <every existing folder or file with player-facing text>` | exit 0, `data.hits` empty; a missing path is exit 2 |
| Not a look-alike | `forjia run game-soul/check_soul.py screenshots .forjia/soul/style-test.json`, then `.forjia/soul/screenshot-test.json` | exit 0 |
| One game, one style | `forjia run game-soul/check_soul.py cohesion .forjia/soul/cohesion.json --bible docs/style-bible.md --levels docs/levels/progression.json` | exit 0 |
| Guardian | the `game-guardian` verdict JSON for each creative task | `accept` |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Every AI game is named Elara, Kael or Eldoria | Model default names | `ai-default-names` cliché; names from the seed's place or family |
| The art looks like the genre's most famous game | References were all games | References from outside games; the famous games go to Neighbours |
| Two games of the same person share references, premise or hero | Every model reaches for the same works for a pitch; outputs of different models resemble each other more than those of people (Wenger and Kenett 2025) | The check compares with the ForjIA projects in the same folder; take the reference from the seed, or say on purpose why it returns. What the person asked for wins: a work or an earlier game they named in the words the brief quotes passes |
| The obvious list is padded with silly options | Box-ticking | Five options a real designer would pitch first; the guardian checks |
| The seed shows only in the intro text | Seed treated as lore | Seed trace: every system explains itself from it |
| Quirks everywhere and the game stops making sense | Oddness for its own sake | One odd rule; specificity serves the core emotion |
| A cliché was the person's own idea | The check cannot know | "Allowed on purpose" with the reason; it is a choice then |
| The run stops to ask about a cliché | Guided habit | One shot: the guardian decides and records it |
| The text scan finds nothing to check | Lines are hard-coded in scripts | Keep player-facing text in data files (`localization`); the scan reads data, not code |
| Each level, the HUD and the music look or sound like a different game | Every task followed its own skill's defaults; free assets from many packs | The bible's Music and Cohesion sections bind every domain; the guardian judges cohesion; step 8 judges the whole game |
