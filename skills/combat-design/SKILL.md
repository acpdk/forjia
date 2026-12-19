---
name: combat-design
description: >
  Designs fair, readable combat as data: attack phases (windup, active, recovery) with enemy
  telegraphs longer than the player's own anticipation, risk/reward for heavy attacks, damage and
  time-to-kill tables, enemy roles, encounter composition with threat budgets, and difficulty
  curves and options. Use for melee or ranged combat, bosses, "combat feels unfair", "enemies
  are bullet sponges" or "fights are boring". Not for hit feedback and hit-stop (use game-feel)
  or what enemies think and perceive (use ai-behavior-design).
---

# Combat design

Deliver combat that a player can read and master: three tables (combatants, attacks, encounters)
kept as data in the project, a script that checks telegraphs, kill times and the encounter curve,
and a playtested slice. The tables are the single source the engine loads, so tuning never needs a
code change.

## When to use

- Designing a combat system, a weapon set, an enemy roster, a boss or an arena.
- Tuning damage, health, attack timings or encounter difficulty.
- Playtests say "unfair", "I didn't see that coming", "too spongy", "too easy", "button mashing works".
- Adding difficulty levels or assist options to combat.

**Not this skill:** hit feedback, hit-stop and shake (`game-feel`); enemy perception, awareness
states and group roles in behaviour (`ai-behavior-design`); implementing state machines or trees
(`game-ai`, `ai-behavior-trees-utility-ai` upstream); economy of loot and upgrades
(`economy-and-balancing`); shooter-specific ballistics and recoil (`fps-shooter` upstream); stats,
XP and damage formulas of RPGs (`rpg` upstream).

## Inputs

- `docs/design.md` (pillars and target aesthetics): Challenge-first games need tighter windows and
  harder tests; Fantasy- or Narrative-first games need more forgiveness.
- `game.yaml` (`genre`, `scope`, `targets`), the feel spec from `game-feel` (tick rate, buffer).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide timings, numbers and composition yourself.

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
| How hard should fights feel? | fair challenge: deaths feel earned, like *Hollow Knight* / relaxed: forgiving, the story or fantasy comes first / punishing: tight windows, like *Dark Souls* | *Always*, before step 1 |
| How does the player defend? | dodge (move out of the way) / block and parry (stand ground, reward timing) / both (more to learn and tune) / no defence, avoid by positioning (shooters, bullet hell) | before step 1 |
| How many enemies fight at once? | a few at a time, others wait their turn / one-on-one duels / big crowds of weak enemies, like *Vampire Survivors* | before step 5 |
| How much should a boss differ from normal fights? | new attack patterns with clear warnings / bigger version of a known enemy (cheapest) / no bosses | before step 3, when the game has bosses |
| Which difficulty options should players get? | a few sliders (damage taken, enemy aggression, timing windows) / easy, normal and hard presets / none, one difficulty for everyone | before step 9 |

## Workflow

1. **List the player's verbs** after the difficulty and defence cards (Decision points): light
   attack, heavy attack, dodge, block, parry, shoot, each with windup, active and recovery in
   milliseconds (multiples of the step length) and damage, in `attacks.csv`.
2. **Give every commitment a reward.** A longer windup or recovery must buy more damage, range,
   stagger or safety; otherwise the option is dominated and players ignore it.
3. **Design enemies by role** (ask the boss card if the game has bosses) (fodder, ranged, tank,
   support, elite, boss) in `combatants.csv`, with hit points, a threat cost and a target number of
   hits to kill.
4. **Telegraph every enemy attack** in `attacks.csv`: a windup longer than the player's fastest
   attack windup and at least reaction + latency + the player's fastest defence; heavy attacks use
   two channels or more (pose, sound, VFX, voice). See [telegraphs and timing](references/telegraphs-and-timing.md).
5. **Compose encounters** in `encounter-table.csv`: introduce one new enemy type at a time, mix
   roles so the player must prioritise, cap simultaneous attackers as the crowd card chose, and
   order encounters on a rising, sawtooth intensity curve. See [kill times and
   encounters](references/ttk-and-encounters.md).
6. **Check the tables**: `python scripts/check_combat.py --combatants data/combat/combatants.csv
   --attacks data/combat/attacks.csv --encounters data/combat/encounter-table.csv`.
7. **Load the tables in the engine** (the engine skill: Godot resources/CSV import, Unity
   ScriptableObjects, Unreal data tables) so designers tune data, not code.
8. **Playtest a combat slice** (`playtesting`): watch deaths. Every death should be explainable by
   the player in one sentence ("I rolled too early"). Deaths players cannot explain are telegraph
   or readability bugs.
9. **Add difficulty options** as the options card chose (damage taken, enemy aggression, timing
   windows, assist) with `accessibility`; record them in the tables as multipliers, never as
   separate content.

## Defaults

| Item | Default | Source |
|---|---|---|
| Enemy windup | > player's fastest attack windup, and ≥ reaction + latency + fastest defence startup | rule from the brief; floor is common practice |
| Reaction time in the floor | 250 ms | common practice (typical simple visual reaction) |
| Input-to-screen latency in the floor | 67 ms (4 steps at 60 Hz) | common practice; measure per `game-feel` |
| Heavy attack | ≥ 25 % of player HP → two or more telegraph channels | common practice |
| Attack phases | windup / active / recovery, in whole steps | common practice |
| Simultaneous melee attackers | 1–2 (attack tokens) | common practice |
| New enemy types per encounter | 1 | common practice (teach one thing at a time) |
| Fodder hits to kill | 2–3 with the primary attack | common practice |
| Rest between hard encounters | a low-intensity encounter or none | common practice (see `level-design` pacing) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One player attack and one dodge, 2–3 enemy types, tables optional but windups follow the rule. |
| indie | All three tables, checker passes, a combat slice playtested before content production. |
| aa | Per-weapon and per-enemy sheets, frame data captured from animations, difficulty modes as multipliers, telemetry of deaths per encounter. |
| aaa | Combat designers own tables per feature, automated regression of frame data against animation exports, boss reviews at each milestone, balance passes driven by playtest telemetry. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Tables consistent and fair | `python scripts/check_combat.py ... --json` | exit 0: every enemy telegraph above the floor and the player's windup, heavy attacks multi-channel, kill hits in target ranges |
| Telegraphs visible | `forjia engine capture` at the start, middle and end of each heavy windup | the pose or VFX differs clearly from idle in all three |
| Deaths explainable | `playtesting` issue log for the combat slice | no open severity 3–4 issue of type "didn't see it coming" |

## Gotchas

- **Enemy attacks as fast as the player's** → feels cheap → enemies telegraph longer than the
  player anticipates; the player is the fast one.
- **Telegraph by animation only, in a dark scene or off-screen** → unreadable → add sound and a
  VFX flash; off-screen attackers need an audio cue.
- **Heavy attack with no reward** → nobody uses it → more damage, stagger or armour for the commitment.
- **Everyone attacks at once** → chaos → attack tokens: 1–2 melee attackers, others circle or
  reposition.
- **Bullet sponges** → hit points raised to make enemies "harder" → raise threat with behaviour,
  composition and telegraph variety instead.
- **Two new enemy types in one encounter** → the player cannot tell which killed them → one at a time.
- **Difficulty as separate content** → doubles the work → multipliers on the same tables.
- **Numbers in code** → every tweak is a build → load from the CSV or data asset.
- **"How hard should it be?" as an open question** → a non-expert stalls → ask a card with
  concrete levels and example games, plus "Other".
- **Recovery shorter than the enemy's punish window** → no risk → recovery must leave a window the
  enemy can punish, or the risk/reward collapses.

## Explain to the user

"I wrote combat as three tables: what each attack does and how long it takes, how tough each enemy
is, and which enemies appear together. Enemies always wind up long enough for a player to react,
with a sound and a pose for the big hits, so every death feels like the player's mistake and not the
game's. A check confirms this every time we change a number."

## Resources

- [Telegraphs and timing](references/telegraphs-and-timing.md): read at steps 1–4 for attack
  phases, the readable floor, telegraph channels and risk/reward.
- [Kill times and encounters](references/ttk-and-encounters.md): read at steps 3, 5 and 9 for TTK,
  roles, composition, threat budgets, attack tokens, difficulty curves and options.
- Templates: [combatants](assets/combatants.csv), [attacks](assets/attacks.csv),
  [encounter table](assets/encounter-table.csv); copy to `data/combat/`.
- `scripts/check_combat.py`: run at step 6 after every change. `--help`, `--json`; exit 0 pass,
  1 problems, 2 bad input.

## Related skills

- `mechanics-design`: verbs, choices and dominant strategies across the whole game.
- `game-feel`: hit-stop, shake, flash and buffers for the player's verbs.
- `ai-behavior-design`: what each role does between attacks; who holds attack tokens.
- `level-design`: arena space (combat rooms ≥ 3–4 × capsule width) and pacing.
- `animation`: poses that make windups readable.
- `economy-and-balancing`: upgrades that change damage and HP over time.
- `accessibility`: difficulty and assist options.
- Upstream `game-ai`, `fps-shooter`, `rpg`: implementation and genre specifics.
- `fighting-game`: frame data, frame advantage and combos; `ragdoll-physics` for hit
  reactions.
- `decision-cards`: how every question here is asked.

## Sources

- Swink, S. *Game Feel*, 2008 (responsiveness and anticipation).
- Upstream `fps-shooter` and `rpg` skills, awesome-gamedev-agent-skills (Apache-2.0): time-to-kill
  and damage-table framing, rewritten here.
- Reaction and latency floors are common practice; measure latency per `game-feel`.
- Last verified: 2026-12-17.
