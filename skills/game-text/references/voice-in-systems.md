# Voice in system text

Contents: the voice ladder · per kind · before and after · humour in system text

## The voice ladder

System text sits on a ladder from pure function to pure flavour. Keep each kind on its rung, so
the player always finds the instruction where they expect it and the voice where it costs
nothing.

| Rung | Kinds | Voice |
|---|---|---|
| Function only | error, setting, setting_desc, prompt | plain and exact; the game's vocabulary for its own things, nothing else |
| Function first | button, menu_item, objective, notification, tutorial | the verb first; one word of voice at most (the game's name for an action) |
| Balanced | quest_name, quest_log, item_name, achievement_name, achievement_desc, tooltip | the fact the player needs, then one touch of voice |
| Flavour | item_flavor, loading_tip, codex, note, credits | full voice: a character, a joke, a piece of the world; always optional to read |

## Per kind

- **Prompt and tutorial**: action token first (`{jump} to jump.`), one instruction,
  then at most one reason. Teach by doing; the prompt disappears when the player does it.
- **Objective**: a verb and a target the player can find (`<verb> <person, place or thing>`), at
  most 80 characters. Never a riddle: the mystery goes in the quest log, not in the objective.
- **Quest log**: who asked, what they want, what the hero knows so far, written in the hero's or
  the journal's voice; updated after each step so a returning player can resume.
- **Item name and description**: the name says what it is; the first sentence of the description
  says what it does in play; the second may be flavour.
- **Buttons and menus**: verbs, the same verb for the same action everywhere ("Continue", never
  "Continue" here and "Resume" there).
- **Loading tips**: alternate real tips with world flavour; never a tip that only makes sense
  after a later level.
- **Errors**: what happened, and what the player can do now. No blame, no jokes.

## Before and after

Text in `<...>` is for the game's own words. The item is from a shipped game, *Hollow Knight*
([charm texts](https://hollowknight.wiki/w/Charms)): learn the order, never take the words.

| Kind | Before | After |
|---|---|---|
| prompt | Press E to interact with the door in order to open it | {interact} to open the door. |
| objective | Discover the truth behind the mysterious disappearance | `<verb> <the person or place the story names>` |
| item_desc | A charm. Used for coins. Auto-pickup: on. | The charm Gathering Swarm: "A swarm will follow the bearer and gather up any loose Geo", then one sentence on who would want it: people who cannot leave anything behind. |
| quest_log | Go to `<place>`. | `<who asked> <what they want>. <What the hero knows so far, and what is still odd about it>.` |
| error | Error 0x80004005: save failed | The game could not save. Check free space, then try again. |

## Humour in system text

- Put jokes in flavour rungs only; an instruction that is also a joke gets misread.
- One joke per text at most, at the end, after the information.
- The joke comes from the world and its characters, not from the game winking at being a game,
  unless the tone in the style bible says so.
- Jokes do not survive translation by default: give translators context and allow a different
  joke (`context` column).
