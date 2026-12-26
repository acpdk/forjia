---
name: animation
description: >
  Plans and reviews game animation with the 12 principles applied to games: short player
  anticipation for responsiveness, longer enemy telegraphs, control-return frames and cancel
  windows, slow in and slow out, consistent exaggeration, secondary motion by physics and
  pose-to-pose work, recorded in a frame-data table that a script checks. Use for attacks,
  movement sets, "controls feel sluggish", "enemy attacks are unfair", animation lists or frame
  data. Not for engine state machines (use the engine animation skill), damage and encounter
  design (use combat-design) or hit-stop and screen shake (use game-feel).
---

# Animation

Delivers an animation list with a frame-data table (`frame-data.csv`) for every action that
gameplay depends on, plus the principles each animation must follow. The table makes timing a
design decision instead of an accident: how long the player waits before an attack lands, when
control comes back, and how long an enemy warns before it strikes.

## When to use

- Planning the move set of a player character, enemy or boss.
- Controls feel sluggish, floaty or stiff; enemy attacks feel unfair or unreadable.
- Producing or reviewing animations (keyframed, mocap or generated).

**Not this skill:** state machines, blend trees and engine import (`godot-animation`,
`unity-animation` and the other engine skills), hit-stop, screen shake and juice (`game-feel`),
rigging and clip export in Blender (`blender-rigging-anim`), damage, encounter and
combat timing design (`combat-design`), pixel-art animation (`art-2d`), cutscene shots
(`cinematics-and-camera`).

## Inputs

1. `game.yaml`: `genre`, `dims`, `scope`, target frame rate if listed.
2. The design document: player verbs, enemy types, combat or movement rules.
3. Character sheets from `character-design` (proportions and personality shape the motion).
4. The combat timing table from `combat-design` when it exists: it decides the windup, active and
   recovery a move needs; this skill makes the animation hit those frames and adds the
   control-return frame and the animation principles.
5. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
   still open.
6. The style family's profile for this stage: `docs/art-direction.md`, or `python
   <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before
   it exists (`art-style-profiles`). Follow its rules and budgets; record any change with its
   reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should moving and attacking feel? | Snappy and arcade (short wind-ups, fast control return, like *Celeste*) / Weighty and deliberate (longer wind-ups and follow-through, like *Dark Souls*) / Floaty (slow arcs, gentle landings) | *Taste.* *Always*, before step 2; ask for one or two games whose feel they like |
| How fair and readable should enemy attacks be? | Clear long warnings (easy to read and dodge) / Shorter warnings for skilled players (harder, still answerable) / Mixed: weak enemies warn long, bosses vary | *Taste.* Before step 4, when enemies attack |
| How exaggerated should the motion be? | Moderate, one level for the whole cast (believable but lively) / Strong, cartoony squash and stretch (like *Cuphead*) / Subtle and realistic | *Taste.* Before step 5; show one key pose at each level when cheap |
| How many animations for the first version? | Only the core loop actions (fastest to playable) / Full move list for each character (more polish, more time) | Before step 1, when `scope` is indie or larger |

## Workflow

1. **List actions** per character (ask the how-many card first): locomotion, actions, reactions,
   idles, transitions. Mark which ones gameplay depends on; those get frame data.
2. **Fill the frame-data table** from `assets/frame-data.csv`: `startup` (anticipation),
   `active` (the action happens), `recovery`, and `control_return` (the frame where input is
   accepted again; the start of the cancel window). Use the game's simulation frame rate. Ask
   the feel card (Decision points) and set the timings from the answer.
3. **Player actions: responsive first.** Keep player anticipation short; Cooper notes that too
   little anticipation makes an action weightless and too much makes it unresponsive. Sell weight
   in the follow-through instead, and give control back before the follow-through ends.
4. **Enemy actions: readable first.** Ask the enemy-warning card. Make enemy telegraphs longer than
   the player's anticipation so the player can dodge or block (Cooper). For each enemy attack, name
   the player action meant to answer it in `answered_by`; the script checks the telegraph is longer
   than that action's startup.
5. **Apply the principles** (details in `references/principles.md`); ask the exaggeration card: slow
   in and slow out for weight, arcs (break them on purpose for impacts), consistent exaggeration
   across the whole cast, squash and stretch through limb extension when the rig cannot scale bones,
   secondary action layered additively.
6. **Secondary motion by physics.** Cloth, hair and loose parts on physics or spring bones so they
   keep moving across animation changes, instead of keying them into every clip.
7. **Work pose to pose**: key poses first, review timing with the user, then breakdowns and
   polish. Gameplay animations change often during development; Cooper prefers pose to pose for
   that reason.
8. **Check the table**: `python scripts/check_frame_data.py frame-data.csv`.
9. **Test in game**: capture the action with input display; compare real timing with the table.
10. **Hand off** implementation (state machine, root motion, cancel windows as animation
    events) to the engine skill and impact feedback to `game-feel`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Workflow | Pose to pose | Cooper, Game Anim (via Game Developer) |
| Player anticipation | As short as the action's weight allows; weight goes into follow-through | Cooper |
| Enemy telegraph | Longer than the startup of the player action that answers it | Cooper (principle); the comparison rule is this skill's check |
| Control return | Before the end of the follow-through; marked per action | Cooper |
| Exaggeration | One level for the whole project | Cooper |
| Secondary motion | Physics/spring bones for cloth, hair, loose parts | Cooper |
| Frame data unit | Frames at the gameplay simulation rate, plus milliseconds in reviews | Common practice |
| Animation sample rate | Same as gameplay rate (often 30 or 60 fps) | Common practice |

The numbers in `assets/frame-data.csv` are illustrative examples, not standards; set real values
by playtesting the feel the user chose.

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Core loop actions only; frame data for attacks and dodges. |
| indie | Full move list, frame-data table checked by the script, in-game capture of each gameplay action. |
| aa | Animation style guide (exaggeration level, timing ranges), mocap cleanup rules, enemy telegraph review in playtests. |
| aaa | Frame data generated from the engine and compared with the design table in CI; locomotion system specs; facial animation pipeline; animation budget per character. |

## Review gate

- **Frame data** (always for actions with gameplay timing):
  `python scripts/check_frame_data.py frame-data.csv [--json]`. Pass: exit 0; every action's
  `control_return` lies between the end of the active frames and the end of the action; every
  enemy attack names its answer and telegraphs longer than that answer's startup.
- **In-game capture** (indie and up): a video or frame capture per gameplay action (use
  `forjia engine capture` for stills or the engine's recorder) whose measured timings match the
  table within one frame.

## Gotchas

- Long wind-up on player attacks → controls feel sluggish → shorten startup, move weight into
  follow-through, add a cancel window.
- Enemy attacks as fast as the player's → feel unfair → lengthen telegraphs and pair each with a
  readable pose and VFX (`vfx`).
- Control only returns on the last frame → the game feels unresponsive even with short startups →
  set `control_return` earlier and blend out.
- Cloth keyed by hand in every clip → pops at transitions → move it to physics or spring bones.
- Exaggeration differs between animators → the cast looks like different games → write the
  exaggeration level in the style guide and review side by side.
- Linear interpolation everywhere → robotic motion → ease in and out except at impacts.
- "What feel do you want?" asked as an open question → a non-expert stalls → ask the feel card
  with concrete options and example games, plus "Other" for their own words.
- Timing designed at 30 fps, game runs at 60 → frame counts halve in meaning → record fps in the
  table and convert.

## Resources

- `assets/frame-data.csv`: frame-data template with example rows.
- `scripts/check_frame_data.py`: run after every timing change.
- `references/principles.md`: read when animating or reviewing; the 12 principles with their game
  applications and common fixes.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `art-2d`: 2D characters by frames, or on bones from layered pictures.
- `character-modeling`: deformation the rig depends on.
- `facial-animation`: expressions, lip sync, blinks and gaze on top of body acting.
- `inverse-kinematics`, `procedural-animation`, `motion-matching`, `ragdoll-physics`: runtime
  layers on top of authored clips (foot placement, springs, pose search, physical reactions).
