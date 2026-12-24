# Voice in system text

Contents: the voice ladder · per kind · faults and fixes · humour in system text

## The voice ladder

System text sits on a ladder from pure function to pure flavour. Keep each kind on its rung, so
the player always finds the instruction where they expect it and the voice where it costs
nothing.

| Rung | Kinds | Voice |
|---|---|---|
| Function only | error, setting, setting_desc, prompt | plain and exact; the game's vocabulary for its own things, nothing else |
| Function first | button, menu_item, objective, notification, tutorial | the verb first; one word of voice at most (the game's name for an action) |
| Balanced | quest_name, quest_log, item_name, achievement_name, achievement_desc, tooltip | the fact the player needs in a whole sentence, then one touch of voice at most |
| Flavour | item_flavor, loading_tip, codex, note, credits | voice, a joke or a piece of the world; always optional to read, and still understood by itself |

## Per kind

- **Prompt and tutorial**: action token first, one instruction,
  then at most one reason. Teach by doing; the prompt disappears when the player does it.
- **Objective**: a verb and a target the player can find (`<verb> <person, place or thing>`), at
  most 80 characters. Never a riddle: the mystery goes in the quest log, not in the objective.
- **Quest log**: who asked, what they want, what the hero knows so far, written in the hero's or
  the journal's voice; updated after each step so a returning player can resume.
- **Item name and description**: the name says what it is; the first sentence of the description
  says what it does in play; the second may be flavour.
- **Buttons and menus**: verbs, the same verb for the same action everywhere.
- **Loading tips**: alternate real tips with world flavour; never a tip that only makes sense
  after a later level.
- **Errors**: what happened, and what the player can do now. No blame, no jokes.

## Faults and fixes

| Kind | Fault | Fix |
|---|---|---|
| prompt | names a key, or explains why before it says what | action token, verb, thing |
| objective | an abstract aim the player cannot act on | a verb and a person, place or thing the story has shown |
| item_desc | a list of labels, or an atmosphere that never says what the item does | what it does in play, in one sentence; a second one, if any, about the thing itself |
| quest_log | only a destination, or a hint at a mystery | who asked, what they want and why, what the hero knows so far |
| error | a code | what happened and what the player can do now |

*Hollow Knight* orders its charm texts this way: a sentence on what the charm does, then one about it
([charm texts](https://hollowknight.wiki/w/Charms)). Take the order, never the words or the tone.

## Humour in system text

- Put jokes in flavour rungs only; an instruction that is also a joke gets misread.
- One joke per text at most, at the end, after the information.
- The joke comes from the world and its characters, not from the game winking at being a game,
  unless the tone in the style bible says so.
- Jokes do not survive translation by default: give translators context and allow a different
  joke (`context` column).
