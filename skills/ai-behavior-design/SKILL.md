---
name: ai-behavior-design
description: >
  Designs what enemies and NPCs do as the player experiences it: readable awareness states
  (unaware, suspicious, combat, search), fair perception with time to notice, telegraphed
  attacks, barks that explain intent, group roles and attack tokens, and companions that help
  without stealing the spotlight. Writes an AI spec a script checks, then hands implementation to
  the AI and engine skills. Use for "enemies feel dumb or unfair", stealth guards, squads,
  companions, NPC routines. Not for behaviour tree or pathfinding code (use game-ai).
---

# AI behaviour design

Deliver an AI spec per archetype that says, from the player's side, what the character perceives,
which states it goes through, how each state shows itself, how it attacks and how it acts in a
group. A script checks the spec for readability and fairness; the implementation follows in the
upstream AI skills and the engine skill. Players judge AI by what they can see and hear, not by how
clever the code is, so this skill designs the visible behaviour first.

## When to use

- Creating an enemy, a stealth guard, a squad, a boss's behaviour, a companion or a townsperson.
- Playtests say "enemies are dumb", "they saw me through a wall", "they all attack at once",
  "I don't know why they spotted me", "my companion gets in the way".
- Before implementing a state machine or behaviour tree, to know what it must produce.

**Not this skill:** state machines, behaviour trees, utility scoring, GOAP, steering and A*
(`game-ai`, `ai-behavior-trees-utility-ai` upstream; engine AI such as `unreal-behavior-trees`);
attack numbers and encounter composition (`combat-design`); dialogue content of barks
(`dialogue-writing`); voice and sound mixing (`audio-mix`).

## Inputs

- `docs/design.md` (pillars, aesthetics), combat tables from `combat-design`, the level brief.
- `game.yaml` (`genre`, `scope`, `multiplayer`).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide perception values, states and group rules yourself.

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
| How should enemies feel to the player? | fair duellists: readable, they announce what they do / overwhelming: many and relentless, survival is the win / prey: the player is the hunter | *Always*, before step 1 |
| Can the player sneak past enemies? | yes, enemies notice gradually and the player sees it coming / no, enemies always know where the player is (pure action) / sneaking is the main way to play, like *Mark of the Ninja* | before step 2 |
| How do enemies fight as a group? | a few attack at a time while others flank or wait / each fights alone (simplest) / coordinated squads that call out plans ("flanking left!") | before step 6 |
| How much should a companion help? | supports: helps a little, never steals the win or blocks the way / fights alongside as an equal / no companions | before step 1, when the game has companions |

## Workflow

1. **Write the archetype brief** (ask the enemy-feel and companion cards first) with [the
   template](assets/archetype-brief.md): role in the encounter, what the player should learn about
   it, its weakness, its personality in one line.
2. **Design the awareness ladder** to fit the sneaking card: unaware → suspicious (investigate) →
   combat → search → return. Never jump from unaware to combat without a visible step. See
   [readability and fairness](references/readability-and-fairness.md).
3. **Give every state a cue** the player can perceive: pose, animation, bark, sound, icon, light.
   Entering combat always has a sound cue (bark, sting or music).
4. **Set fair perception**: sight range and cone, hearing range, time to notice (a meter that fills
   faster when close and in light), what blocks sight. Perception the player cannot predict feels
   like cheating.
5. **Telegraph every attack** with the windups from `combat-design`; the spec repeats them so the
   checker can enforce them for AI-driven attacks.
6. **Design the group** from the group card: roles (melee, ranged, support, leader), attack tokens
   (how many may attack at once), what the others do while waiting (flank, reposition, taunt,
   cover), and barks that announce group intent ("flanking left!").
7. **Write the spec** from [the template](assets/ai-spec.json) to `docs/ai/ai-spec.json` (all
   archetypes of the game, plus the group rules) and run
   `python scripts/check_ai_spec.py docs/ai/ai-spec.json`.
8. **Hand off** to `game-ai` (choose FSM, behaviour tree or utility) and the engine skill; the spec
   is the acceptance criteria.
9. **Verify in the engine**: `forjia engine run` a test scene where the player approaches from each
   direction; capture each state (`forjia engine capture`) and confirm the cue is visible; then
   `playtesting` with the question "why did it see you?".

## Defaults

| Item | Default | Source |
|---|---|---|
| Awareness states | unaware, suspicious/investigate, combat, search, return | common practice |
| Time to notice in plain sight | 0.5–1.5 s, faster when close or lit; never instant | common practice |
| Vision cone | 90–120° horizontal; never 360° for enemies the player can sneak past | common practice |
| Search duration before giving up | 10–30 s, announced by a bark | common practice |
| Attack telegraph floor | 317 ms (250 reaction + 67 latency) or the combat table's floor | common practice, see `combat-design` |
| Simultaneous melee attackers | 1–2 attack tokens | common practice |
| Cue channels | each state ≥ 1; combat entry includes a sound | common practice |
| Companions | never block the player's path or line of fire; cannot fail the mission alone | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One or two archetypes; idle → combat with a visible "!" and a sound; one attack each. |
| indie | Full ladder, perception values, telegraphs, attack tokens, spec checked per archetype. |
| aa | Squad roles and barks, stealth light/sound model, AI debug overlay showing perception in captures, companion design. |
| aaa | AI designers own archetype specs; perception and tokens tuned with telemetry; automated scenario tests (approach from each side, break line of sight) in CI. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Readable and fair on paper | `python scripts/check_ai_spec.py docs/ai/ai-spec.json --json` | exit 0 |
| States visible in game | `forjia engine capture` of each state in the test scene | every state's cue is visible in its PNG (one line per image saying what shows it) |
| Behaviour runs | `forjia engine run --seconds 30` of the scenario scene, `forjia engine logs` | no errors; state transitions logged in the expected order |
| Players understand it | `playtesting` issue log | no open severity 3–4 issue of type "didn't know why it saw me / attacked" |

## Gotchas

- **Instant detection** → feels like cheating → a notice meter the player can see filling.
- **Unaware → combat with no middle step** → no chance to react or hide → suspicious state with a
  bark and a look-around.
- **Silent state changes** → players think the AI is random → every state has a cue.
- **Perfect aim and perfect knowledge** → unfun, not smart → limit information, add aim error, make
  enemies announce what they do.
- **Everyone attacks at once** → unreadable chaos → attack tokens.
- **Enemies that chase forever** → stealth impossible → search state with a timeout and a "must
  have been the wind" bark.
- **Companion steals kills or blocks doorways** → resentment → companions support and stay out of
  the player's path.
- **"How smart should enemies be?" as an open question** → a non-expert stalls → ask a card with
  concrete feels and example games, plus "Other".
- **Designing the tree first** → visible behaviour is accidental → write the player-side spec first.

## Explain to the user

"I designed how each enemy behaves from your point of view: it first gets suspicious and says so,
then fights, then searches for a while if you hide. You can always see or hear what state it is in,
and big attacks are announced, so players feel outsmarted by fair opponents instead of cheated.
Only two enemies attack at once, while the others move around to keep pressure."

## Resources

- [Readability and fairness](references/readability-and-fairness.md): read at steps 2–6 for the
  awareness ladder, perception, barks, group roles, attack tokens and companions.
- [Archetype brief](assets/archetype-brief.md) and [AI spec](assets/ai-spec.json): fill at steps 1 and 7.
- `scripts/check_ai_spec.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `game-ai`, `ai-behavior-trees-utility-ai` (upstream): implementation patterns.
- `combat-design`: attack timings, roles and encounter composition.
- `level-design`: cover, sightlines and patrol routes in the space.
- `dialogue-writing`: barks; `audio-mix`: making barks audible over combat.
- `animation`: state poses and telegraph animations.
- `stealth`: detection and alert states; `pathfinding` and `crowd-simulation` for movement.
- `decision-cards`: how every question here is asked.

## Sources

- Upstream `game-ai` and `ai-behavior-trees-utility-ai` skills, awesome-gamedev-agent-skills
  (Apache-2.0): implementation hand-off.
- Values in Defaults are common practice in action and stealth games; confirm by playtest.
- Last verified: 2026-12-17.
