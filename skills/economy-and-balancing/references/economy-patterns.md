# Economy patterns

Contents: the five flow elements; drawing the economy; feedback loops; inflation and deflation;
multiple currencies; randomness; dominance.

## The five flow elements

From the internal-economy model in Adams & Dormans (*Game Mechanics: Advanced Game Design*, the
Machinations framework):

| Element | What it does | Examples |
|---|---|---|
| Source | creates resources | quest rewards, enemy drops, passive income, daily login |
| Sink (drain) | destroys resources | shop prices, repairs, ammunition, fees, death penalty |
| Converter | turns one resource into another | crafting, cooking, refining ore into bars |
| Trader | exchanges resources between parties | shops buying loot, player trading |
| Pool | stores resources | wallet, inventory, bank, base storage |

Every currency needs at least one source and one sink; every converter needs its inputs to have
sources.

## Drawing the economy

Write a table in `docs/economy.md`:

| Resource | Sources (rate per hour) | Sinks (rate per hour) | Converters | Cap |
|---|---|---|---|---|

Then the spec JSON for the simulator. When a system is added (a new shop, a new crafting tier),
add its row first; the simulation shows its effect before any code exists.

## Feedback loops

- **Positive feedback** (more resources earn more resources: better gear kills faster, kills drop
  more): makes the leader pull away; good for a feeling of growth, dangerous in competitive play.
- **Negative feedback** (more resources cost more to keep: upkeep, rising prices, rubber-banding):
  stabilises and keeps games close.
- Use positive loops inside a session and negative loops across the meta game, or the late game
  runs away.

## Inflation and deflation

- **Inflation**: income outgrows sinks; prices stop mattering, rewards feel worthless. Signs in the
  simulation: last-third sink ratio under 50 %, final balance far above the dearest item. Fixes:
  late sinks that scale (upgrade tiers, cosmetics, repairs proportional to gear level), caps,
  conversion of surplus into something else (crafting).
- **Deflation**: sinks outgrow income; players stop spending and hoard. Signs: items bought later
  and later than planned. Fixes: lower mandatory sinks, add early income, make the first purchases
  cheap.
- Online economies with trading inflate faster because players duplicate effort; they need sinks
  per trade (fees) and server authority (`multiplayer-design`).

## Multiple currencies

Use a separate soft currency per loop when two loops would otherwise compete for the same money
(crafting materials vs shop gold), or when a resource should not be convertible (a story token).
Each extra currency must be explained to the player; three or more is a lot for a non-RPG.

## Randomness

- Show the odds when they matter to choices.
- Put a floor on bad luck: guaranteed drop after N attempts (pity timer), or a shuffled bag instead
  of independent rolls.
- Simulate random sources by their expected value in the spec, then check variance by playing.

## Dominance

An option is dominated when another is at least as good in every situation. Look for it in:
weapons (damage per second per cost), recipes (value out per value in), builds (a stat that scales
everything). Each option should win somewhere: speed vs power, range vs damage, cheap now vs
strong later.
