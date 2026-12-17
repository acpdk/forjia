---
name: level-design
description: >
  Designs and reviews game levels: player guidance (starting orientation, lighting, leading
  lines, landmarks, breadcrumbs, movement and sound), teaching one mechanic at a time, gating
  with keys and abilities, pacing and intensity curves, environmental storytelling and a
  greybox-first workflow sized from the real controller's metrics. Use for a level, map,
  dungeon or mission layout, "players get lost" or "the level is boring". Not for painting
  tiles (use tilemaps), layout generators (use procedural-gen) or engine scene code (use the
  engine skill).
---

# Level design

Deliver a level that teaches, guides and paces the player without telling them what to do: a
written brief, a level spec (rooms, gates, beats, traversals) that a script checks for soft-locks,
pacing and metrics, a greybox built at true scale through the engine contract, and captures that
show the guidance works. Dressing comes last, after the greybox plays well.

## When to use

- Planning a new level, map, dungeon, mission, arena or hub.
- Building or reviewing a greybox (blockout).
- Playtests report "I got lost", "I didn't know I could do that", "this part drags", "I'm stuck".
- Placing keys, abilities, shortcuts, checkpoints and one-way drops.

**Not this skill:** tile painting and tilemap tools (`tilemaps`); generators and seeds
(`procedural-gen`); jump and movement tuning (`platformer`, `game-feel`); enemy behaviour in the
space (`ai-behavior-design`); encounter numbers (`combat-design`); light colour and mood
(`lighting-and-mood`); the story told by the level (`narrative-structure`).

## Inputs

- `game.yaml` (`dims`, `genre`, `scope`, `engine`) and `docs/design.md` (pillars, core loop) from
  `design-pillars`.
- The player controller script or scene: movement speed, jump velocity, gravity, capsule size.
- The list of mechanics the player has at this point of the game and which ones this level adds.
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide metrics and gating yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What is this level for? | teach the new mechanic safely, then test it / a story moment the player remembers / a hard test of what they already know | *Always*, before step 1 |
| What mood should this level have? | the mood that fits the game's pillars and story here, plus two contrasting ones (e.g. calm and wondrous / tense and dark / frantic) | *Always*, before step 1 |
| How free is the player to roam? | one main path with optional side branches and shortcuts / a straight path (fastest to build and test) / an open area with several ways to the goal (more building and testing) | before step 3 |
| How much should the level guide the player? | subtle hints (light, landmarks, leading lines), more only where testers get lost / clear signs and markers everywhere / almost none, finding the way is the challenge | before step 8 |
| How intense should the level get? | rising in waves with rests before each peak / calm all the way (exploration or story) / constant pressure (short challenge levels) | before step 5 |

## Workflow

1. **Write the brief** with [the level brief](assets/level-brief.md), after the purpose and mood
   cards (Decision points): purpose, new mechanic (at
   most one), beats, landmark, mood, and the one thing the player should remember.
2. **Measure the controller, never assume.** Run a measurement scene through the engine
   (`forjia engine script.add` with a script that holds run + jump and prints apex and reach, then
   `forjia engine run --scene ... --seconds 10` and read the printed line from `forjia engine logs`).
   Record `jump_reach`, `jump_height`, capsule width and height in the spec's `metrics` and set
   `measured: true`. See [pacing, gating and blockout](references/pacing-gating-blockout.md).
3. **Plan the structure.** Ask the roaming card. Write the room graph (exits, `needs`, `grants`),
   the critical path, the golden path most players will take, optional branches and shortcuts.
4. **Plan the teaching** with the four-beat structure common in Nintendo's design practice
   (kishōtenketsu): introduce the mechanic safely, develop it, twist it, conclude with a test.
   One new mechanic at a time. See [guidance and teaching](references/guidance-and-teaching.md).
5. **Plan the pacing** from the intensity card: an intensity value 0–1 per beat, rising in a
   sawtooth, with a rest before each spike and before the climax.
6. **Write the spec** from [the level spec template](assets/level-spec.json) and run
   `python scripts/check_level.py docs/levels/LEVEL.json`. Fix the plan until it passes.
7. **Greybox at true scale** with primitives only (`forjia engine scene.create`,
   `forjia engine scene.add --primitive box --position x,y,z`), one material colour per meaning
   (walkable, climbable, hazard, interactive).
8. **Place guidance** in the greybox, as much as the guidance card chose: starting orientation
   toward the goal, light on exits, leading lines, a landmark, breadcrumbs where a jump is not
   obvious.
9. **Capture the key views** (`forjia engine capture --scene ... --camera ...`): the start view,
   each fork, each landmark reveal. Look at each PNG and write one line: where does the eye go?
10. **Playtest the greybox** (`playtesting`), fix, re-run step 6 after every geometry change, and
    only then hand to art for dressing.

## Defaults

| Item | Default | Source |
|---|---|---|
| New mechanics per level section | 1 | Unity, Level design basics |
| Teaching sequence | show it, try it safely, prove it in a challenge | Unity, Level design basics |
| Structure of a mechanic's use | introduce → develop → twist → conclude | common practice (kishōtenketsu) |
| Required gap | ≤ 0.7 × measured jump reach | common practice |
| Optional/challenge gap | ≤ 0.95 × measured jump reach | common practice |
| High-intensity beats in a row | ≤ 2, then a rest | common practice |
| Beat before the climax | rest (save point, vista, resources) | common practice |
| First beat | teach | common practice |
| Guidance | subtle first; add obvious help only where playtests show players lost | Unity, Level design basics |
| Greybox colours | one colour per meaning, kept through dressing | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One brief paragraph, a short spec (rooms and beats), greybox, one playtest. Skip the metric script if the jump is fixed by an engine template, but still size gaps from it. |
| indie | Full brief and spec, checker passes, captures of every fork and landmark, playtest each level before dressing. |
| aa | Metrics document shared by all levels, greybox review with a second designer, heatmaps or death markers from playtests, re-check after every layout change. |
| aaa | Level metrics are locked per character and vehicle; every level has a beat chart reviewed at milestones; automated reachability tests in CI; separate passes for combat, traversal and narrative layout. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Structure, pacing, teaching, metrics | `python scripts/check_level.py docs/levels/LEVEL.json --json` | exit 0: goal reachable with keys in order, no soft-lock state, teach before test, pacing rules, gaps within metrics |
| Metrics are real | log line from the measurement run (`forjia engine logs`) | values in the spec match the log; `measured: true` |
| Guidance reads | `forjia engine capture` of start view, forks and landmark reveals | for each PNG the brightest, highest-contrast or moving element is the intended way |
| Plays as greybox | `playtesting` issue log for this level | no open severity 3–4 issue about getting lost or stuck |

## Gotchas

- **Dressing before it plays** → art is redone when the layout changes → greybox until the
  playtest passes.
- **Metrics from formulas** → ideal arcs differ from the fixed-step controller → measure in the
  engine and size from the log.
- **Connectivity checked but not order** → a key sits behind its own door → the script tracks keys
  held per state; never replace it with a flood fill.
- **Two-way doors written as one-way, or the reverse** → the check passes a trapping level → write
  each exit as the player can use it.
- **Testing a mechanic before teaching it** → first contact is lethal → first use is safe.
- **Guidance by walls** → lost players need a sightline, a light or a landmark, not a barrier.
- **Leading lines in a corridor** → nothing to choose → guidance matters only where there is a
  choice.
- **Flat pacing** → numbness or boredom → sawtooth with rests.
- **Unsignposted one-way drops** → players feel cheated → telegraph irreversible moves and make
  sure the landing can still reach the goal.
- **"What do you want in this level?" as an open question** → a non-expert stalls → ask a card
  with concrete purposes and moods, plus "Other".
- **Inconsistent visual language** (a climbable ledge colour used on decoration) → broken trust →
  one meaning per colour, everywhere.

## Explain to the user

"I laid the level out with plain blocks at the real size of your character first, so we can play
it before spending time on art. The level teaches one new thing safely, then tests it, and uses
light and landmarks to show the way instead of arrows. A checker confirmed players can always reach
the end and can't get stuck."

## Resources

- [Guidance and teaching](references/guidance-and-teaching.md): read at steps 4 and 8 for the seven
  guidance techniques, the teaching sequence, kishōtenketsu and environmental storytelling.
- [Pacing, gating and blockout](references/pacing-gating-blockout.md): read at steps 2, 3, 5 and 7
  for measuring metrics, the tension curve, gating tools, greybox workflow and 2D vs 3D.
- [Level brief](assets/level-brief.md): fill at step 1.
- [Level spec](assets/level-spec.json): copy at step 6.
- `scripts/check_level.py`: run at step 6 and after every geometry change. `--help`, `--json`;
  exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `design-lessons`: level patterns and anti-patterns with sources.
- `design-pillars`: what the level must serve.
- `tilemaps`: painting 2D levels from the greybox.
- `procedural-gen`: generated variety; author the beats that need intent.
- `combat-design`: encounter tables placed in the level's beats.
- `lighting-and-mood`: final lighting that keeps the guidance the greybox established.
- `narrative-structure`, `quest-design`: story beats and objectives placed in the level.
- `playtesting`: the observation sessions that validate guidance.
- Upstream `platformer`, `camera-systems`: jump tuning and what the camera shows.
- `decision-cards`: how every question here is asked.

## Sources

- Unity Technologies, "Level design basics: Guiding players without telling them" (2026):
  https://unity.com/blog/level-design-basics
- Upstream `level-design` skill, awesome-gamedev-agent-skills (Apache-2.0), rewritten here: room
  graph with keys, pacing check and metric ratios.
- Kishōtenketsu in level design: widely attributed to Nintendo's practice on Super Mario 3D Land
  (Koichi Hayashida, GDC 2012, reported at
  https://www.nintendolife.com/news/2012/04/super_mario_3d_land_director_shares_level_design_inspirations);
  treated here as common practice.
- Last verified: 2026-12-17.

---

Based in part on the `level-design` skill of [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) at commit
`70affc7` (Apache-2.0), rewritten and extended by ForjIA.
