---
name: economy-and-balancing
description: >
  Designs and balances game economies and progression as data: sources, sinks, converters and
  their rates, item prices against the hour the player should afford them, XP and cost curves,
  spreadsheets as the single source of truth, and an hour-by-hour simulation that checks pacing
  and inflation for slow, average and fast players. Use for currencies, shops, loot, crafting
  costs, upgrade curves, "too much gold", "grindy" or "I can't afford anything". Not for combat
  timings (use combat-design) or monetisation strategy (out of scope).
---

# Economy and balancing

Deliver an economy the player can feel progressing: a spec of every source, sink and price kept as
data, a simulation that shows when each item becomes affordable and whether currency piles up, and
progression curves tuned to the hours in the scope plan. Balance is decided from numbers the script
prints, then confirmed in playtests.

## When to use

- Adding a currency, shop, crafting system, loot table, upgrade tree or XP curve.
- Players report grinding, hoarding, nothing to buy, or one item that makes everything else useless.
- Before a milestone, to check that the economy still matches the planned game length.

**Not this skill:** attack timings, HP and damage (`combat-design`); the stat and modifier code
of an RPG (`rpg` upstream); crafting recipes as gameplay (`survival-crafting` upstream); tower
defense gold per wave (`tower-defense` upstream); real-money monetisation, which ForjIA does not
design.

## Inputs

- `docs/design.md` (pillars, core and meta loops) and the scope plan from `scope-and-milestones`
  (expected hours of play).
- Existing data tables (CSV, spreadsheet, engine data assets).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide rates, prices and curves yourself.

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
| How long should the game last? | the hours in the scope plan / shorter, so it can be finished in a weekend / longer, with a post-game to keep playing | *Always*, before step 2, unless the scope plan sets it |
| How should progress feel? | steady: each purchase takes about the same effort / generous: rewards flow, like a power fantasy / scarce: every coin counts, like a survival game | *Always*, before step 3 |
| How many kinds of money or resources? | one currency plus a few materials / one currency only (simplest to read) / a separate currency per activity (needs more balancing) | before step 1 |
| How should random rewards work? | random, with a guaranteed drop after a few misses / fixed rewards, no luck / pure luck (long dry spells happen) | before step 1, when the game has drops or loot |
| What should players spend on late in the game? | upgrades that keep growing / cosmetics and decoration / repairs and consumables | before step 1, indie scope and above |

## Workflow

1. **Draw the flows.** Ask the currencies, random-rewards and late-spending cards (Decision
   points). List every source (rewards, drops, sales, passive income), every sink
   (prices, repairs, consumables, fees, upgrades), every converter (crafting turns A into B) and
   every currency. Write it as a diagram or table in `docs/economy.md`; a sink missing here is a
   bug later. See [economy patterns](references/economy-patterns.md).
2. **Anchor prices to time.** Ask the game-length card. For each key item, decide the play hour the
   player should afford it (from the scope plan), then derive the price from expected income at
   that hour.
3. **Choose curves** from the progress-feel card, for income, costs and XP (linear, polynomial,
   exponential) on purpose. See [progression curves](references/progression-curves.md).
4. **Keep the numbers in one data file** (CSV or spreadsheet exported to CSV/JSON) that the engine
   loads; no prices in code.
5. **Write the economy spec** from [the template](assets/economy.json) to `docs/economy.json`.
6. **Simulate** average, slow and fast players:
   `python scripts/simulate_economy.py docs/economy.json` and again with `--earn-scale 0.5` and
   `--earn-scale 1.5`. Fix prices, rates or sinks until the average player passes and the slow
   player is late but not stuck.
7. **Check for dominance**: an item, recipe or build that is best everywhere makes the rest
   useless; give each option a situation where it wins.
8. **Playtest** (`playtesting`) and compare real income per hour with the spec; update the spec with
   measured rates and re-run step 6.

## Defaults

| Item | Default | Source |
|---|---|---|
| Model | sources, sinks, converters, traders as flows | Adams & Dormans, *Game Mechanics: Advanced Game Design* (Machinations) |
| Item affordability | within ±25 % of its target hour (at least ±1 h) for the average player | common practice |
| Player spread to simulate | earn scale 0.5 (slow), 1.0, 1.5 (fast) | common practice |
| Inflation guard | late-game sinks remove ≥ 50 % of income; final balance ≤ 2 × dearest item | common practice |
| Mandatory sinks | never push the balance below zero | common practice |
| Data | one table per system, loaded by the engine; formulas documented beside it | common practice |
| Growth | income and costs grow at the same rate unless a phase is meant to feel rich or poor | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One currency, 3–6 prices, a back-of-envelope simulation (run the script once). |
| indie | Full flow table, spec simulated at three earn scales, data-driven prices, playtest-measured income. |
| aa | Several currencies with converters, spreadsheets per system, simulation in CI on every data change, telemetry of income and spend per hour. |
| aaa | Dedicated economy design, Monte Carlo simulation of many player profiles, live tuning through data, sink/source dashboards; online economies add trading and anti-duplication checks with `multiplayer-design`. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Average player on schedule, no inflation | `python scripts/simulate_economy.py docs/economy.json --json` | exit 0 |
| Slow player never stuck | same with `--earn-scale 0.5 --json` | no `mandatory sink` problem (late purchases are expected; tell the user the hours) |
| Fast player no inflation | same with `--earn-scale 1.5 --json` | no `piles up` or `nothing left worth buying` problem (early purchases are expected) |
| Data is the source | grep for prices in code (`rg -n "price|cost" src/` or engine scripts) | prices only in data files |
| Real rates match | `playtesting` session notes with income per hour | within ±25 % of the spec, or the spec updated |

## Gotchas

- **No sinks late in the game** → currency piles up and rewards stop mattering → add late sinks
  (upgrades, cosmetics, repairs, crafting) that scale with income.
- **Prices fixed while income grows exponentially** → everything becomes free → grow costs with income.
- **Mandatory sink bigger than early income** → new players go broke → simulate hour one.
- **Balancing on the designer's own play speed** → the designer is the fast player → simulate slow
  players and measure real ones.
- **Spreadsheet and game disagree** → tuning is lost → the engine loads the exported data; never
  copy numbers by hand.
- **One currency for everything** → one sink drains every system → separate soft currencies per
  loop when they compete.
- **A dominant option** → choices collapse → each option wins in some situation.
- **"Should it be generous?" as an open question** → a non-expert stalls → ask a card with
  concrete feels and example games, plus "Other".
- **Random rewards without a floor** → long droughts feel broken → pity timers or guaranteed drops
  after N attempts.

## Explain to the user

"I mapped where money comes from and where it goes, decided when you should be able to buy each
important item, and ran a simulation of a slow, average and fast player. Prices now arrive on time
and money doesn't pile up uselessly late in the game. All numbers live in one table, so we can tune
them without touching code."

## Resources

- [Economy patterns](references/economy-patterns.md): read at step 1 for sources, sinks,
  converters, traders, feedback loops, inflation and randomness.
- [Progression curves](references/progression-curves.md): read at steps 2–3 for curve shapes, XP
  tables and how to anchor costs to time.
- [Economy spec template](assets/economy.json) and [balance sheet](assets/balance-sheet.csv): copy at
  steps 4–5.
- `scripts/simulate_economy.py`: run at step 6. `--help`, `--json`; exit 0 pass, 1 problems,
  2 bad input.

## Related skills

- `mechanics-design`: progression and reward ethics, dominance checks.
- `design-pillars`: the meta loop the economy feeds.
- `scope-and-milestones`: the planned hours that prices anchor to.
- `combat-design`: damage and HP growth that upgrades buy.
- `quest-design`: quest rewards as sources.
- `multiplayer-design`: trading, duplication and server authority for shared economies.
- Upstream `rpg`, `survival-crafting`, `tower-defense`, `card-game`: genre economies.
- `strategy-rts`: unit counters and resource rates; `data-driven-design` to keep balance
  numbers in checked tables.
- `decision-cards`: how every question here is asked.

## Sources

- Adams, E., Dormans, J. *Game Mechanics: Advanced Game Design*. New Riders, 2012 (internal economy,
  Machinations: sources, drains, converters, traders, feedback).
- Schell, J. *The Art of Game Design: A Book of Lenses*, 3rd ed., CRC Press, 2019 (balance types).
- Last verified: 2026-12-17.
