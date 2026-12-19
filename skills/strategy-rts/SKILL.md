---
name: strategy-rts
description: >
  Designs and builds strategy games, real-time (RTS) and turn-based: economy and build
  orders, unit roles and counters checked with Lanchester's laws, tech trees, fog of war,
  selection, control groups and orders, formations and flow-field movement, AI opponents with
  build orders and scouting, and lockstep multiplayer with replays. A script checks a unit
  roster for dominant units and units with no counter. Use for RTS, 4X, tactics, "one unit
  beats everything", base building with armies. Not for tower defense (use tower-defense) or
  unit movement code (use pathfinding and crowd-simulation).
---

# Strategy and RTS

Delivers a strategy game whose choices matter: an economy with clear trade-offs, a roster in
`docs/units.json` where every unit has a counter (checked by `scripts/counter_check.py`), a
tech tree, readable controls for many units, an AI that plays by the same rules, and the
multiplayer model the genre needs.

## When to use

- Real-time strategy, real-time tactics, turn-based tactics, 4X, grand strategy, base builders
  with armies, auto-battlers with drafting.
- "One unit beats everything", "the economy snowballs", "the AI is dumb or cheats", "too many
  clicks", "how do I make it multiplayer".

**Not this skill:** tower defense (`tower-defense`); movement code for many units
(`pathfinding`, `crowd-simulation`); bit-exact simulation (`deterministic-simulation`); price
curves in depth (`economy-and-balancing`); AI architecture (`game-ai`,
`ai-behavior-trees-utility-ai`).

## Inputs

1. `docs/game-sheet.md`, `docs/pillars.md` and `.forjia/decisions.json`: real time or turns,
   match length, single player campaign or competitive.
2. `game.yaml`: engine, platforms (controller or touch changes controls a lot).
3. Choose formulas, AI architecture and networking yourself and say what you chose; ask only
   the cards below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
option the pillars imply, else the recommended one, record it with `"auto": true`, and let AI
versus AI matches stand in for the person's playtests in step 9.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What is the game mostly about? | Army control and battles, small economy (tactics) / Economy and expansion feeding armies (classic RTS) / Empire management over many turns (4X) | *Always*, at step 1 |
| How long is a match? | 15 to 25 minutes / Under 10 minutes / Hours with saves | *Always*, at step 1 |

## Workflow

1. **Core loop**: gather → build → produce → fight → expand, with the match length chosen.
   Name the one decision that defines each minute (where to expand, what to tech, when to
   attack).
2. **Economy**: 1 to 3 resources with different roles (common and rare); worker saturation per
   resource node; income per minute targets per phase; upkeep or caps to slow snowballing.
3. **Roster** in `docs/units.json` from `assets/units.json`: cost, health, damage per second,
   range, speed and multipliers by tag (armoured, air, light).
4. **Check counters**: `python scripts/counter_check.py docs/units.json`. Every unit needs a
   counter; no unit may win against all others for its cost.
5. **Tech tree**: tiers gated by buildings and time; each tier adds options, not just bigger
   numbers; know the fastest rush and the fastest tech timing.
6. **Information**: fog of war with vision radius per unit; scouting tools; minimap;
   readable silhouettes per role.
7. **Controls**: box and double-click selection, control groups, shift-queued orders, attack
   move, rally points, smart right-click, idle worker button; on controllers, radial menus and
   group cycling.
8. **AI opponent**: build orders as data per strategy, a scouting step that picks a counter
   strategy, attack timing by army value, the same rules and information as the player at
   normal difficulty (handicaps at hard levels said openly).
9. **Multiplayer**: deterministic lockstep with input delay for many units, replays from
   input logs (`deterministic-simulation`); playtest with AI versus AI for balance trends.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Counter strength | A hard counter wins at about 1.5x equal cost | Common practice |
| Army strength model | Lanchester square law for ranged and mixed fights, linear law for one-on-one melee lines | Lanchester, 1916 |
| Match length | 15 to 25 minutes for competitive RTS | Common practice |
| Resources | 2 (one common, one rare) | Common practice |
| Lockstep tick | 10 to 30 Hz simulation, input delay 100 to 200 ms | Bettner and Terrano, GDC 2001; common practice |
| Vision | Units see further than they shoot, except artillery and snipers | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One resource, 3 units in a rock-paper-scissors loop, one AI build order. |
| indie | Checked roster of 8 to 15 units, tech tree, fog of war, control groups, AI with 2 to 3 strategies, skirmish. |
| aa | Several factions, campaign, lockstep multiplayer, replays, observer mode, AI difficulty levels. |
| aaa | Ranked play, balance patches from match telemetry, tournament tools, large-scale simulation. |

## Review gate

- **Roster** (always): `python scripts/counter_check.py docs/units.json --json` exits 0.
- **AI matches** (indie and up): 50 AI versus AI matches per faction pair; a log of win rates
  stays between 40 and 60 % for mirror-skill AIs.
- **Controls** (always): a scripted test selects, groups and orders 100 units; all respond
  within one simulation tick.

## Gotchas

- One unit is always built → dominant cost efficiency → the counter check; raise its cost or
  give it a clear counter.
- First player to expand always wins → income compounds with no brake → upkeep, defender's
  advantage, comeback mechanics.
- AI feels dumb → it follows one build order blind → scouting and counter-picking from data.
- AI feels unfair → it sees through fog or gets free resources at normal difficulty → same
  information, handicaps only on labelled hard levels.
- Units clump and jam → per-unit pathfinding without avoidance → flow fields and crowd
  avoidance.
- Desync in multiplayer → floating point and order differences → lockstep with a deterministic
  core and checksums.

## Explain to the user

"Every unit now has something that beats it, and a script checks that no unit wins against
everything for its price. The economy has brakes so the first lead doesn't decide the match,
and the computer opponent scouts you and adapts without cheating at normal difficulty."

## Resources

- `assets/units.json`: example roster with tags and multipliers.
- `scripts/counter_check.py`: equal-cost Lanchester matchups, dominant units, units without a
  counter; run after any change to the roster.
- `references/rts-recipes.md`: read when building selection and orders, fog of war, AI build
  orders, or turn-based and 4X variants.

## Related skills

- `pathfinding`, `crowd-simulation`: moving armies.
- `deterministic-simulation`: lockstep and replays.
- `economy-and-balancing`: income curves and costs.
- `game-ai`, `ai-behavior-trees-utility-ai`: AI architecture.
- `ui-hud-design`, `input-systems`: control of many units.
- `tower-defense`: the neighbouring genre.
- `decision-cards`: how every question here is asked.

## Sources

- Frederick W. Lanchester, *Aircraft in Warfare: The Dawn of the Fourth Arm*, 1916 (linear and
  square laws).
- Paul Bettner and Mark Terrano, "1500 Archers on a 28.8: Network Programming in Age of
  Empires and Beyond", GDC 2001.
- Dave Pottinger, "Coordinated Unit Movement", Game Developer Magazine, 1999.
- Counter strength, match length and resource counts are common practice.
- Last verified: 2026-12-19. `counter_check.py` is tested on fixtures.
