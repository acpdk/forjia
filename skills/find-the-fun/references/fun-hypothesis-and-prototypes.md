# Fun hypothesis and prototypes

Contents: why a hypothesis · writing the sentence · tying it to pillars and aesthetics · the
expected moment · several loops · choosing the test build · paper prototypes · greybox ·
engine prototypes · what stays out · examples · common mistakes

## Why a hypothesis

A prototype without a stated question "has potential" forever. Writing the fun claim as a
hypothesis turns a playtest into an experiment: the round either shows the claimed behaviour or
it does not. Valve's 2009 GDC talk on playtesting frames designs as hypotheses and playtests as
experiments; Tracy Fullerton's playcentric method sets player experience goals first and tests
prototypes against them.

## Writing the sentence

Use one sentence per core loop:

> Players enjoy **X** because **Y**.

- **X** is an action the player repeats: a verb plus its object ("cleaning a surface strip
  by strip", "chaining jumps between moving platforms", "trading cards with neighbours").
- **Y** is the cause of the pleasure: a tension, a choice, a discovery, a mastery curve, a
  social payoff ("each clean strip shows at once how much is left").

Tests for a good sentence:

1. A stranger can read it and know what to build in a day.
2. It names something you can watch: a hesitation before a choice, a grin after a near miss, a
   player explaining a plan aloud.
3. It can be false. "Players enjoy the game because it is fun" cannot fail; rewrite it.
4. It contains one loop. Two "and"s usually mean two hypotheses.

## Tying it to pillars and aesthetics

Every hypothesis lists the pillar ids it serves (from `docs/design.md`, written by
`design-pillars`) and the target MDA aesthetic it should produce. If no pillar needs the loop,
the test answers the wrong question: either the loop is a side feature, or the pillars are
missing something the person must decide.

| Target aesthetic | What the Y clause usually names |
|---|---|
| Challenge | a skill edge: just-possible timing, a readable risk |
| Discovery | a reward for curiosity: a secret, a new rule, a hidden room |
| Expression | ownership: the player's build, layout or style shows |
| Fellowship | other people: cooperation, rivalry, shared jokes |
| Fantasy | being someone: a role the actions make believable |
| Sensation | the body: rhythm, speed, impact |
| Narrative | a story the player cares about, told through play |
| Submission | a calm pastime: low pressure, steady progress |

Table rows are common practice, read from the MDA aesthetics list; they are prompts, not rules.

## The expected moment

Before the test, write the visible moment that would show the hypothesis is true:

- "Before the last hand, players stop and count aloud whether the risky play pays."
- "After a fall, players restart within 5 seconds without being asked."
- "Players point at the screen and tell the observer about a combo they found."

This is what observers time ("minutes to first fun moment") and what the round decision is
compared against.

## Several loops

Write the core loop first (seconds to a few minutes). Add a session-loop hypothesis (one
sitting) only for indie scope and above, and only after the core loop passes; a strong meta
loop cannot rescue a dull core loop, it only hides it for a few sessions.

## Choosing the test build

Pick the cheapest build that can show the expected moment.

| Question depends on | Build | Typical cost (common practice) |
|---|---|---|
| Rules, choices, economy, turn order, information | `paper` | hours |
| Space, movement routes, line of sight, pacing between rooms | `greybox` | a day or two |
| Timing, physics, controls, camera, real-time feel | `engine_prototype` | days |

When in doubt, start on paper. Rob Davis's GDC Europe 2011 talk describes a tabletop version
of a digital racing game built to find the fun before any code. Fullerton's book has readers
prototype and playtest on paper before going digital.

## Paper prototypes

- Index cards, dice, tokens, a sheet of graph paper for the map.
- The designer runs the "computer" (enemy turns, hidden information) silently and by fixed
  rules written beforehand, so they do not adjust to the player's mood.
- Real-time games can still be paper-tested for their choices: freeze time and ask the player
  to say their move within a few seconds.
- Write the rules on one page. If the rules take more than one page, the loop is not yet small.

## Greybox

- Untextured boxes, default materials, the engine's default font.
- One room or one short route that forces the core choice several times.
- Debug text for the values under test (what is left of each resource, time to first success).

## Engine prototypes

- Built by `prototype-fast` in a throwaway folder, never inside the shipping project.
- Only the verb is real: controls, timing, camera if the question needs it.
- Placeholder art only. One debug sound is fine when sound is part of the feedback.
- Instrument the measures: log replay starts, session length and quit points to a file so the
  round has numbers without a stopwatch.

## What stays out until the gate passes

- Final art, animation polish, music, voice.
- More than one level or area beyond what the test needs.
- Story, dialogue, lore, cutscenes.
- Menus beyond start and restart, settings, saves, progression meta.
- New features added "to make it more fun". One change per round, chosen from observations.

Polish makes a flat loop look finished and testers react to the look, not the loop. The gate
exists so this work starts only on a proven core.

## Examples

Shipped games, written as the sentence they could have tested (this skill's reading, not their
developers' words). They show the shape; your sentence comes from your own idea.

- *Balatro*: "Players enjoy bending the score of a poker hand because each new joker makes them
  see the same cards in another way." Build: paper, with a deck and written jokers.
- *PowerWash Simulator*: "Players enjoy cleaning a surface strip by strip because each pass shows
  its result at once." Build: engine prototype (the feel of the jet is the question).
- *Papers, Please*: "Players enjoy checking documents against changing rules because every
  mistake costs their family and every kindness breaks a rule." Build: paper.

## Common mistakes

- Hypothesis about content ("players enjoy the forest level") instead of the loop.
- Hypothesis that cannot fail ("players will find it engaging").
- Testing two loops at once and not knowing which one made people replay.
- Choosing an engine build because it feels like progress when paper would answer the question.
- Writing the hypothesis after the test to fit what happened.
