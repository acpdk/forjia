---
name: game-text
description: >
  Writes the game's system text in the game's own voice: tutorial prompts, objectives, quest
  log, item names and descriptions, menus, buttons, tooltips, notifications, achievements,
  loading tips and codex entries. Delivers one text table with stable ids, a length limit per
  kind and action tokens instead of hard-coded keys, and checks it. Use for tutorial text, item
  descriptions, quest journal, UI copy, achievements, loading tips or "the menus sound generic".
  Not for spoken dialogue (use dialogue-writing) or translation (use localization).
---

# Game text

Delivers `text/game-text.csv`: every piece of system text the player reads, with a stable id, a
kind, the text and context. Every text is understood the first time, in correct language; voice comes
after that and never instead of it. Each kind has a length limit and a place on the voice ladder (plain
for function, full voice for flavour), so instructions stay clear and the game still sounds like
itself in every menu. `check_game_text.py` proves the lengths, that no prompt hard-codes a key
("Press E") and that placeholders are safe to translate; `--strings` hands the table to
`localization`.

## When to use

- Writing tutorial prompts, objectives, quest log entries, item text, menus, achievements, tips.
- The story has a voice but the menus and items read like a spreadsheet.
- Prompts say "Press E" and break on gamepad, on touch or after remapping.

**Not this skill:** spoken lines and barks (`dialogue-writing`); story scenes (`cutscene-script`);
when and how the tutorial teaches (`ux-onboarding`); HUD layout and glyph art (`ui-hud-design`);
translating and string tables (`localization`).

## Inputs

1. `docs/style-bible.md` (writing voice, tone) and the story bible's glossary, so names match.
2. The onboarding plan (`ux-onboarding`), the quest sheet (`quest-design`), the item list and the
   menu map (`menu-system`).
3. `docs/platform.json`: input schemes per device, so prompts use action tokens.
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
| How much personality should menus and items have? | plain instructions, voice in item flavour, tips and codex only / voice everywhere except errors and settings (more writing; risk of unclear instructions) / plain everywhere (cheapest; the game sounds generic) | *Taste.* *Always*, before step 2 |
| Should item and codex text tell the world's story? | yes, short pieces of lore in flavour text the player can skip / no, items say only what they do | *Taste.* before step 4 |

## Workflow

1. **List every text** the player reads from the onboarding plan, quest sheet, item list, menu map
   and achievements; one row per text in `assets/game-text.csv` with a `kind`.
2. **Set the voice** with the personality card and the voice ladder in
   [voice in system text](references/voice-in-systems.md): which kinds carry voice and which stay
   plain. Copy the game's names for things from the glossary.
3. **Write each text plainly first**, straight in the game's language, in whole sentences (a button or
   a name may be one word), using only names the player has already met. Prompts and objectives come
   first: action token, verb, one instruction; objectives as a verb and a findable target. These are
   read under pressure.
4. **Write the balanced and flavour rungs**: quest log, items, achievements, tips, codex. Ask the
   lore card. Information first, then voice; jokes only in flavour rungs. Keep a change of voice only
   when the plain text still says the same.
5. **Check**: `forjia run game-text/check_game_text.py text/game-text.csv`. Then proofread every text in the
   game's language (`dialogue-writing`, step 9). A text over its limit loses an idea, never its
   grammar. Fix and rerun.
6. **Hand off**: `forjia run game-text/check_game_text.py text/game-text.csv --strings >
   text/game-text.strings.csv` for `localization`; the table to `narrative-review` (dimension
   `systems_text`) and to the UI tasks that show it.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Length per kind | button 24, menu item 32, prompt 60, objective 80, tutorial 140, tooltip 140, item name 28, item description 160, quest log 400 (the `quest-design` journal limit), achievement name 32 and description 100, loading tip 140 characters (full list in the script) | common practice for UI text that must survive translation |
| Translation growth | warn when the text times 1.3 does not fit | common practice; many languages run about 30% longer than English |
| Input in text | action tokens (`{jump}`) resolved to the active device's glyph | `ux-onboarding` default; Xbox Accessibility Guideline 107 (remapping) |
| Tutorial prompt | one instruction, at most 2 sentences | common practice |
| Ids | `area.thing.number`, never reused | same rule as `dialogue-writing` |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Prompts, objectives and menu text; check passes. |
| indie | Every kind used by the game; voice ladder applied; check passes; `--strings` for localization. |
| aa | Plus a glossary review against the story bible and a `narrative-review` score on `systems_text` of 3 or more. |
| aaa | Plus per-language length checks on real fonts, a text database with change history, and an editor pass per release. |

## Review gate

- **Text table** (always): `forjia run game-text/check_game_text.py text/game-text.csv [--expansion
  1.3] [--json]`. Pass: exit 0; unique ids, known kinds, every text within its limit, no
  hard-coded input, only named placeholders.
- **Voice** (indie and up): `narrative-review` scores `systems_text` at 2 or more, from the table
  and captures of menus, prompts and items.

## Gotchas

- A key named in the text → wrong on gamepad, touch and after remapping → an action token; the script
  reports hard-coded keys.
- An item or a tip that hints instead of saying → the player learns nothing → its first sentence is
  the fact, whole.
- An objective written as a riddle → players do not know where to go → objective plain, mystery
  in the quest log.
- Two screens use two verbs for one action → players hesitate → one verb per action everywhere.
- Item descriptions all lore and no numbers → players cannot choose → what it does first, flavour
  second.
- A joke in a tutorial prompt → the instruction is misread → jokes only in flavour rungs.
- Names differ between dialogue and item text (one thing with two names) → the world feels
  stitched → copy names from the glossary.

## Resources

- `assets/game-text.csv`: blank table with one row of most kinds.
- `references/voice-in-systems.md`: the voice ladder, rules per kind, faults and fixes,
  humour in system text. Read at step 2.
- `scripts/check_game_text.py`: run after every edit; `--strings` for localization.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
