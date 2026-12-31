---
name: ai-behavior-design
description: >
  Designs what enemies, bosses and companions do as the player experiences it: what they perceive,
  how each state can be read, attacks that can be answered, how a group shares a fight and allies who
  help without getting in the way. Checks the design with a script, and the running game with another
  that finds characters stuck, dithering or seeing through walls. Use for "enemies feel dumb or
  unfair", "it saw me through a wall", bosses, squads or companions. Not for people and animals that
  do not fight (use npc-daily-life) or behaviour tree and pathfinding code (use game-ai).
---

# AI behaviour design

Deliver a spec per archetype that says, from the player's side, what the character perceives, what it
does and how the player can tell; then prove in the running game that it behaves so. Players judge AI
by what they see and hear, not by how clever the code is, so the visible behaviour comes first. Which
states a character has, how it thinks and what makes it different come from this game: this skill
gives technique and the mistakes to avoid, not a character to fill in.

## When to use

- Creating an enemy, a guard, a squad, a boss's behaviour or a companion.
- Playtests say "enemies are dumb", "they saw me through a wall", "they all attack at once",
  "I don't know why they spotted me", "my companion gets in the way".
- Before implementing a state machine or behaviour tree, to know what it must produce.

**Not this skill:** townspeople, shopkeepers and animals with a life of their own
(`npc-daily-life`); state machines, behaviour trees, utility scoring, GOAP, steering and A*
(`game-ai`, `ai-behavior-trees-utility-ai` upstream; engine AI such as `unreal-behavior-trees`);
attack numbers and encounter composition (`combat-design`); dialogue content of barks
(`dialogue-writing`); voice and sound mixing (`audio-mix`).

## Inputs

- `docs/design.md` (pillars, aesthetics), combat tables from `combat-design`, the level brief.
- `game.yaml` (`genre`, `scope`, `multiplayer`).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide perception values, states and group rules yourself.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should enemies feel to the player? | fair duellists: readable, they announce what they do / overwhelming: many and relentless, survival is the win / prey: the player is the hunter | *Taste.* *Always*, before step 1 |
| Can the player sneak past enemies? | yes, enemies notice gradually and the player sees it coming / no, enemies always know where the player is (pure action) / sneaking is the main way to play, like *Mark of the Ninja* | *Taste.* before step 2 |
| How do enemies fight as a group? | a few attack at a time while others flank or wait / each fights alone (simplest) / coordinated squads that call out plans | *Taste.* before step 6 |
| How much should a companion help? | supports: helps a little, never steals the win or blocks the way / fights alongside as an equal / no companions | *Taste.* before step 1, when the game has companions |

## Workflow

1. **Write the archetype brief** (ask the enemy-feel and companion cards first) with [the
   template](assets/archetype-brief.md): why this character is in this game, what the player learns from it and
   what it does that no other one here does.
2. **Decide its states from that**, not from a list. If the sneaking card lets the player hide from it,
   it needs three things whatever they are called: a step the player can see before the fight, time to get away in it
   and a way to give up. See [readability and fairness](references/readability-and-fairness.md).
3. **Give every state a cue** the player can perceive, in the language of this game: pose, movement,
   voice, sound, light, icon. The start of a fight must also reach a player who is looking elsewhere.
4. **Set what it perceives** and what blocks it. What the player cannot predict feels like cheating.
5. **Telegraph every attack** with the windups from `combat-design`, or write how else the player can
   avoid it.
6. **Decide how the group stays readable** from the group card: a limit of attackers at once, or
   another way that the spec explains.
7. **Write the spec** from [the template](assets/ai-spec.json) to `docs/ai/ai-spec.json` (all
   archetypes of the game, plus the group rules) and run
   `forjia run ai-behavior-design/check_ai_spec.py docs/ai/ai-spec.json`.
8. **Compare them.** Put the archetypes side by side: if two differ only in numbers, change what one
   of them *does*, or drop it.
9. **Hand off** to `game-ai` (which decision model) and the engine skill; the spec is the acceptance
   criteria.
10. **Prove it in the game** as [checking in the game](references/checking-in-the-game.md) says: the hooks, the
    routes that provoke the usual mistakes, and `check_ai_run.py`. Then `playtesting` with the question
    "why did it do that?".

## Defaults

Starting points for the numbers of a character that needs them, not a shape every character must have.

| Item | Default | Source |
|---|---|---|
| Time to notice, when the player can hide | 0.5–1.5 s, faster when close or lit | common practice |
| Vision cone, when the player can hide | 90–120° horizontal | common practice |
| Search before giving up | 10–30 s, and the player can tell when it ends | common practice |
| Attack telegraph floor | 317 ms (250 reaction + 67 latency) or the combat table's floor | common practice, see `combat-design` |
| Melee attackers at once, when they are limited | 1–2 attack tokens | common practice |
| Cue channels | each state ≥ 1; the start of a fight also one that needs no looking | common practice |
| Companions | never block the player's path or line of fire; cannot fail the mission alone | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One or two archetypes that do one thing well, checked in the game. |
| indie | Every archetype of the game with its spec, its routes and its check in the game. |
| aa | Groups that act together, an overlay that shows perception in captures, companions. |
| aaa | AI designers own archetype specs; perception and tokens tuned with telemetry; automated scenario tests (approach from each side, break line of sight) in CI. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Readable and fair on paper | `forjia run ai-behavior-design/check_ai_spec.py docs/ai/ai-spec.json --json` | exit 0 |
| States visible in game | `forjia engine capture` of each state in the test scene | every state's cue is visible in its PNG (one line per image saying what shows it) |
| They behave in the game | `forjia play run docs/levels/routes/ai/*.json --out .forjia/bot-runs/ai`, then `forjia run ai-behavior-design/check_ai_run.py .forjia/bot-runs/ai --need docs/ai/ai-spec.json` | both exit 0: nobody stuck, going round, dithering or seeing through walls, and every archetype was met |
| Players understand it | `playtesting` issue log | no open severity 3–4 issue of type "didn't know why it saw me / attacked" |

## Gotchas

- **Instant detection in a game where the player hides** → feels like cheating → time to notice, and a
  sign of it that grows.
- **Every enemy patrols, doubts, attacks, searches and returns** → the same guard with other clothes →
  start from what this one is for, and compare the archetypes (step 8).
- **Silent state changes** → players think the AI is random → every state has a cue.
- **Perfect aim and perfect knowledge** → unfun, not smart → limit information, add aim error, make
  enemies announce what they do.
- **Everyone attacks at once by accident** → unreadable chaos → attack tokens, or attacks that can be
  read together.
- **Enemies that chase forever by accident** → hiding is useless → a search that ends, and a sign that it
  ended.
- **The spec passes and the game does not** → nobody looked at the running character → step 10.
- **Companion steals kills or blocks doorways** → resentment → companions support and stay out of
  the player's path.
- **"How smart should enemies be?" as an open question** → a non-expert stalls → ask a card with
  concrete feels and example games, plus "Other".
- **Designing the tree first** → visible behaviour is accidental → write the player-side spec first.

## Resources

- [Readability and fairness](references/readability-and-fairness.md): read at steps 2–6 for
  characters the player can hide from, perception, barks, groups, companions and what shipped games did.
- [Checking in the game](references/checking-in-the-game.md): read at step 10; hooks, routes and how to
  read the answer.
- [Archetype brief](assets/archetype-brief.md) and [AI spec](assets/ai-spec.json): fill at steps 1 and 7.
- `scripts/check_ai_spec.py` (step 7) and `scripts/check_ai_run.py` (step 10): `--help`, `--json`; exit 0
  pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `level-design`: cover, sightlines and patrol routes in the space.
- `animation`: state poses and telegraph animations.
- `stealth`: detection and alert states; `pathfinding` and `crowd-simulation` for movement.
