---
name: racing
description: >
  Designs and builds racing games: track layout with corner variety, widths and run-off,
  checkpoints and lap validation against shortcuts, racing lines and AI drivers that follow
  them with braking points, catch-up (rubber banding) that players do not notice, sense of
  speed through camera, effects and audio, ghosts and time trials, and kart items. A script
  checks a track's centreline for corner radii, width, self-crossings, checkpoint order and a
  lap-time estimate. Use for racing, kart, rally, "AI drives badly", "the track is boring".
  Not for vehicle handling (use vehicle-physics) or level layout in general (use
  level-design).
---

# Racing

Delivers races that feel fast and fair: tracks described in `docs/tracks/<name>.json` and
checked by `scripts/track_check.py`, checkpoints and lap rules, AI drivers on racing lines,
catch-up tuned to the chosen feel, speed sensation, and time trials with ghosts.

## When to use

- Racing, kart, rally, combat racing, time-trial or arcade driving games, races inside other
  games (horse races, boat races).
- "The AI drives into walls", "the AI is too good or too bad", "the track is boring",
  "players cut the corner", "it doesn't feel fast".

**Not this skill:** vehicle handling, suspension and tyres (`vehicle-physics`); general level
layout and guidance (`level-design`); camera rig code (`camera-systems`); networked physics
(`netcode-authoritative`).

## Inputs

1. `docs/game-sheet.md` and `.forjia/decisions.json`: arcade, kart or simulation; single
   player, split screen or online.
2. Vehicle numbers from `vehicle-physics`: top speed, grip (friction), turning radius.
3. `game.yaml`: engine and platforms.
4. Choose track tools, AI method and checkpoint logic yourself and say what you chose; ask only
   the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let AI-only races stand in for the
person's laps in step 9.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the race stay close? | Light catch-up hidden in AI pace, never in the player's car (fair) / Strong catch-up and items for the back (party, kart) / None, pure skill (sim, time trial) | *Always*, at step 7 |

## Workflow

1. **Track plan**: a centreline as points with width, written to `docs/tracks/<name>.json` from
   `assets/track.json`; mix fast sweepers, medium corners, one or two hairpins, a long straight
   before a heavy braking zone; landmarks for each sector.
2. **Check**: `python scripts/track_check.py docs/tracks/<name>.json`. Fix corners tighter
   than the car can turn, narrow sections, crossings and checkpoint gaps.
3. **Build** from the centreline: a spline road mesh (engine spline tools, Blender curves),
   kerbs, run-off and barriers that slide cars along instead of stopping them.
4. **Checkpoints**: ordered trigger volumes across the full width; a lap counts only when all
   are passed in order; reset to the last checkpoint when off track or upside down.
5. **Racing line**: compute from the centreline (minimum curvature) or hand-place; store
   target speed per point from `v = sqrt(grip x g x radius)` and braking points before.
6. **AI drivers**: follow the line with look-ahead steering, brake to the target speed,
   overtake by offset lines, avoid by short side offsets; skill as small errors in line, late
   or early braking, and reaction time.
7. **Catch-up**: adjust AI pace by distance to the player within limits; items weighted by
   position in kart games; never change the player's car without telling them.
8. **Speed sense**: field of view widens with speed, camera lag and shake on bumps, motion
   blur and speed lines, close roadside objects, rising engine and wind audio.
9. **Time trials**: ghost recordings (position and rotation per tick, or inputs with a
   deterministic car), split times per sector, leaderboards.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Track width | 10 to 15 m circuits (FIA Grade 1 minimum 12 m), 6 to 9 m kart and arcade tracks | FIA International Sporting Code, Appendix O; common practice |
| Corner speed | `v = sqrt(mu g r)` on a flat corner | Physics |
| Lap length | 60 to 120 s per lap for arcade, 3 laps | Common practice |
| Checkpoints | At least one per corner complex, gaps under a quarter of the lap | Common practice |
| AI look-ahead | 0.5 to 1 s of travel ahead | Common practice |
| Catch-up range | AI pace ±5 % for fair racing | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One checked track, AI on a hand-placed line, checkpoints, 3 laps. |
| indie | Several checked tracks, AI skill levels, hidden catch-up, ghosts, speed effects. |
| aa | Track editor tools, AI overtaking and defending, weather and surfaces, split screen or online. |
| aaa | Licensed or scanned tracks, AI learned from player data, esports features, replays with cameras. |

## Review gate

- **Track** (always): `python scripts/track_check.py docs/tracks/<name>.json --json` exits 0
  for every track.
- **AI race** (always): 10 AI-only laps; a log shows every AI finishes, no AI stuck over 3 s,
  and lap times within 5 % of each other at equal skill.
- **Shortcut test** (indie and up): a scripted car cuts each corner over the run-off; no lap
  counts when a checkpoint is skipped.

## Gotchas

- AI drives into walls → line points too sparse in corners or look-ahead too long at low speed
  → denser points, look-ahead scaled by speed.
- AI too perfect → it brakes exactly at the ideal point → skill-based errors and reaction
  delay.
- Rubber banding felt → AI teleports or exceeds its top speed in view → adjust pace only off
  screen and within its car's limits.
- Laps counted on shortcuts → checkpoints too far apart → more checkpoints, full width.
- Track boring → same radius corners → mix corner radii and elevation; straight before a
  hairpin for overtaking.
- Feels slow at 200 km/h → nothing near the camera, narrow field of view → roadside objects,
  wider field of view at speed, audio.

## Explain to the user

"Each track is checked by a script so every corner is drivable, no part is too narrow and
players can't skip part of a lap. The computer drivers follow a racing line with small human
mistakes, and the race stays close without secretly slowing down your car."

## Resources

- `assets/track.json`: example closed track centreline with width and checkpoints.
- `scripts/track_check.py`: radii, corner speeds, width, crossings, checkpoints and a lap
  estimate; run after any change to a track.
- `references/racing-recipes.md`: read when computing racing lines, writing AI drivers,
  catch-up, ghosts or kart items.

## Related skills

- `vehicle-physics`: the cars.
- `level-design`: sightlines and landmarks along the track.
- `camera-systems`, `game-feel`: chase camera and speed effects.
- `deterministic-simulation`: input-based ghosts and replays.
- `pathfinding`: off-track AI navigation.
- `decision-cards`: how every question here is asked.

## Sources

- FIA International Sporting Code, Appendix O (circuit width requirements).
- Brian Beckman, "The Physics of Racing" series (cornering, grip).
- Gari Biasillo, "Representing a Race Track for the AI" and "Racing AI Logic", *AI Game
  Programming Wisdom*, 2002.
- Lap lengths, checkpoint spacing and catch-up ranges are common practice.
- Last verified: 2026-12-19. `track_check.py` is tested on fixtures.
