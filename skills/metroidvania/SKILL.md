---
name: metroidvania
description: >
  Designs and builds metroidvanias: an interconnected world as a graph of rooms and gates,
  ability locks and keys, the order abilities are found, backtracking with shortcuts,
  one-way drops that never trap the player, save rooms and fast travel spacing, a map that
  marks what is still locked, intended sequence breaks, and room transitions that stream. A
  script walks the world graph with the abilities as they are found and reports unreachable
  rooms, softlocks and the ability order. Use for metroidvania, "the player got stuck",
  ability gating, interconnected maps, backtracking. Not for a single level's layout (use
  level-design) or jump feel (use platformer).
---

# Metroidvania

Delivers a connected world the player opens up with new abilities and never gets stuck in:
the world graph in `docs/world-graph.json` checked by `scripts/gate_check.py`, the ability
order and the gates each opens, shortcuts that loop back, save and fast-travel spacing, a map
system, and room-to-room streaming.

## When to use

- Metroidvanias, soulslike interconnected worlds, Zelda-like dungeons and overworlds with item
  gates, any game where abilities open new paths.
- "The player got stuck with no way back", "backtracking is boring", "players can skip the
  boss", "the map is confusing", "where do I put the double jump".

**Not this skill:** the layout of a single room or level (`level-design`); jump feel, coyote
time and dashes (`platformer`); combat and bosses (`combat-design`); saving (`save-systems`).

## Inputs

1. `docs/game-sheet.md`, `docs/pillars.md`, `.forjia/decisions.json`: length, abilities,
   tone of exploration.
2. Player movement metrics (jump height, dash length) from `platformer` or the controller: they
   define what each gate is.
3. Choose graph tools, room sizes and save spacing yourself and say what you chose; ask only the
   card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let the script and a bot following the
ability order stand in for the person's run in step 9.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How free is the order of exploration? | Guided order with a few optional branches and secret skips (clear, still exploratory) / Open after the first abilities, many orders work / Strict order, linear with backtracking | *Always*, at step 1 |

## Workflow

1. **Abilities and gates**: list each ability and the gate it opens (double jump → high
   ledges, dash → wide gaps, bomb → cracked walls); one ability may open several gate types;
   keys and bosses are gates too.
2. **World graph** in `docs/world-graph.json` from `assets/world-graph.json`: rooms by area,
   connections with the abilities they require and whether they are one-way, pickups per room,
   save rooms and the start.
3. **Check**: `python scripts/gate_check.py docs/world-graph.json`. Every room reachable in the
   end, no softlock (no reachable place without a way back or forward), the ability order as
   the player will find it, save spacing.
4. **Loops**: each area returns to a hub by a shortcut opened from the far side (a door, an
   elevator, a ladder kicked down); backtracking paths change as abilities arrive.
5. **Show locks**: each gate is visible and readable before the player can open it (cracked
   wall, high ledge) so the map becomes a list of promises; the map marks seen gates.
6. **Pacing**: a new ability every 30 to 60 minutes of play; each ability opens at least two
   old gates and one new area.
7. **Sequence breaks**: decide which skips are allowed (speedrunners will find them); a
   skipped ability must still be obtainable and the skip must not softlock the game.
8. **Rooms in the engine**: one scene per room or chunk, streamed at doors and edges; camera
   bounds per room; the map filled from room data.
9. **Run**: a bot follows the ability order from the check; the log shows each pickup reached
   and no stuck state.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Time between abilities | 30 to 60 minutes | Common practice |
| Save room spacing | No room more than about 5 to 8 rooms from a save | Common practice |
| One-way drops | Always lead to a path back with the abilities held at that moment | Common practice (softlock rule) |
| Gates per ability | At least two old gates plus one new area | Common practice |
| Map | Shows explored rooms, seen gates and items not taken | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | 10 to 20 rooms, 2 abilities, checked graph. |
| indie | 100 to 300 rooms in 5 to 8 areas, checked graph, shortcuts, map with markers, fast travel. |
| aa | Several optional orders, secret areas, map pins, item tracker, bot runs per ability order in CI. |
| aaa | Large interconnected world with streaming, randomiser-safe gating data, speedrun-friendly skips tested. |

## Review gate

- **Graph** (always): `python scripts/gate_check.py docs/world-graph.json --json` exits 0.
- **Bot run** (indie and up): a log of the bot following the ability order reaches every
  pickup and the end room.
- **Map** (indie and up): a capture shows a seen but locked gate marked on the map.

## Gotchas

- Player trapped below a one-way drop → no path back with the abilities held then → the check
  finds it; add a way up or move the drop after the needed ability.
- Boss skipped with an early ability → a gate also opens with something found before → check
  which ability sets open each gate.
- Backtracking is boring → the same path back every time → shortcuts and new routes opened by
  the new ability.
- Players miss the critical path → gates not readable → visual language per gate type, map
  markers.
- Saves too far apart → long walks after death → save rooms within the spacing; the check
  warns.
- Room transitions hitch → whole areas loaded at once → stream per room (`open-world-streaming`
  ideas at a smaller scale).

## Explain to the user

"Your world is now a map of rooms connected by paths that need certain abilities. A script
walks it the way a player would, picking up each ability in turn, and proves that every room
can be reached and that no drop or door can trap the player. Shortcuts bring you back to the
hubs so going back feels rewarding."

## Resources

- `assets/world-graph.json`: example world graph with gates, a one-way drop and saves.
- `scripts/gate_check.py`: reachability by ability stage, softlocks, ability order and save
  spacing; run after any change to rooms or gates.
- `references/metroidvania-recipes.md`: read when designing gates and abilities, building the
  map, or streaming rooms in an engine.

## Related skills

- `level-design`: each room's layout and guidance.
- `platformer`: movement that the gates are made of.
- `combat-design`: bosses as gates.
- `save-systems`: save rooms and state.
- `quest-design`: optional goals across the world.
- `decision-cards`: how every question here is asked.

## Sources

- Mark Brown, "Boss Keys" series (graph analysis of Zelda and Metroid worlds), Game Maker's
  Toolkit.
- Steve Lee, "An Approach to Holistic Level Design", GDC 2017 (critical path and gating).
- Spacing, pacing and gate counts are common practice.
- Last verified: 2026-12-19. `gate_check.py` is tested on fixtures.
