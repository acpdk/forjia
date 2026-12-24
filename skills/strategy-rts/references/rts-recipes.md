# RTS recipes

Contents: selection and orders, fog of war, AI build orders, economy numbers, turn-based and
4X variants.

## Selection and orders

- Box select in screen space against unit screen positions; double-click selects all of that
  type on screen; shift adds; control groups on number keys (ctrl+number to set).
- Orders are commands with targets queued per unit (shift appends); the simulation consumes
  them in lockstep.
- Attack-move: move, but engage enemies within acquisition range on the way.
- Smart right-click: resolve by target (enemy → attack, resource → gather, own building →
  garrison or repair, ground → move).
- Formations: slots from the group's centre facing the destination; move at the slowest
  unit's speed when grouped.

## Fog of war

- Grid of visibility counters per player; each unit adds to the cells in its vision radius
  (line of sight blocked by high ground or walls when the design needs it) on enter and
  removes on exit.
- Three states: unexplored (black), explored but not visible (last seen buildings, grey),
  visible.
- Rendering: upload the grid as a small texture, blur it, sample in the terrain and unit
  shaders; hide enemy units outside visible cells on the simulation side, not only in
  rendering (map hacks).

## AI build orders

```json
{"strategy": "<strategy>", "steps": [
  {"supply": 6, "build": "<worker>"}, {"supply": 8, "build": "<building>"},
  {"supply": 10, "build": "<second building>"}, {"loop": ["<unit>", "<worker>"]}],
 "attack_when_army_value": 600, "counters": {"<enemy unit>": "<strategy that beats it>"}}
```

- The AI scouts at a set time, estimates the enemy's composition, switches to the counter
  strategy listed in `counters`.
- Army value = sum of unit costs; attack when ahead by a margin or at a timing.
- Difficulty: reaction delay, APM cap, build order accuracy; resource bonuses only on labelled
  hard levels.

## Economy numbers (starting points, common practice)

| Item | Start |
|---|---|
| Workers per resource node | 2 to 3 before diminishing returns |
| Income at 5 minutes | Enough for one production building running full time |
| Supply cap | 100 to 200 |
| First attack timing | 3 to 5 minutes in a 20-minute match |

## Turn-based tactics and 4X

- Tactics: action points or move-plus-act per unit, hit chance shown before committing,
  cover with clear icons, enemy intents visible when possible; the counter check still
  applies with damage per turn instead of per second.
- 4X: explore, expand, exploit, exterminate; yields per tile, city growth curves, tech and
  civic trees, diplomacy states; the late game needs automation (governors, queues) to stay
  fast.
