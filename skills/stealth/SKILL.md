---
name: stealth
description: >
  Designs and builds stealth games: perception with vision cones, peripheral vision, light
  and shadow, stance and movement noise, a suspicion meter that fills and decays with clear
  feedback, alert states (unaware, suspicious, searching, alert, returning), searches that
  give up, readable guard patrols, level layouts with multiple routes, hiding spots and
  distractions, and fair detection timing. A script turns perception numbers into time to
  detect per distance, light and stance and checks them against fairness targets. Use for
  stealth, "guards see me through walls", "detection is instant", sneaking sections. Not for
  combat AI (use ai-behavior-design) or AI code (use game-ai).
---

# Stealth

Delivers sneaking that players can read and master: perception numbers in
`docs/stealth.json` checked by `scripts/detection_check.py`, an alert state machine with
feedback for each state, levels built around patrols and routes, and a bot run that proves
the dark is safe and the light is not.

## When to use

- Stealth games, stealth sections in action games, infiltration levels, hide-and-seek horror.
- "Guards see me instantly", "they see me through walls", "darkness doesn't help", "I can't
  tell if they saw me", "guards forget too fast", "stealth is trial and error".

**Not this skill:** enemy combat behaviour once the fight starts (`combat-design`,
`ai-behavior-design`); AI code architecture and perception code (`game-ai`,
`ai-behavior-trees-utility-ai`); sound occlusion implementation (`spatial-audio`); general
level guidance (`level-design`).

## Inputs

1. `docs/game-sheet.md` and `.forjia/decisions.json`: pure stealth or stealth as an option,
   what happens on detection.
2. The player's movement speeds and stances; the camera (third-person sees around corners).
3. `docs/accessibility-checklist.md`: options for detection speed and visual cues.
4. Choose perception formulas and state timings yourself and say what you chose; ask only the
   card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and use the bot routes of step 9 instead of
a person's playtest.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What happens when a guard spots you? | An alert and a fight or escape, the level goes on (forgiving) / Restart from the last checkpoint (pure stealth) / Guards call others and search, no fail (systemic) | *Always*, at step 3 |

## Workflow

1. **Perception numbers** in `docs/stealth.json` from `assets/stealth.json`: vision range and
   cone, peripheral cone and its factor, light levels and their factors, stance factors,
   suspicion fill rate, thresholds, decay, and the fairness targets.
2. **Check**: `python scripts/detection_check.py docs/stealth.json`. Detection close in the
   light must give time to react; crouching in the dark at mid range must be safe.
3. **Alert states**: unaware → suspicious (looks, approaches the last noise) → searching
   (checks nearby spots for a set time) → alert (combat or chase) → returning (back to patrol,
   slightly more watchful). Each state has a sound, a voice line and an icon.
4. **Vision**: cone test, then line of sight to several points on the player (head, chest,
   feet); visibility = light at the player x stance x distance falloff x movement factor.
5. **Hearing**: noise events with a radius by action and surface (running on metal is loud);
   walls reduce radius; guards investigate the noise position, not the player.
6. **Feedback**: a suspicion meter on the guard or at the screen edge pointing to them, a light
   gem or visibility indicator for the player, clear outlines for hiding spots.
7. **Level layout**: at least two routes per area (high, low, around), patrols with readable
   loops and pauses, hiding spots and distractions near hard crossings, light sources the player
   can switch.
8. **Fair rules**: guards do not see through foliage marked as cover, do not detect a player
   they cannot see, and give up a search after its time.
9. **Bot routes**: a bot follows a known safe route (dark, crouched) and a known unsafe one; the
   log shows detection only on the unsafe route.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Main vision cone | 90 to 120 degrees, 15 to 25 m | Common practice |
| Peripheral vision | Up to 180 degrees at a quarter of the fill rate | Common practice |
| Minimum time to detect at close range in light | 0.5 s or more | Common practice (human reaction time is about 0.25 s) |
| Darkness | Crouched in darkness at 5 m or more is never detected by sight | Common practice |
| Search time | 15 to 30 s, then return to patrol | Common practice |
| Suspicion decay | Starts after 2 s without seeing the player | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Vision cones, one alert state, restart on detection. |
| indie | Checked perception numbers, full state machine with feedback, noise, levels with routes and hiding spots, bot routes. |
| aa | Guard communication, body discovery, disguises, dynamic lights, difficulty options for detection. |
| aaa | Systemic AI reacting to many signals, procedural searches, accessibility suites for perception cues. |

## Review gate

- **Perception** (always): `python scripts/detection_check.py docs/stealth.json --json`
  exits 0.
- **Bot routes** (indie and up): the safe route is never detected and the unsafe route is
  detected in every run (5 runs each), from the log.
- **Feedback** (always): a capture shows each alert state's icon and sound cue; judged by a
  reviewer agent or the person.

## Gotchas

- Instant detection → visibility jumps to full at close range → fill time even at point blank,
  with a visible meter.
- Guards see through walls → only the cone is tested → line of sight to body points.
- Darkness does not help → light not sampled at the player → light probes or a light grid at
  the player's position.
- Trial and error → patrols unreadable or random → loops with pauses and voice lines.
- Guards forget at once → no searching state → search for a set time, then return.
- Player unsure if seen → no feedback → meters, sounds, icons per state.

## Explain to the user

"Guards now fill up a suspicion meter based on how close you are, how lit you are and whether
you're crouching, so being seen is never instant and darkness really protects you. A script
checks those numbers against fairness rules, and a test bot proves the dark route is safe and
the lit one isn't."

## Resources

- `assets/stealth.json`: example perception numbers and fairness targets.
- `scripts/detection_check.py`: time to detect per distance, light and stance, against the
  targets; run after changing any perception number.
- `references/stealth-recipes.md`: read when writing perception code, the alert state machine,
  noise propagation or the visibility indicator.

## Related skills

- `game-ai`, `ai-behavior-trees-utility-ai`: perception and state code.
- `ai-behavior-design`: what guards want and how they react.
- `level-design`: routes, sightlines and hiding spots.
- `spatial-audio`: footsteps and occlusion.
- `accessibility`: detection speed options and cues.
- `decision-cards`: how every question here is asked.

## Sources

- Randy Smith, "Level Design and Stealth Gameplay" (Thief series) talks, GDC.
- Thief: The Dark Project developer postmortems (light gem, sound propagation), Game Developer
  Magazine.
- Human simple reaction time about 0.25 s: Robert J. Kosinski, "A Literature Review on
  Reaction Time", Clemson University, 2013.
- Cone sizes, ranges and timings are common practice.
- Last verified: 2026-12-19. `detection_check.py` is tested on fixtures.
