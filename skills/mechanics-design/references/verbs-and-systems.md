# Verbs, rules and systems

Contents: words used here; finding the verbs; strong and weak verbs; the core mechanic and
supporting mechanics; writing a rule; orthogonal mechanics; the interactions table; emergence;
goals and loops; readable state and feedback; examples by genre; cutting.

## Words used here

- **Verb**: what the player does, in their words: jump, shoot, place, swap, talk, hide.
- **Object**: a thing the verb acts on: a platform, an enemy, a tile, a card.
- **Rule**: what the game does when a verb meets an object, with its numbers.
- **Mechanic**: one verb, its rule and its feedback. A mechanic is testable on its own.
- **System**: several mechanics that share state (ammunition, health, position, a deck).
- **Dynamics**: what players actually do with the mechanics over time. MDA (Hunicke, LeBlanc,
  Zubek 2004) names three layers: mechanics, dynamics, aesthetics. The designer writes
  mechanics; dynamics only appear in play, so the sheet predicts and playtests confirm.

## Finding the verbs

1. Read the core loop from `design-pillars`. Each loop step usually hides one verb.
2. Write each verb as one word the player would say. "Manage resources" is not a verb;
   "buy", "spend" and "store" are.
3. Write the object list next to the verbs. A verb with one object is thin; a verb that works
   on many objects is strong.
4. Mark 1–3 verbs core: the ones the player uses every few seconds and the game is about.
5. Everything else is supporting: it feeds the core verbs or gives them context.

## Strong and weak verbs

A strong verb has many uses, many objects and a skill to it. A weak verb does one thing in one
place.

| Strong verb | Why | Weak version |
|---|---|---|
| jump (*Super Mario Bros.*) | moves, attacks, reaches, dodges | a "climb ladder" button |
| portal (*Portal*) | moves you, objects and momentum | a key that opens one door |
| swap (*match-3*) | every move changes the whole board | a "collect" button |
| place (*tower defense*) | where, when and what all matter | a fixed upgrade slot |

Common practice: prefer one verb that works in ten situations over ten verbs that work in one.
Koster (*A Theory of Fun*) argues that fun comes from learning patterns and fades when the
pattern is mastered; a strong verb keeps producing new patterns as objects combine.

## The core mechanic and supporting mechanics

- The core mechanic is what the player does most and what the pillars depend on. Build and
  test it first; nothing else matters if it is not good on its own.
- Supporting mechanics change the context of the core: they add new objects for the core verb,
  new costs, new goals. Each must name the core mechanic it feeds.
- A supporting mechanic that does not touch the core is a separate game. Cut it or make it
  feed the core.
- Keep the core mechanic readable in one sentence: "time moves only when you
  move" (*SUPERHOT*).

## Writing a rule

A good rule has a trigger, an effect, a number and a limit.

| Part | Example: the starting Defend card of *Slay the Spire* |
|---|---|
| trigger | when the player plays it |
| effect | it blocks incoming damage |
| number | 5 damage |
| limit | it costs 1 of the 3 energy of the turn, and the block is gone on the next turn |

Rules without a limit become dominant strategies: the player uses them every time. Rules
without numbers cannot be tested. Write numbers as starting values; they will change.

## Orthogonal mechanics

Orthogonal mechanics differ in kind, not just in amount. Two swords with different damage are
not orthogonal; a sword and a grappling hook are. Orthogonal units or tools each change what
the best move is, so combinations matter.

Test for orthogonality: for each pair, name a situation where A is clearly better and one where
B is clearly better. If one of them is always better, they are not orthogonal: merge, cut or
give the weaker a new property.

Common sources of orthogonality: range vs. reach, speed vs. power, area vs. single target,
now vs. later, safe vs. risky, visible vs. hidden.

## The interactions table

List every pair of mechanics that can meet in play and what happens. Fill the sheet's
`interactions` list from it.

| A | B | Result | Intended? |
|---|---|---|---|
| strength | a card that hits several times | the bonus counts on every hit | yes |
| block | a card that hits for as much as the block you hold | defending becomes attacking | yes |
| strength | strength | the bonus adds up with no limit | check: which fight does it make trivial? |

Read from *Slay the Spire*: three rules that share numbers give more plans than ten that do not.

Rules of thumb (common practice):

- An empty cell means the mechanics never meet; ask whether one of them belongs in the game.
- Every unintended result is either a bug, a dominant strategy or a gift. Decide which.
- Same-mechanic pairs (A with A) find stacking exploits.
- With n mechanics there are n(n-1)/2 pairs plus n self-pairs. Past about ten mechanics, fill
  only the pairs that share state (common practice).

## Emergence

Emergence is behaviour the rules allow but nobody wrote down: rocket jumps, chain reactions,
players herding enemies into traps. It comes from few rules that share state and apply to
everything consistently.

- Make rules general: if fire burns grass, it burns every grass, including the grass under the
  player.
- Make objects respond to the same verbs: if arrows hit enemies, they hit ropes and switches.
- Watch for degenerate emergence: a loop that pays forever with no risk. Cap it with a cost,
  a limit or diminishing returns.
- Write the emergent tricks you find in playtests into the sheet so they are kept on purpose.

## Goals and loops

| Loop | Length (common practice) | Goal example | Reward example |
|---|---|---|---|
| short | seconds | survive this turn with this hand | the enemy falls, a sound |
| medium | minutes | win the fight, choose the next path | a card, gold, a relic |
| long | an hour or more | beat the last boss with this deck | an ending, a harder mode |

- Every loop needs a visible goal, a way to see progress and a payoff.
- The short loop must be good on its own; medium and long loops cannot rescue a dull short loop.
- The long loop gives the short loop meaning. Without it, players ask "why am I doing this?".
- Session length comes from the medium loop: a session should end at a natural stop.

## Readable state and feedback

Salen and Zimmerman (*Rules of Play*) call play meaningful when the link between action and
outcome is discernable (the player can see it) and integrated (it matters later). Apply it:

- Every mechanic needs feedback the player notices at once: sound, motion, a number, a light.
  Hand the timing and intensity to `game-feel`.
- Every piece of state the player decides on must be readable: health, ammunition, cooldowns, enemy
  intent. Hidden state the player needs is a trap, not depth.
- Show the cause of failure. "I died" is useless; "it heard me run" teaches.
- One input should never do two unrelated things depending on hidden state.

## Examples by genre

| Genre | Core verbs (common practice) | Typical supporting mechanics |
|---|---|---|
| platformer | run, jump | dash, wall jump, collectibles |
| shooter | move, aim, shoot | reload, swap weapon, cover |
| puzzle | move or swap | undo, hints, special pieces |
| roguelike | move, attack | items, permadeath, generated floors |
| deckbuilder | play card | draft, upgrade, relics |
| tower defense | place, upgrade | target priority, sell, abilities |

Genre skills (`platformer`, `fps-shooter`, `puzzle`, `roguelike`, `card-game`,
`tower-defense`, `rpg`) own the genre-specific numbers.

## Cutting

- Cut verbs that the player uses less than once per session (common practice), unless they
  are a set piece the pillars need.
- Cut mechanics that serve no pillar. The checker fails a mechanic with no pillar.
- Cut a mechanic when another does the same job with fewer rules.
- Merge two buttons that are never pressed in the same situation.
- Before adding a mechanic, ask whether a new object for an existing verb gives the same
  variety. It usually does, at a fraction of the cost.
