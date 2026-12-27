# Soul methods

Contents: the seed, the core emotion, the odd rule, past the five obvious options, specificity,
the screenshot test, the guardian's verdict.

## The seed

The seed is one true thing from the person: the moment they imagine telling a friend about,
something they lived, an obsession, or a real place.
It is the source every system is explained from. Ask it in the kickoff round as an open question
with prompts the person can pick from, before they see any idea or option:

- "Which moment of this game would you tell a friend about?" (ask this one first: it is the easiest
  and it already points at play)
- "Something that happened to you, even a small one, that you still think about."
- "Something you are obsessed with: a craft, a sound, a collection, a question."
- "A real place you know well: a kitchen, a bus line, a shop, a field."

Keep their words in `soul.seed`: verbatim when they wrote English, otherwise a faithful English
translation that keeps every concrete detail and image (files are in English, for agents). If they answer "you decide", ask once more with the
narrowest prompt ("a place you have been a hundred times"). If they still decline, write a seed
from the pitch, set `soul.seed_source` to `agent`, and the final report says so in its first
lines, because a borrowed seed gives a weaker game.

## The core emotion

One sentence naming what the player feels and why, more precise than a genre mood. List the five
obvious emotions for the pitch first ("tension", "wonder", "fear", "nostalgia", "satisfaction") and
leave them behind. The feeling comes with the idea the person chooses ([finding the
idea](ideas.md)), and names when it is felt.
MDA calls this the target aesthetic; here it must be specific enough to reject a feature.

## The odd rule

One constraint that no neighbour game has and that every system grows from, like the constrained
writing of the Oulipo. Build three from the seed and the core emotion. A good odd rule:

1. Changes what the player does with their hands, not only the story.
2. Can be said in one sentence a child understands.
3. Produces level ideas by itself (the bible's Odd rule section says what it does to the
   mechanics, the levels and the story).
4. Is not a known game's signature mechanic.
5. Makes the player decide something: taken out, the game is another one (`signature-rule`).

If the person picks "no odd rule", store `"odd_rule": "none"`; the guardian then skips the
odd-rule questions and judges the rest. The shape, in shipped games: "time moves only when you
move" (*SUPERHOT*), "the rules are blocks you can push" (*Baba Is You*).

## Past the five obvious options

For each key decision (premise, protagonist, mechanic, palette, music, title, and ending when there
is a story):

1. Write the five options anyone would think of first for this pitch and genre.
2. Discard all five. They go in `.forjia/soul/obvious.json` under `obvious`.
3. Ask: what would only this person, with this seed, choose? Write three answers.
4. Pick the one that best serves the core emotion and the odd rule. Write the `seed_link`.
5. An agent that did not choose writes its own five options in a file of its own before it sees the choice or
   the author's report, then copies them to `fresh`,
   then compares the choice with the obvious option of either list closest in meaning (`nearest`).
   The same idea in other words is not a new one, and counting shared words does not see it.
6. Check: `check_soul.py obvious`; after the judge, with `--judged`.

Use the same habit for every smaller creative choice in a task (a character's name, a sound, a
prop): name the first idea, then use the second or third.

## Specificity

Generic: a noun alone ("a sword", "an old man", "a forest"). Specific: the noun plus what use, time
or a person did to it, taken from the seed. Rules:

- Every named thing has one concrete, slightly imperfect detail (a repair, a stain, a habit).
- Every character has a want the player can name, and something they notice that others do not.
- Text is specific in what it says, not in how oddly it says it.
- Leave optional corners: places, lines and objects nobody is forced to find.
- Intentional imperfection: hand-made lines, uneven timing, a few objects that do nothing.

## The screenshot test

The test catches a game that could be mistaken for a known one. For each capture (title screen,
first level, a busy moment, the ending), one text excerpt and one music clip:

1. Write a blind description of the capture or text in one or two sentences, without the game's
   name or the bible open. You cannot hear: for a music clip write in `measured` what a tool gives
   (levels, key, tempo, instruments of the score) and compare that.
2. Read the neighbours list from the bible (the best-known games of the genre and look).
3. Ask: would a player who knows these games take the artifact for one of them, or for a
   screenshot of a generic asset-store demo? If yes, `confused_with` names it and the verdict is
   `fail`.
4. Write the result to `.forjia/soul/screenshot-test.json`:

```json
{"neighbours": ["<best-known game 1>", "<game 2>", "<game 3>"],
 "items": [
   {"artifact": "captures/level-01.png", "kind": "image",
    "blind_description": "<what is seen, in one or two sentences>",
    "confused_with": null, "verdict": "pass"}
 ]}
```

5. `check_soul.py screenshots .forjia/soul/screenshot-test.json` passes only when every item
   passes. A failed item becomes a fix task for the task that owns the artifact. The style test
   render is judged the same way, early, in `.forjia/soul/style-test.json`.

## The guardian's verdict

The guardian is a fresh agent that did not build the task and changes nothing of it. On the
task's first round it writes its own first ideas before it opens anything the worker wrote
(`.forjia/evidence/<task id>/guardian/blind.md`); a later round reuses that file, because by then
the notes describe the work. Then it reads the task
report, the style bible, the brief's soul and the changed files, and answers `accept` or `fix`.
A task is a `fix` when any of these is true of something a player meets, even if its acceptance
checks passed; a detail only a close look finds is one of the verdict's `notes`:

- `check_soul.py text` finds a cliché in its player-facing text.
- A creative choice in it is on an obvious list, or is the first thing anyone would do. The wording of
  a line is not such a choice: plain and correct is never a `fix`.
- A player who has not read the bible would not understand a text in it.
- It contradicts the bible's tone, palette, voice or sound.
- It cannot be explained from the seed in one sentence.
- A named thing in it has no specific detail.
- A capture from it fails the screenshot test.
