# MDA and aesthetics

Contents: the framework; the eight aesthetics; mechanics that tend to serve each; writing pillars;
worked examples; the MDA table.

## The framework

MDA (Hunicke, LeBlanc, Zubek 2004) splits a game into three layers:

- **Mechanics**: the rules and data the team builds (jump height, enemy hit points, a crafting
  recipe, a timer).
- **Dynamics**: the behaviour that emerges when players act on those rules (rushing, hoarding,
  bluffing, exploring every corner).
- **Aesthetics**: the emotional response the player has (tension, wonder, pride).

Designers change mechanics; players experience aesthetics. A designer therefore starts from the
target aesthetic and works back; a player starts from the aesthetic and never sees the mechanic.
A small change to one mechanic can change the dynamic and the feeling completely, which is why the
prediction in the MDA table is checked in playtests, not trusted.

## The eight aesthetics

The paper's own one-line definitions, with the question to ask the user:

| Aesthetic | Paper's definition | Ask: does the player want to... |
|---|---|---|
| Sensation | game as sense-pleasure | enjoy how it looks, sounds and feels in the hands? |
| Fantasy | game as make-believe | be someone or somewhere they cannot be? |
| Narrative | game as drama | follow and shape a story? |
| Challenge | game as obstacle course | overcome something hard and get better? |
| Fellowship | game as social framework | play with or against other people? |
| Discovery | game as uncharted territory | explore, find secrets, understand a system? |
| Expression | game as self-discovery | create, customise, leave their mark? |
| Submission | game as pastime | relax and pass time without pressure? |

The paper's examples: Charades (Fellowship, Expression, Challenge); Quake (Challenge, Sensation,
Fantasy, and competition); The Sims (Discovery, Fantasy, Expression, Narrative); Final Fantasy
(Fantasy, Narrative, Expression, Discovery, Challenge, Submission). A big game serves several;
choose the one to three it must never fail.

## Mechanics that tend to serve each aesthetic

Common practice, not rules; confirm in playtests.

| Aesthetic | Mechanics that usually help | Mechanics that usually hurt |
|---|---|---|
| Sensation | responsive controls, layered feedback (`game-feel`), strong audio, readable motion | input lag, muddy effects, long menus between actions |
| Fantasy | a clear role with verbs that match it, a coherent world, diegetic UI | mechanics that break the role (a knight filling spreadsheets) |
| Narrative | choices with visible consequences, pacing between story and play, characters with goals | story that ignores what the player did |
| Challenge | clear failure causes, short retry loops, rising difficulty, mastery headroom | random failure, long walks back after death, unclear rules |
| Fellowship | shared goals, roles that need each other, communication tools, spectating | systems that punish helping others, no way to play with friends |
| Discovery | secrets, systems that combine, landmarks and vistas, curiosity rewards | everything marked on the map, linear corridors |
| Expression | customisation, building, multiple viable strategies, photo modes | one optimal build, cosmetic choices nobody sees |
| Submission | low-stakes loops, gentle progression, no fail states, sessions of any length | timers, punishment for absence, demanding reflexes |

## Writing pillars

A pillar is a design rule a team uses to say no. Format: a short name and one sentence that
demands something specific of every feature.

Test each pillar:

1. **Does it cut something?** Name a plausible feature it rejects. If none, it is too vague.
2. **Is it about the player's experience?** "Uses ray tracing" is a technology choice, not a
   pillar. "Light is the only safe place" is.
3. **Is it distinct from the other two?** Two pillars that always agree are one pillar.
4. **Can a playtest observe it?** "Players stop to look at vistas" can be observed; "the world
   is deep" cannot.

Weak → strong:

| Weak | Strong |
|---|---|
| Fun combat | Every fight is won by reading the enemy, never by mashing |
| Beautiful world | Every vista shows the next place you can reach |
| Great story | The coast remembers what you did: places change after your choices |
| Lots of content | One more night: a run takes 20 minutes and ends on a hook |

## Worked example

Pitch: "A lighthouse keeper defends the coast from storms that carry memories."

- Fantasy: "I am the last keeper, holding back the dark with a lantern and what I remember."
- Aesthetics: Challenge, Discovery, Narrative.
- Pillars: 1. Light is life (every action spends or earns light). 2. The sea remembers (places
  tell what happened, without text dumps). 3. One more night (a night is short and ends on a hook).
- Cut by pillar 1: a free-roaming map with no light cost. Cut by pillar 3: two-hour nights.

## The MDA table

For each mechanic you plan to build, predict the dynamic and name the aesthetic. Example:

| Mechanic | Expected dynamic | Aesthetic |
|---|---|---|
| Lantern burns fuel while lit | players plan routes between fuel caches | Challenge |
| Memory shards replay a scene where found | players search every ruin | Discovery, Narrative |
| Storm intensity rises each night | players invest early in defences | Challenge |

If a playtest shows a different dynamic (players never light the lantern because fuel is too
scarce), change the mechanic, not the aesthetic.
