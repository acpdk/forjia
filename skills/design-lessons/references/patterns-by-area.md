# Patterns by area

Contents: how to use this list; one section per area (core loop, game feel, pacing, onboarding, level design, combat,
progression and economy, difficulty and fairness, randomness, narrative delivery, UI and
UX, multiplayer and social, monetisation ethics, session design, accessibility,
production); combining patterns.

## How to use this list

Each row is a pattern from `assets/lessons.json` by id. The table shows the idea in a few
words, the example games and whether the source was checked. Run
`python scripts/lessons.py find --kind pattern --area AREA` for the full entry with
`when_to_use`, `how_to_apply` and the citation. A pattern marked (unverified) came from a
book or page that was not opened when the catalogue was written: offer it as an idea and
say so.

## Core loop

| Id | Idea | Example games |
|---|---|---|
| `vary-the-thirty-seconds` | A loop fun in under a minute, its context (space, enemies, tool, goal) changed every few loops | *Halo: Combat Evolved* |
| `interesting-decisions` | Every choice has a trade-off, a situation where each option wins, the information to decide and a clear response | *Sid Meier's Civilization* |

## Game feel

| Id | Idea | Example games |
|---|---|---|
| `responsive-controls` (unverified) | The core verb answers on the next frame with a sound and a visual effect, tuned before any content | *Super Mario Bros.* |

## Pacing

| Id | Idea | Example games |
|---|---|---|
| `peaks-and-valleys` | Build up, peak, fade, then a short rest (30–45 s in the source); vary frequency, not difficulty | *Left 4 Dead* |

## Onboarding and teaching

| Id | Idea | Example games |
|---|---|---|
| `teach-through-the-first-level` | Teach through the first level, not a manual | *Super Mario Bros.* (1985) |
| `four-step-mechanic-arc` | Introduce, develop, twist, conclude | *Super Mario 3D Land* (2011) |
| `safe-room-then-twist` | Show the rule in a safe room, then turn it on its head | *Portal* (2007), *Portal 2* (2011) |
| `interactive-tutorials` | Teach by doing, with practice that cannot fail | *Portal* (2007) |

Combine `teach-through-the-first-level` with `four-step-mechanic-arc` for the
first world; use `safe-room-then-twist` for each later mechanic.

## Level design

| Id | Idea | Example games |
|---|---|---|
| `landmarks-for-orientation` | Landmarks give direction and a long-term goal | *Half-Life 2* (2004) (unverified) |
| `start-facing-the-path` | Start the player facing the way forward | *Super Mario Bros.* (1985) (unverified) |
| `light-and-lines-guide-the-eye` | Light, colour and leading lines guide the eye | *Mirror's Edge Catalyst* (2016) |
| `breadcrumb-trails` | Breadcrumbs mark the intended route | *Super Mario Bros.* (1985) (unverified) |
| `ability-gating` | Gate areas with abilities the player has learned | *Super Metroid* (1994) (unverified) |
| `loop-back-shortcuts` | Interconnected spaces and loop-back shortcuts | *Dark Souls* (2011) |
| `weekly-silent-playtests` | Playtest every week and never help the tester | *Half-Life 2* (2004) |
| `study-developer-commentary` | Learn from developer commentary tracks (unverified) | *Half-Life 2: Lost Coast* (2005) (unverified), *Portal* (2007) (unverified) |
| `self-sufficient-companion` | Companions who never get in the way | *BioShock Infinite* (2013) |

Guidance tools stack: landmark for the long goal, light and lines for the
next step, breadcrumbs for jumps. Use the lightest tool that works in tests.

## Combat

| Id | Idea | Example games |
|---|---|---|
| `telegraph-attacks` | Telegraph every attack the player must avoid | *Psychonauts* (2005) |
| `readable-attack-phases` | Anticipation, attack and recovery phases | *Dark Souls III* (2016) |
| `push-forward-combat` | Reward aggression instead of hiding | *DOOM* (2016) |

Telegraphs and phases are data; hand the numbers to the combat spec rather than
describing them in prose.

## Progression and economy

| Id | Idea | Example games |
|---|---|---|
| `sources-and-sinks` | Balance every source with a sink (unverified) | *World of Warcraft* (2004) (unverified) |

Model the economy before tuning it; the rest-bonus entry is
unverified, so propose it as an idea, not as a proven result.

## Difficulty and fairness

| Id | Idea | Example games |
|---|---|---|
| `invisible-forgiveness` | Forgive near-misses the player cannot see | *Celeste* (2018) |
| `instant-retry` | Instant respawn, short levels, visible goal | *Super Meat Boy* (2010) |
| `respectful-assist-mode` | Assist options offered without shame | *Celeste* (2018) |
| `player-chosen-challenge` | Let players choose their challenge in play | *flOw* (2006) (unverified) |
| `playtest-then-ease` | Designers overrate how easy their game is | *Dark Souls* (2011) |

Forgiveness the player cannot see and options the player can see
solve different problems; most games need both.

## Randomness

| Id | Idea | Example games |
|---|---|---|
| `input-randomness` | Randomise the options, not the outcome | *Azul* (2017), *Splendor* (2014) |
| `bias-luck-toward-perceived-fairness` | Tune luck to how players perceive it | *Civilization Revolution* (2008) |

Prefer input randomness; when output randomness stays, add bad-luck
protection on the default difficulty.

## Narrative delivery

| Id | Idea | Example games |
|---|---|---|
| `environmental-storytelling` | Let the environment tell what happened here | *BioShock* (2007) (unverified) |

Environmental storytelling is cheapest when planned with the greybox.

## UI and UX

| Id | Idea | Example games |
|---|---|---|
| `diegetic-ui` | Put interface in the world when immersion is the goal | *Dead Space* (2008) |

Diegetic interface trades clarity for immersion; keep a plain option.

## Multiplayer and social

| Id | Idea | Example games |
|---|---|---|
| `reward-positive-behaviour` | Reward good teammates | *Overwatch* (2016) |
| `limited-communication-with-strangers` | Limit communication between strangers to kind signals | *Journey* (2012) |

Positive-signal systems work beside moderation, never instead of it.

## Monetisation ethics

| Id | Idea | Example games |
|---|---|---|
| `cosmetic-only-monetisation` | Monetise cosmetics, never mechanics | *Path of Exile* (2013) |

Cosmetic-only is the stance that avoids every monetisation anti-pattern.

## Session design and respect for player time

| Id | Idea | Example games |
|---|---|---|
| `rest-bonus-not-penalty` | Reward breaks instead of punishing long play (unverified) | *World of Warcraft* (2004) |
| `autosave-and-manual-save` | Autosave often and allow manual saves | *The Last of Us Part II* (2020) (unverified) |

Saving and rest bonuses decide whether a player can stop at any moment
without loss; plan both before the first long level.

## Accessibility

| Id | Idea | Example games |
|---|---|---|
| `accessibility-presets` | Many options plus one-step presets | *The Last of Us Part II* (2020) |
| `skip-or-assist-sections` | Let players skip or assist a blocking section | *The Last of Us Part II* (2020) |
| `navigation-assistance` | Navigation assistance on demand | *The Last of Us Part II* (2020) |

Each option here also has a basic or intermediate guideline behind it.

## Production

| Id | Idea | Example games |
|---|---|---|
| `delay-over-shipping-broken` | Delay rather than ship something that does not gel | *Half-Life* (1998) |
| `cut-at-alpha-add-density` | At alpha, cut and densify instead of adding | *Half-Life 2* (2004) |
| `cut-what-tests-badly` | Cut favourite features that test badly | *Half-Life 2: Episode One* (2006) |

These lessons are about the team, not the player; raise them at milestones.

## Combining patterns

- **A first hour:** teach through the first level, introduce-develop-twist-conclude per
  mechanic, start facing the path, autosave at each checkpoint, assist options from the
  start.
- **A hard action game:** telegraph attacks, readable phases, invisible forgiveness,
  instant retry, respectful assist mode, playtest then ease.
- **A run-based game:** input randomness, bad-luck protection on the default difficulty,
  player-chosen challenge through optional modifiers.
- **A free-to-play game:** cosmetic-only monetisation, reward positive behaviour, and every
  monetisation anti-pattern checked with `review`.
- **Any production:** weekly silent playtests, cut what tests badly, cut and densify at
  alpha, delay rather than ship something that does not gel.

Pick at most four for one decision. More than that stops being a choice and becomes a
checklist, which belongs in the review step instead.
