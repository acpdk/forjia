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
   pillar. "Every enemy shows its attack before you act" is.
3. **Is it distinct from the other two?** Two pillars that always agree are one pillar.
4. **Can a playtest observe it?** "Players stop to look at vistas" can be observed; "the world
   is deep" cannot.

Weak → strong. The strong column writes what a shipped game does as a pillar (this skill's reading,
not its developer's words). Learn how exact it is; write yours from your own idea.

| Weak | Strong | Read from |
|---|---|---|
| Fun combat | Every enemy shows its attack before you act: you lose by a decision, never by surprise | [*Into the Breach*](https://www.wikiwand.com/en/articles/Into_the_Breach) |
| Beautiful world | Every hill hides something and shows it bit by bit; over or around is your choice | [*Breath of the Wild*](https://kotaku.com/breath-of-the-wilds-biggest-design-secret-lots-of-tria-1819113140) |
| Great story | The game remembers what you did, even what you tried to undo | [*Undertale*](https://undertale.wiki/w/Flowey) |
| Lots of content | A run has a clock: 30 minutes at most, then the end comes for you, and the gold you keep buys the next one | [*Vampire Survivors*](https://www.wikiwand.com/en/articles/Vampire_Survivors) |

## Worked example

A shipped game read this way (*Papers, Please*, 2013; the reading is this skill's, not its
developer's). Learn the shape, never take its theme.

- Fantasy: "I decide who crosses the border, and I have a family to feed."
- Aesthetics: Challenge, Narrative, Fantasy.
- Pillars: 1. The desk is the whole game (every story comes to the counter). 2. Rules pile up
  (each day adds one more thing to check). 3. Mercy has a price (kindness costs pay).
- Cut by pillar 1: walking around the town. Cut by pillar 3: a choice with no cost.

## The MDA table

For each mechanic you plan to build, predict the dynamic and name the aesthetic. Example:

| Mechanic | Expected dynamic | Aesthetic |
|---|---|---|
| Pay per person processed before the day ends | players hurry and make mistakes | Challenge |
| A new rule every day | players reread the rulebook and build habits | Challenge |
| Some people beg with wrong papers | players weigh their pay against a stranger | Narrative |

If a playtest shows a different dynamic (players refuse everyone because it is quicker), change the mechanic, not the aesthetic.
