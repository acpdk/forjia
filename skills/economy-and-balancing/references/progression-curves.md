# Progression curves

Contents: curve shapes; anchoring to time; XP tables; cost curves; spreadsheet layout; checking a
curve.

## Curve shapes

| Shape | Formula | Feels like | Use for |
|---|---|---|---|
| Linear | `a + b·n` | steady, predictable | short games, early levels |
| Polynomial | `a · n^k` (k 1.5–3) | gently accelerating | XP per level in most RPGs |
| Exponential | `a · r^n` (r 1.05–1.5) | explosive | incremental/idle games, late-game prestige |
| Logarithmic | `a · ln(n)` | fast start, plateaus | diminishing returns on stats |
| Step | flat with jumps | tiers | gear tiers, area unlocks |

The exponents and ratios are common practice starting points. When income and costs use the same
shape and rate, effort per step stays constant; when costs grow faster than income, each step takes
longer (grind); when slower, the game accelerates.

## Anchoring to time

Design in hours, not in numbers:

1. From the scope plan, list the moments players should reach (first upgrade at hour 2, mount at
   hour 11, max level at hour 30).
2. Estimate income per hour from the sources at that point.
3. Price = cumulative expected income up to the target hour − cumulative mandatory spending,
   minus a margin for optional purchases.
4. Simulate and adjust.

## XP tables

- XP to next level = `base · level^k`. With `base = 100`, `k = 2`: 100, 400, 900, 1600...
- XP earned per hour must grow too (stronger enemies, better quests), or late levels become grind.
- Check: hours per level should follow the plan (often roughly constant, or slowly rising, so
  levels stay frequent enough to feel).

## Cost curves

- Upgrade cost for level n = `base · r^n`. With r = 1.15 cost doubles every 5 levels.
- Pair each upgrade with a benefit curve; if benefits are linear and costs exponential, there is a
  natural soft cap where players stop upgrading. Put it where the design wants it.

## Spreadsheet layout

One sheet per system, one row per item or level, columns for inputs and derived values. Keep
formulas visible (a "formula" column or a note) and export to CSV for the engine and the simulator.
Freeze the header; never hand-copy numbers from the sheet into code.

## Checking a curve

- Plot it (the user can open a CSV in any spreadsheet) and look for kinks.
- Run the simulator at three earn scales.
- Compare with playtest telemetry: hours per level, income per hour, purchases per hour.
