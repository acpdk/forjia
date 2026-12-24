---
name: dialogue-writing
description: >
  Writes game dialogue a player follows at once: first what each line means, in whole sentences of
  the game's own language, then a distinct voice per character, subtext, barks and choices, short
  enough for subtitles and safe to localise. Delivers a line table with stable ids and the plain
  meaning of each line, checked for length and proofread. Use for dialogue, conversations, barks,
  NPC chatter, choice wording, "the conversations make no sense", bad grammar or "characters all
  sound the same". Not for the dialogue runtime in Ink, Yarn or JSON (use dialogue-systems) or the
  story itself (use worldbuilding-and-story).
---

# Dialogue writing

Delivers dialogue as a line table (`lines.csv`), the scenes it belongs to (`scenes.csv`) and a voice
sheet per speaking character. A player who knows nothing but what the game has shown understands
every line the first time, in correct and natural language; then it also sounds like the character who
says it. Sense comes before style: a voice on top of a line nobody follows is noise. Implementation
(Ink, Yarn, JSON runner, conditions) is handed to `dialogue-systems`.

## When to use

- Writing conversations, cutscene scripts, barks, ambient chatter, choice options.
- Players do not understand a conversation, it reads like a translation, or it has bad grammar.
- Characters all sound alike, lines are too long, or subtitles overflow.
- Preparing lines for voice recording or translation.

**Not this skill:** running dialogue in the engine (`dialogue-systems`), the branching shape of the
story (`narrative-structure`), the plot and cast (`worldbuilding-and-story`), text box UI
(`ui-hud-design`), VN reader features (`visual-novel`).

## Inputs

1. The story bible: the story in plain sentences, and the cast entries.
2. The node or scene from the story graph or quest sheet the lines belong to.
3. `game.yaml` and the brief: `scope`, whether lines will be voiced, and the first language of
   `content.languages`: every line is written in it. Take the regional variety from the person's
   words; when they do not settle it, choose one, record it and keep to it.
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
| What tone should the characters speak in? | the bible's tone if it has one, else: serious / playful / dry | *Taste.* *Always*, before step 1, when the bible does not set the tone |
| Will characters have recorded voices? | text only (cheapest; any change is free) / voice for key scenes only / fully voiced (cost per line and per language) | *Always*, before step 1 |
| How should the player pick what to say? | short options showing what the hero will say and its tone / short labels for the act / no choices, linear conversations | *Taste.* before step 3, when the scene has choices |
| How much do enemies and NPCs talk during play? | a few short barks per situation / none, sounds only / lots of chatter that reacts to the player (more writing and recording) | *Taste.* before step 4 |

## Workflow

Do the steps in this order. Style on an unfinished draft hides that the draft makes no sense.

1. **Know what the player knows.** Ask the tone and voice-acting cards. For each scene, in order of
   play, fill a row of `assets/scenes.csv`: `on_screen`, one neutral sentence for who is there and
   what just happened in play; `known`, each person, place, thing and fact the lines use that the
   player has already seen, heard or done; `purpose`, what happens in the scene, said as you would to
   a friend. What the lines need and `known` lacks is introduced in the scene, in words, before
   anybody leans on it: a fact that is only in the story bible does not exist for the player. Write
   these notes and `meaning` in the game's language: notes in English leave English in the lines.
2. **Say who wants what.** One plain sentence per speaker: what they want done by the end of this
   scene, and from whom. When you cannot say it, the scene is not ready to be written.
3. **Write the plain draft**, straight in the game's language. Never write or plan a line in English
   and translate it: its word order and its idioms come along. Write the whole exchange in complete
   sentences: each has its subject, its verb and its object as this language needs them, and leaves
   out only what the line before supplies. Each line answers what was just said or moves it on, every
   question gets its answer (or somebody refuses it aloud), and a name comes with who that is the
   first time. Write the choices here too, with the replies: choice text says what the protagonist
   will say or do, in 3–8 words (common practice), every option has a reply that acknowledges it, and
   options are of similar length. A choice that matters sets a flag that a later line, bark or object
   reads (a callback); name it in `context`. Put in `meaning`, per line, what the player must
   understand from it.
4. **Barks** (ask the card). Sets per situation, with at least three variations each (common
   practice) that say the same news in whole, short phrases a player gets at once in a fight. Write
   the condition, priority and cooldown of each set in `context`. A shout may be one word; it still
   means one thing.
5. **Read it as somebody who knows nothing.** Only `on_screen` and the text, scene by scene. After
   each line ask: who is "she", what is "it", why do they say this now, what did I just learn? A line
   whose answer comes from the bible, the `context` or the `meaning` is rewritten now.
6. **Add voice, last and lightly.** Fill `assets/voice-sheet.md` per speaker: what they notice first,
   what they ask about, what they leave out, how they treat the other person. That is a voice; a
   trick in each line is a tic. Change a plain line only where the character would say it in another
   way, and keep the change only when its `meaning` can still be read from the words alone. In a
   scene, at least two lines of three stay plain, one line at most carries a joke or a metaphor, and
   a verbal habit returns at most once. Subtext is a second meaning under a sentence that already
   makes sense by itself, never a sentence with its meaning taken out (`references/dialogue-craft.md`).
7. **Fit the subtitle**: 2 lines of 40 characters at most (3 in exceptional cases), per Xbox
   Accessibility Guideline 104 and the Game Accessibility Guidelines. A line that does not fit is
   split into two whole sentences with their own ids, or loses an idea. Never cut its grammar: no
   dropped verb, subject, article or connector to win characters. What the player must know for the
   next action is also on screen or in play.
8. **Proofread in the game's language**, one line at a time, as a corrector who reads nothing else:
   agreement of gender, number and person; tense and mood; prepositions the verb asks for; what each
   pronoun points to; articles and connectors; the punctuation of that language, its opening signs
   included; spelling and accents; one regional variety, and one form of address per pair of speakers.
   Check each idiom and set phrase: write it only when you know people who live in that language say
   it, never one built from the words of an English one.
9. **Make it safe to translate**: one whole sentence per line, never built from fragments; named
   placeholders (`{player_name}`); gender and plural variants as separate lines when needed.
10. **Fill and check the table** (`assets/line-table.csv`; ids `scene.part.number`, in order of play,
    `kind` `line`, `choice` or `bark`, `after` the choice a line replies to, `name` the speaker's name
    on screen when it is not the id): `python scripts/check_lines.py lines.csv`.
11. **Cold read.** `python <skills>/narrative-review/scripts/narrative_review.py export dialogue/
    --writer <you>`, then a fresh agent that gets only that page says what it understood
    (`narrative-review`, steps 1 to 3). You never answer for it, and you rewrite what it did not follow
    or had to correct. Then its judge scores the table.
12. **Hand off** the table to `dialogue-systems` for implementation and to the audio team for
    recording.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Subtitle line length | ≤ 40 characters | Xbox Accessibility Guideline 104; Game Accessibility Guidelines |
| Lines per subtitle | 2 (3 only in exceptional cases) | Same |
| Speaker label | Name the speaker when a new speaker starts | Xbox Accessibility Guideline 104 |
| Subtitle font size | ≥ 46 px at 1080p by default or by option | Game Accessibility Guidelines |
| Reading speed | ≤ 180 words per minute when lines are timed | Upper end of the BBC subtitle guideline (160–180 wpm) |
| Line ids | `scene.part.number`, never reused after deletion | Common practice for localisation and VO |
| Barks | ≥ 3 variations per situation, no repeat inside 60 s | Common practice |
| Lines in a row by one speaker | at most 3 during play | Common practice; `narrative-review` flags 4 or more |
| Choice text | 3–8 words, what the hero does is clear | Common practice |
| Plain lines | at least 2 of 3 in a scene | Common practice |
| Jokes and metaphors | at most 1 line per scene, none in a scene that gives the next objective | Common practice |
| A verbal habit | at most once per scene, and not in every scene | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Lines for the critical path, every step above: scenes, plain draft, proofreading, both checks and the cold read. Only the voice sheets are shorter. |
| indie | The same with full voice sheets and one read-aloud pass. |
| aa | Writer per area plus an editor; table read with actors or team; localisation kit with context and character limits. |
| aaa | Dialogue database with ids, VO script export, pickup tracking, localisation QA per language, line-level change history. |

## Review gate

- **Line table** (always): `python scripts/check_lines.py
  lines.csv [--width 40] [--max-wpm 180] [--json]`. Pass: exit 0; unique stable ids, speaker and
  text on every line, no speaker name inside the text, every line fits 2 subtitle lines, timed
  lines at or below the reading speed, only named placeholders, every bark set with 3 or more
  variants.
- **Understood** (always): `narrative_review.py read .forjia/narrative/cold-read.md` exits 0: a reader
  who saw only the lines understood each one and corrected none.
- **Quality** (always): `narrative-review` verdict passes on the table, scored by an agent that
  neither wrote it nor read it cold.
- **Voice test** (indie and up): a reader sees one scene with speaker names hidden and names the
  speakers. Record the result in the voice sheet. Pass: every speaker identified.

## Gotchas

Each is a fault models make by default, described so you can find it in your own lines:

- Riddles instead of talk → less was taken for better → say the fact; hide only what a character has a
  reason to hide, and let the other one notice it.
- Lines side by side that answer nothing → each was written alone, to sound good → write the exchange,
  not the lines; every line takes up the last one.
- A line leans on a person, a deal or an event nobody has shown → the writer read the bible → `known`
  is the only source; introduce it or drop it.
- A closing phrase on every line → each line tries to be quoted → keep the one that costs the speaker
  something, make the others plain.
- Everything said in the words of a trade or a hobby until the sentence means nothing → the voice
  sheet was taken as a rule per line → the trade shows in what the person notices.
- Missing verbs, subjects or articles → the line was cut to fit → split it or cut the idea (step 7).
- Correct words, foreign sentence → thought in English → write the scene again from its `purpose`.
- An abstract noun does what a person should do → borrowed literary habit → name who did what.
- A character tells another what both know → exposition with no want → give the fact to somebody who
  does not know it and needs it now, or show it. Never answer it by making the fact unreadable.
- A choice says one thing and the hero does another → broken trust → write the option as the act.
- Sentences built from fragments of text around a variable → untranslatable → one full line with a
  named placeholder, plural variants as separate lines.
- One bark per situation → repetition noticed quickly → three or more variations, no immediate
  repeats (implementation in `dialogue-systems` or `audio-design`).
- Ids renumbered after edits → recordings and translations no longer match → never reuse or
  renumber ids.
- Five lines in a row from one speaker → the player waits and skips → give the other one the question
  the player has, or move the rest into the world or the quest log.
- A choice the game never mentions again → feels like a lie → add a callback line or label it as
  flavour.

## Resources

- `assets/line-table.csv` and `assets/scenes.csv`: the blank tables; keep both in one folder.
- `assets/voice-sheet.md`: one per speaking character.
- `scripts/check_lines.py`: run after every edit of the table.
- `references/dialogue-craft.md`: read at step 6 for subtext and humour that keep their sense, and for
  bark sets, conversations during play, callbacks, choice wording and localisation notes.
- `references/before-after.md`: read at step 5; faults to look for in the draft and how a shipped
  game avoids each.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `voice-and-dialogue-audio`: recording or generating the written lines, lip sync and subtitle timing.
- `cutscene-script`: story scenes in screenplay form; its lines live in this table.
- `game-text`: tutorial, item, quest and menu text in the same voice.
- `quest-design`: quest-giver lines and journal voice.
- `localization`: string tables, translation workflow and language QA.
- `accessibility`: subtitle presentation options and other player settings.
- `audio-mix`: dialogue as the anchor of the mix.
