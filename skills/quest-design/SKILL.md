---
name: quest-design
description: >
  Designs quests and missions: structure (fetch, escort, investigate, defend, choice), clear
  objectives, rewards that fit the economy, prerequisites, side quests that reflect the game's
  themes, and journal and marker text a player understands at a glance. Checks a quest sheet for
  missing rewards, broken prerequisites and unclear objectives. Use for quests, missions, side
  content, "players don't know what to do" or a quest log. Not for RPG stat and loot formulas
  (use rpg) or level layout (use level-design).
---

# Quest design

Delivers a quest sheet (`quest-sheet.json`) where each quest has a giver, a goal the player
understands in one line, objectives, a reward, prerequisites and, for side quests, the theme it
reflects. The sheet is checked by a script and handed to implementation. Good quests give the
player a reason (story), a task (play) and a change (reward or world state).

## When to use

- The game needs missions, quests, contracts, jobs or side content.
- Players say they do not know what to do or why.
- A quest log, journal, objective marker or quest chain needs designing.

**Not this skill:** stats, XP curves and loot tables (`rpg`), map layout for the quest space
(`level-design`), the branching shape of the main story (`narrative-structure`), dialogue lines
(`dialogue-writing`), quest log UI widgets (`ui-hud-design`).

## Inputs

1. The story bible (themes, factions, characters) and `game.yaml` (`genre`, `scope`).
2. The core loop and the verbs the player has at each point in the game.
3. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much optional content do you want? | a few side quests that each show the story's theme from another side / none, only the main story (smallest scope) / many side quests (more writing, art and testing) | *Always*, before step 2 |
| Should the world change visibly when quests finish? | yes, something the player can see changes (a rebuilt bridge, a person who stays) / only items and rewards / only story and relationships | *Always*, before step 5 |
| How does the player know where to go? | map markers on main quests, side quests read the journal and the world / markers on everything / no markers, directions only in words and landmarks, like *Morrowind* | before step 4 |
| What kind of quests should there be most? | a mix, never the same kind twice in a row / mostly investigation and choice (story-heavy) / mostly fights and defence (action-heavy) | before step 2 |

## Workflow

1. **List the verbs** the player has at that point; a quest only asks for verbs the player owns.
2. **Pick a structure** per quest (ask the quest-kinds and optional-content cards first) from
   `references/quest-structures.md` (fetch, kill, escort, investigate, defend, deliver, choice,
   chain). Vary structures between consecutive quests.
3. **Write the hook in one line**: who asks, what they want, why now. If the "why" is missing,
   the quest is a chore.
4. **Write objectives** as verb + target + place ("Find the ferryman at the docks"), at most 80
   characters so they fit one HUD line (common practice). Give each objective a map marker or
   not, as the markers card chose.
5. **Choose the reward** (ask the world-change card) to match the time spent and the economy owned
   by `rpg`. Story rewards (a new area, a character's trust, a changed world) count; write `none:
   reason` only when the lack of reward is the point.
6. **Tie side quests to themes.** Each side quest explores one theme from the bible from a new
   angle, ideally a mirror of the main story at a smaller scale.
7. **Set prerequisites** so chains unlock in order; never make a main quest require an optional
   one.
8. **Write the journal entry** in the protagonist's voice: where things stand and what to do next,
   readable in a few seconds.
9. **Fill and check** the sheet: `python scripts/check_quests.py quest-sheet.json`.
10. Hand dialogue to `dialogue-writing`, spaces to `level-design`, implementation to the engine
    skill and `save-systems` for quest state.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Objective text | Verb + target + place, ≤ 80 characters | Common practice (one HUD line) |
| Journal entry | ≤ 400 characters, current state plus next step | Common practice |
| Objectives per quest step | 1 active, at most 3 shown at once | Common practice: more splits attention |
| Side quest | Reflects one theme; completable in one session | Common practice |
| Rewards | Every quest changes something: items, access, relationship or world state | Common practice |
| Markers | On for main quests; optional for side quests whose goal is exploration | Common practice; offer a setting at indie and up |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | 1–3 quests or a single objective chain; sheet optional, objectives clear. |
| indie | Quest sheet checked by the script; side quests tied to themes; journal. |
| aa | Quest chains per region/faction; second designer reviews; quest state tested via save/load. |
| aaa | Quest database owned by design, generated sheet checked in CI; telemetry on abandonment per quest; localisation review of all journal text. |

## Review gate

- **Quest sheet** (indie and up): `python scripts/check_quests.py quest-sheet.json [--json]`.
  Pass: exit 0; unique ids, known prerequisites, no prerequisite cycles, every quest has a giver,
  journal, reward and objectives, objectives ≤ 80 characters, side quests name a theme from the
  sheet's `themes`.
- **Playtest clarity** (always): a tester who did not design the quest says what to do next after
  reading only the journal. Record the answer next to the quest id. Pass: correct on every main
  quest.

## Gotchas

- "Collect 10 pelts" filler → no story reason or change → add a hook and a visible change, or
  cut it.
- Objective names a place the player has never seen → the player is lost → name a landmark they
  know or add a marker.
- Main quest gated behind optional content → soft lock for players who skip side content → the
  script reports unknown prerequisites; keep main chains self-contained.
- Escort with a slower companion → frustration → match walking speeds and let the companion
  survive on their own.
- Reward that breaks the economy → late-game balance collapses → check values with `rpg`.
- Side quests that repeat the main plot → theme felt as repetition → show the theme from another
  side (the villain's view, a small-scale version).
- "How many side quests do you want?" asked as an open question → a non-expert stalls → ask a
  card with concrete amounts and what each costs, plus "Other".
- Journal written as a designer note ("Trigger flag ferry_03") → unreadable → write it as the
  protagonist.

## Explain to the user

"Every quest now has a clear reason, a goal you can read in one line, a reward, and a link to the
themes of your story. I checked the list so no quest depends on something that does not exist or
can never unlock."

## Resources

- `assets/quest-sheet.json`: example sheet with one main and one side quest.
- `scripts/check_quests.py`: run after every edit of the sheet.
- `references/quest-structures.md`: read when choosing quest types, designing chains or radiant
  (repeatable) quests.

## Related skills

- `worldbuilding-and-story`: themes and factions quests draw on.
- `narrative-structure`: main story branching.
- `level-design`: the spaces quests send the player to.
- `rpg`: rewards, XP and loot values.
- `dialogue-writing`: quest-giver lines and barks.
- `save-systems`: persisting quest state.
- `decision-cards`: how every question here is asked.

## Sources

- Objective and journal lengths, marker policy and reward rules are common practice in quest
  design; no single published figure is used.
