# Narrative rubric

Contents: how to score · the scale · anchors per dimension · writing scores · reporting the gap.

## How to score

- Score the writing as the player meets it: in the line tables, the scripts, the game-text table
  and the bot captures and logs. Never score from the task report or the story bible alone.
- Score `sense` and `language` first, from `comparison.md` and before you open the story, the bible or
  the `context` column. While a line is open in either, no other score matters: a player who does not
  follow a conversation meets none of its voice.
- Score against the anchors below, never against the last round or against other games of the
  same budget.
- A dimension never costs another: a line is not marked down in `voice`, `subtext` or `exposition`
  for saying plainly what the scene needs, and no voice pays for a line nobody understands.
- Quote line ids in `evidence`. A score without a quoted id or file is not evidence.
- When unsure between two scores, take the lower one and say why in `gap`.
- `n/a` only when the dimension cannot appear (`choices` in a game with no choices, `barks` in a
  game with no characters talking during play), with the reason in `evidence`. At most three, and
  never `sense` or `language`.
- Read every flag from `prepare` first. A flagged dimension scores at most 2 until the flag is
  fixed, because the measure found a fault a reader can confirm.

## The scale

| Score | Meaning |
|---|---|
| 0 | Absent or broken: missing, contradicts play, or blocks the player. |
| 1 | Prototype: present but generic; placeholder voice, speeches of history, one bark per situation. |
| 2 | Competent: it does its job; nothing in it belongs to this game or this speaker alone. |
| 3 | Close to the target: most of it could only belong to this game and this speaker; one or two visible shortcuts. |
| 4 | Matches the target: every line does a job for play or character. |

## Anchors per dimension

| Dimension | 1 looks like | 2 looks like | 4 looks like |
|---|---|---|---|
| `sense` | the reader could not say what several scenes are about; nobody can tell why a line comes after another; names, "it" and "that" point at nothing the player has met; riddles where a fact was needed | each scene is understood, but some lines only by guessing, or a question is left hanging that nobody meant to leave | the reader's account of every scene and line is the writer's; each line has a reason to be said now, a dodge or an interruption included; nothing is used before it is introduced, and what stays a mystery is openly one |
| `language` | basic faults: agreement, tense, missing words, broken punctuation; or English word order and idioms in another language's words | correct but translated or written: nobody who lives there would say several of its lines aloud | a native reader corrects nothing and would say it so: the tenses, connectors and short forms of speech there, one regional variety, each character's register held |
| `voice` | every character treats the others alike: a polite deal of question and answer | two or three characters stand out; or a voice is a tic: a catchphrase, a joke or a trade word in line after line | names covered, a reader names every speaker over a scene, by how they treat the other and how they talk aloud; most lines are plain |
| `subtext` | each character announces every feeling and its cause; or hides so much that the scene has no literal meaning | the scene makes sense and says all there is to it | the literal conversation is complete by itself, and a second one, about what they really want, can be read under it |
| `exposition` | two characters tell each other what both know; or facts the player needs are never told | facts delivered in dialogue, briefly, mostly when needed | the player learns each fact before it matters, from somebody with a reason to say it to somebody who does not know it, or by playing and looking |
| `brevity` | paragraphs in speech bubbles; or lines cut until words are missing; key information only in text | short complete lines; some key information only in a line of text | one idea per line, complete, at most two subtitle lines; everything the player must know is also shown on screen or in play; long text is optional |
| `flow` | walls of text between play; unskippable scenes; control lost for minutes | scenes skippable, but conversations still stop play | conversations happen while walking or playing, can be interrupted and resumed, and give control back fast |
| `barks` | one line per situation, repeating every few seconds | three or more variants per situation, but no reaction to context | variants per situation and intensity, cooldowns, no repeat inside a minute, reactions to context (something running out or finished, the player hesitating or coming back, a past choice) that also tell the player what is happening |
| `choices` | options that hide what the hero will say; nothing changes | tone visible; consequences only in the next line | tone visible, options of similar length, consequences seen later in the world and remembered by characters |
| `ludonarrative` | the story says one thing, the mechanics another (the pacifist kills hundreds) | no contradiction, but the story only lives in cutscenes | every story claim is felt through a mechanic; turning points are playable |
| `environment` | the world is decoration; every fact is in dialogue | a few notes and props tell small stories | rooms, damage, props and placement tell stories the player pieces together without a word |
| `systems_text` | tutorials, items, menus and quests in a different, generic voice; "Press E" hard-coded | correct and consistent, neutral voice | item descriptions, quest log, tips and menus speak in the game's voice; prompts show the active device's input |
| `tone` | tone shifts at random; jokes undercut serious scenes | tone holds; jokes, if any, are generic | tone holds across play and text; humour, if the tone allows it, comes from character and situation and lands |

3 sits between the 2 and 4 columns: most of the 4 column, with one or two shortcuts named in `gap`.

## Writing scores

```json
"scores": {
  "voice": {"score": 3,
            "evidence": "names hidden on <scene>.<part>: three of four speakers named; <A> and <B> ask about the same things",
            "gap": "<what B would notice or ask that A would not, in <scene>.<part>>"},
  "choices": {"score": "n/a", "evidence": "the game has no dialogue choices (brief: linear story)", "gap": ""}
}
```

- `evidence`: line ids, file names, bot log lines or captures that show the score.
- `gap`: for any score under 4, the one change that would raise it, as a concrete sentence a
  writer can act on.

## Reporting the gap

`verdict` prints the percent reached and the three widest gaps. Tell the person the percent and
the three gaps in plain words, and turn each gap into a fix for the task that owns the file.
