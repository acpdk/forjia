---
name: dialogue-writing
description: >
  Writes game dialogue a player follows at once: first what each line means, then how people of that
  place say it aloud, then a distinct voice per character, subtext, barks and choices, short enough
  for subtitles and safe to localise. Delivers a line table with stable ids and the plain meaning of
  each line, checked for length and proofread. Use for dialogue, conversations, barks, NPC chatter,
  choice wording, "the conversations make no sense", bad grammar, stiff lines or "characters all
  sound the same". Not for the dialogue runtime in Ink, Yarn or JSON (use dialogue-systems) or the
  story itself (use worldbuilding-and-story).
---

# Dialogue writing

Delivers dialogue as a line table (`lines.csv`), the scenes it belongs to (`scenes.csv`) and a voice
sheet per speaking character. A player who knows nothing but what the game has shown understands
every line the first time; it is what a person would say aloud there, and what this one would say.
Sense comes before style: a voice on top of a line nobody follows is noise.

## When to use

- Writing conversations, cutscene scripts, barks, ambient chatter, choice options.
- Players do not understand a conversation, or it reads like a translation or like a letter.
- Characters all sound alike, lines are too long, or subtitles overflow.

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
| What should the characters sound like? | no menu of tones: the person's own words for it, or the bible's; without either, ask it open, with two or three descriptions made from this premise as a start | *Taste.* *Always*, before step 1, when neither says it |
| Will characters have recorded voices? | text only (cheapest; any change is free) / voice for key scenes only / fully voiced (cost per line and per language) | *Always*, before step 1 |
| How should the player pick what to say? | short options showing what the hero will say and its tone / short labels for the act / no choices, linear conversations | *Taste.* before step 3, when the scene has choices |
| How much do characters say during play, outside conversations? | a few short barks per situation / none, sounds only / lots of chatter that reacts to the player (more writing and recording) | *Taste.* before step 4 |

## Workflow

Keep this order. Style on an unfinished draft hides that the draft makes no sense.

1. **Know what the player knows.** Settle the tone and recording cards; what the request, the bible or
   a one-shot run answers is not asked. In `dialogue/`, copy `assets/scenes.csv` and fill a row per scene
   and per bark set, in order of play: `on_screen`, one neutral sentence of 160 characters at most for who
   is there and what just happened in play (an ending shown without words is a row too);
   `known`, each person, place, thing and fact the lines use that the player has already seen, heard or
   done; `purpose`, what happens in the scene, said as you would to a friend. What the lines need and
   `known` lacks is introduced in the scene before anybody leans on it: a fact that is only in the story
   bible does not exist for the player. These notes, `meaning` and the answers of the voice sheets are in
   the game's language, because notes in English leave English in the lines; `context` is in English.
2. **Say why each one talks**, at the end of `purpose`: one plain sentence per speaker. People who get on
   and only keep each other company count: a scene needs no conflict, secret or deal. When you cannot say
   it, the scene is not ready to be written.
3. **Write the plain draft**, straight in the game's language. Never write or plan a line in English
   and translate it: its word order and its idioms come along. Write the whole exchange, every subject,
   verb and object in place, so that you see what each line says. Each line is there because of what was
   just said or done. That is not a deal of question and answer: people also interrupt, dodge,
   misunderstand, change the subject or do something instead, and the player must be able to tell that
   it happened. A name comes with who that is the first time. Write the choices too: what the protagonist
   will say or do, in 3–8 words (common practice), of similar length, each with a reply that acknowledges
   it. A choice that matters sets a flag that a later line, bark or object reads (a callback); name it in
   `context`. Put in `meaning`, per line, what the player must understand from it.
4. **Barks** (ask the card). List the situations of this game in which somebody would speak up, from
   what the player does in it; write at least three variations each (common practice) of the same news,
   short enough to be caught while doing something else. Condition, priority and cooldown of each set go
   in `context`.
5. **Read it as somebody who knows nothing.** Only `on_screen` and the text, scene by scene: who is
   "she", what is "it", why do they say this now? Then look for each fault of Gotchas. A line that needs
   the bible, the `context` or the `meaning` to be understood is rewritten now.
6. **Say it aloud**, line by line: how would somebody of this region, age and schooling say this to this
   person, right after what they just heard? The draft is written language; change it to the tenses people
   there speak in, leave out what the line before supplies, call a thing just named what a speaker would,
   and join the sentences with the words people there use for it. The `meaning` stays
   (`references/dialogue-craft.md`).
7. **Add voice, last.** Fill `assets/voice-sheet.md` per speaker as `dialogue/voices/<character id>.md`.
   A voice is how this one treats the other and talks aloud: who leads, who gives way, how directly they
   ask, what they do with a question they dislike, how long they go on. Rewrite the lines another
   speaker of the scene could say as they are, and keep a change only when its `meaning` can still be
   read from the words alone. It is not decoration: jokes, metaphors and habits stay rare (Defaults), and
   most lines are plain. Subtext is a second meaning under a line that already makes sense.
8. **Fit the subtitle**: 2 lines of 40 characters at most (3 in exceptional cases). A line that does not
   fit is split in two with their own ids, or loses an idea. Never drop a verb, subject, article or
   connector that a speaker would say to win characters. What the player must know for the next action is
   also on screen or in play.
9. **Proofread in the game's language**, one line at a time, as a corrector who reads nothing else:
   agreement of gender, number and person; tense and mood; prepositions the verb asks for; what each
   pronoun points to; the punctuation of that language, its opening signs included; spelling and accents;
   one regional variety. Correct the spoken line, never back into written language. Each speaker keeps
   one form of address for each person; two people may address each other differently when their relation
   is so. Write an idiom only when you know people who live in that language say it.
10. **Make it safe to translate**: one line, one complete thought, never built from fragments; named
    placeholders (`{player_name}`); gender and plural variants as separate lines when needed.
11. **Fill and check the table** (`assets/line-table.csv`; ids `scene.part.number`, in order of play,
    `kind` `line`, `choice` or `bark`, `speaker` a character's id and always `player` for the
    protagonist, `name` the name on screen when it is not the id, `after` only for a line heard when one
    choice was picked: that choice, of this scene or an earlier one): `forjia run dialogue-writing/check_lines.py lines.csv`.
12. **Cold read.** `forjia run narrative-review/narrative_review.py export dialogue/
    --writer <you>`, then a fresh agent that gets only that page says what it understood and what nobody
    would say aloud (`narrative-review`, steps 1 to 3). You never answer for it, and you rewrite what it
    sends back. Then its judge scores the table.
13. **Hand off** the table to `dialogue-systems` and, when voiced, to `voice-and-dialogue-audio`.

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
| Counting a scene's lines (length, jokes, plain ones) | what one player hears: one option of each choice, its replies, no barks | Common practice |
| Jokes and metaphors | at most 1 line per scene, none in a scene that gives the next objective | Common practice |
| A verbal habit | at most once per scene, and not in every scene | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Lines for the critical path, every step above, both checks and the cold read. The voice sheets keep the rows marked `*`. |
| indie | The same with full voice sheets. |
| aa | Writer per area plus an editor; table read with actors or team; localisation kit with context and character limits. |
| aaa | Dialogue database with ids, VO script export, pickup tracking, localisation QA per language, line-level change history. |

## Review gate

- **Line table** (always): `forjia run dialogue-writing/check_lines.py lines.csv [--width 40] [--max-wpm 180]
  [--json]` exits 0: stable ids, subtitle fit, reading speed, named placeholders, bark variants.
- **Understood** (always): `narrative_review.py read .forjia/narrative/cold-read.md` exits 0: a reader
  who saw only the lines understood each one, corrected none and would say nearly all of them aloud.
- **Quality** (always): `narrative-review` verdict passes on the table, scored by an agent that
  neither wrote it nor read it cold.
- **Told apart** (when two people meet in more than one scene): the page hides the names of one scene,
  and `prepare` caps `voice` when the reader gives fewer than 3 of 4 lines to who says them.

## Gotchas

Faults models make by default, described so you can find them in your own lines:

- Riddles instead of talk → less was taken for better → say the fact; hide only what a character has a
  reason to hide, and let the other one notice it.
- Lines side by side that answer nothing → each was written alone, to sound good → write the exchange,
  not the lines.
- Correct lines nobody would say → the plain draft was left as it was written → step 6.
- A polite deal of question and answer, everyone helpful in the same way → the want of one of them is
  missing → let each one's reason to talk show in what they do with the lines of the others.
- A line leans on a person, a deal or an event nobody has shown → the writer read the bible → `known`
  is the only source; introduce it or drop it.
- A closing phrase on every line → each line tries to be quoted → keep the one that costs the speaker
  something, make the others plain.
- Everything said in the words of a trade or a hobby → the voice sheet was taken as a rule per line →
  the trade shows in what the person notices.
- Missing verbs or articles → the line was cut to fit → split it or cut the idea (step 8).
- Correct words, foreign sentence → thought in English → write the scene again from its `purpose`.
- An abstract noun does what a person should do → borrowed literary habit → name who did what.
- A character tells another what both know → exposition with no want → give the fact to somebody who
  does not know it and needs it now, or show it. Never answer it by making the fact unreadable.
- A choice says one thing and the hero does another → broken trust → write the option as the act.
- Ids renumbered after edits → recordings and translations no longer match → never reuse ids.
- Five lines in a row from one speaker → the player skips → let the other one cut in, or move the rest
  into the world or the quest log.
- A choice the game never mentions again → feels like a lie → add a callback line or label it as
  flavour.

## Resources

- `assets/line-table.csv` and `assets/scenes.csv`: the blank tables; keep both in one folder.
- `references/dialogue-craft.md`: read at steps 6 and 7 for speech, voices, subtext and humour that keep
  their sense; also bark sets, conversations during play, callbacks and localisation notes.
- `references/before-after.md`: read at step 5; how a shipped game avoids each fault.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `voice-and-dialogue-audio`: recording the written lines, lip sync and subtitle timing.
- `cutscene-script`: story scenes in screenplay form.
- `game-text`: tutorial, item, quest and menu text in the same voice.
- `quest-design`: quest-giver lines and journal voice.
- `localization`: string tables, translation workflow and language QA.
- `accessibility`: subtitle presentation options.
