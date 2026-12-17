# Kill times and encounters

Contents: hits and time to kill; damage tables; enemy roles; encounter composition; threat
budgets; attack tokens; difficulty curves; difficulty options.

## Hits and time to kill

- **Hits to kill** = ceil(enemy HP / damage per hit). Players feel hits, not hit points, so design
  in hits and derive HP.
- **Time to kill (TTK)** = hits × (windup + active + recovery) of the attack used, plus approach
  and dodging time in practice.
- Also compute **hits to kill the player** for each enemy attack; it says how many mistakes a
  player may make.
- The checker prints both for the primary attack. Starting targets (common practice): fodder 2–3
  hits, standard 4–6, tanks and elites 8–15, bosses in phases of 10–20 hits each.

## Damage tables

Keep damage, HP and multipliers in data (CSV, spreadsheet or engine data asset). Columns that pay
off later: damage type, stagger value, armour, difficulty multiplier, upgrade level. Avoid formulas
with many interacting multipliers; each extra multiplier makes balancing exponentially harder.

## Enemy roles

| Role | Job in an encounter | Typical design |
|---|---|---|
| Fodder | pressure, makes the player feel strong | few hits, simple telegraph |
| Ranged | forces movement and target priority | fragile, long telegraph, line visible |
| Tank | blocks space, punishes greed | many hits, slow heavy attacks, weak point |
| Support | buffs, heals or summons; must be killed first | fragile, recognisable silhouette |
| Elite | tests mastery of one mechanic | combinations of the above, distinct look |
| Boss | the exam of a level | phases, each teaching then testing a pattern |

## Encounter composition

- Introduce one new enemy type alone or with known fodder, then combine it with others.
- Mix roles so the player must choose a target (kill the healer first).
- Use the space: ranged enemies on high ground, tanks blocking a corridor.
- Place encounters on the level's pacing curve (see `level-design`): rising sawtooth, rest before
  the climax.

## Threat budgets

Give each enemy type a threat cost (fodder 1, ranged 2, tank 4 in the template). An encounter's
budget is the sum. Higher intended intensity must not have a lower budget than a lower-intensity
encounter; the checker warns when it does. Budgets make "a bit harder" a number instead of a guess.

## Attack tokens

Limit how many enemies may attack at once (1–2 melee attackers is common practice): an enemy must
hold a token to start an attack; others circle, reposition, taunt or wait. The player experiences a
crowd but fights one or two at a time. `ai-behavior-design` decides how waiting enemies behave.

## Difficulty curves

- Across a level: rising sawtooth.
- Across the game: each new area adds one enemy type or mechanic and then remixes known ones.
- Within a boss: phases that each introduce, develop and test one pattern.
- Check with deaths per encounter from playtests: a spike nobody passes on the first three tries is
  a wall, not a challenge.

## Difficulty options

Expose as multipliers on the same tables, never as separate content:

- Damage taken and dealt.
- Enemy windup scale (longer telegraphs on easier settings).
- Attack token count (fewer simultaneous attackers).
- Parry and dodge window size.
- Assists: auto-aim, lock-on, slow motion, skip encounter.

Let players change difficulty at any time (Game Accessibility Guidelines, intermediate tier) and
never shame the choice.
