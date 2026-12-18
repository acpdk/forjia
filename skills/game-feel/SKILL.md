---
name: game-feel
description: >
  Makes controls responsive and impacts satisfying: input buffering and coyote time counted in
  simulation steps, feedback tiers that bundle sound, particles, flash, squash, hit-stop and
  trauma-based screen shake in proportion to each event, with shake and flash comfort options.
  Use when the game feels flat, floaty, laggy, weightless or not punchy, or jumps and hits
  should feel good. Not for camera follow (use camera-systems), enemy timing tables (use
  combat-design) or engine input mapping (use input-systems).
---

# Game feel

Deliver controls that answer within a step or two and events that read through proportional
feedback, specified as a feel spec (timing windows, one row per event with its tier and channels)
that a script checks, then implemented through the engine skill and verified by test runs and
captures. Steve Swink defines game feel as real-time control of virtual objects in a simulated
space, with interactions emphasised by polish; this skill owns the control windows and the polish.

## When to use

- A mechanic works but feels weak, floaty, sluggish, laggy or "cheap".
- Jumps get eaten at ledges, presses get dropped just before landing or during an attack.
- Adding or tuning hit-stop, shake, flash, squash and stretch, particles, rumble, number pops.
- Adding the comfort options that go with them (shake slider, reduce flashing, reduce motion).

**Not this skill:** camera rigs, follow and look-ahead (`camera-systems`, which applies the shake
offset this skill sets); enemy windups and damage numbers (`combat-design`); input action maps and
rebinding (`input-systems`, `forjia engine input.map`); jump arc tuning in depth (`platformer`);
mixing the sounds (`audio-mix`); particle authoring (`vfx`); physics stability (`physics-tuning`).

## Inputs

- `game.yaml` (`engine`, `genre`, `targets`) and `docs/design.md`: a Sensation or Challenge
  aesthetic raises the bar for feel.
- The simulation tick rate (Godot `physics/common/physics_ticks_per_second`, Unity fixed timestep,
  Unreal fixed frame rate if used); default 60 Hz.
- The list of player-facing events (jump, land, hit, get hit, pickup, death, UI confirm).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide all numbers yourself.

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
| How should controls feel? | snappy and arcade, like *Celeste* / heavy and grounded, like *Dark Souls* / floaty and calm, for exploration | *Always*, before step 1 |
| How strong should hits and impacts feel? | clear but light: a short freeze and small shake on big hits only / big and juicy: freezes, shake and flashes on every hit / subtle: sound and small effects, almost no shake | before step 4 |
| How forgiving should timing be? | forgiving: presses just before landing or just after a ledge still count / strict: only exact presses count (for experts) | before step 2 |
| How much screen shake by default? | moderate, with a slider in options / none by default, players can turn it on / full | before step 6 |

## Workflow

1. **Feel it raw.** Ask the controls-feel card (Decision points). Run the mechanic with all effects
   off (`forjia engine run`). Ask: does the input register on the step it should? Can the player
   tell whether it worked? Fix control before polish.
2. **Set the timing windows in steps**, as forgiving as the timing card chose: input buffer, coyote
   time, attack buffer through recovery, hit-stop. Steps are testable; "about 100 ms" is not. See
   [timing windows](references/timing-windows.md).
3. **Hook real events.** Feedback fires from a state change (`landed`, `hit`, `picked_up`), never by
   polling. Under prediction or rollback, fire cosmetic feedback once.
4. **Tier every event** (small, medium, large), as strong as the impacts card chose, and fire one
   bundle per tier from a single `feedback(tier, position)` entry point so the game stays
   proportional. Start with two or three channels; add one at a time until the event reads. See
   [feedback recipes](references/feedback-recipes.md).
5. **Run effects in simulation time.** Hit-stop freezes the world update for N steps while the tick
   keeps counting; shake decays per step; effects end at their rest values.
6. **Add comfort options**: shake slider 0–1 (default from the shake card, below 1), reduce
   flashing, reduce camera motion. With all reduced and sound muted, every medium and large event
   must still read.
7. **Write the feel spec** from [the template](assets/feel-spec.json) to `docs/feel-spec.json` and run
   `python scripts/check_feel.py docs/feel-spec.json`.
8. **Implement through the engine skill**, then **test**: an automated test that presses jump N
   steps before landing and asserts the jump fires; one that presses jump N steps after leaving a
   ledge; two hits 2 steps apart restore normal speed after the longer stop (`forjia engine test`).
9. **Capture** the large-tier event (`forjia engine capture`) and ask the user to play: does it read,
   does anything feel nauseating, does a press during a freeze register after it?

## Defaults

| Item | Default | Source |
|---|---|---|
| Simulation tick | 60 Hz (16.7 ms per step) | common practice |
| Input buffer | 4–8 steps at 60 Hz (6 by default); same time at other rates | kindatechnical, Input buffering, coyote time and game feel |
| Attack buffer | press valid on its step and the next 5 (6 steps) | kindatechnical |
| Coyote time | 5 steps at 60 Hz (3–8) | kindatechnical example; range common practice |
| Hit-stop | ~50 ms (3 steps) for a normal hit, longer for heavier hits, small events none, never above 150 ms | kindatechnical (3 steps); tiers and cap from upstream game-feel |
| Trauma per tier | small 0.1–0.2, medium 0.3–0.5, large 0.7–1.0; shake = trauma², decays to 0 | upstream game-feel; Eiserloh, GDC 2016 |
| Shake slider | 0 (off) to 1; default 0.7 | kindatechnical (0–1 setting); default common practice |
| Flashes | at most 3 per second for large bright flashes; reduce-flashing replaces them with a tint | WCAG 2.3.1; XAG 118 |
| Channels per medium/large event | ≥ 2, one of them sound or rumble | common practice |
| Total input latency to beat | the chain from press to pixel can exceed 60 ms; measure with a 240 fps phone camera | kindatechnical |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Buffer and coyote on, one feedback bundle per tier, shake slider. Spec optional, but run the checker if you write one. |
| indie | Full feel spec checked, automated window tests, comfort options, captures of each tier. |
| aa | Feel spec per character or weapon class, latency measured on each target with a high-speed camera, rumble profiles per platform, review with a second designer. |
| aaa | Feel targets per platform signed off at vertical slice; automated latency and hit-stop regression tests in CI; dedicated polish passes per milestone. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Spec complete and proportional | `python scripts/check_feel.py docs/feel-spec.json --json` | exit 0 |
| Windows work | `forjia engine test --suite feel` log | buffer, coyote and overlapping hit-stop tests pass |
| Large event reads | `forjia engine capture` mid-effect and at rest | the hit is visible mid-effect; the rest frame is identical to the pre-hit frame (no drift) |
| Comfort | settings capture with shake 0 and reduce flashing on | the option exists and the event still reads (sound or rumble present) |

## Gotchas

- **Windows written in milliseconds** → cannot be tested and drift with frame rate → count steps.
- **Buffer too long** (a second or more) → the game acts on stale presses → stay within 4–8 steps.
- **Hit-stop with a global time scale of 0** → timers and shake freeze, and the game can stay
  frozen → freeze the world update for N steps while the step counter keeps running.
- **Overlapping hit-stops** (two hits a few steps apart) → the first restores speed mid-second →
  keep one deadline, extend it, restore the speed from before the first hit.
- **Shaking the character or collider** → aim and collision desync → shake the camera offset or a
  visual-only child.
- **A new random offset every frame** → static-like buzz → noise or summed sines under decaying
  trauma.
- **Juice on everything** → nausea and important hits drown → footsteps are small tier or nothing.
- **Effects that never return to rest** → scale or offset drift → snap to rest at the end.
- **Feedback that blocks input** → feels like lag → buffer through freezes and recovery.
- **Visual-only feedback** → unreadable with shake off or for low-vision players → add sound or rumble.
- **"How should it feel?" as an open question** → a non-expert stalls → ask a card with
  concrete feels and example games, plus "Other".
- **Time scale does not slow audio** in Godot or Unity → a long freeze plays the impact over a still
  frame → keep stops short.

## Explain to the user

"I made the controls forgiving in a way players don't notice: a jump pressed a moment early or just
after leaving a ledge still works. Every hit now has a short pause, a sound and a flash scaled to
how big it is, so big moments feel big. Screen shake and flashing can be turned down in settings for
players who find them uncomfortable."

## Resources

- [Timing windows](references/timing-windows.md): read at step 2 for buffering, coyote time,
  simulation-time effects, Swink's thresholds and how to measure latency.
- [Feedback recipes](references/feedback-recipes.md): read at step 4 for tiers, the trauma model,
  easing, the feedback menu and per-engine bindings.
- [Feel spec template](assets/feel-spec.json): copy at step 7.
- `scripts/check_feel.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `input-systems`, `platformer` (upstream): action maps, rebinding and jump arcs this sits on.
- `camera-systems` (upstream): owns the camera; this skill writes only the shake offset.
- `combat-design`: enemy telegraphs and damage; hit feedback is tiered here.
- `animation`: anticipation and follow-through poses; `vfx`: particle bursts; `audio-mix`: impact sounds.
- `accessibility`: the comfort options are on its basic checklist.
- `ui-art-direction`: menu motion, transitions and UI sounds; `settings-and-options`: the
  settings screen that holds the shake slider.
- `decision-cards`: how every question here is asked.

## Sources

- Swink, S. *Game Feel: A Game Designer's Guide to Virtual Sensation*. Morgan Kaufmann, 2008.
- Pichlmair, M., Johansen, M. "Designing Game Feel: A Survey", IEEE Transactions on Games, 2021
  (arXiv:2011.09201): Swink's definition and his three time thresholds for real-time control.
- kindatechnical, "Input buffering, coyote time and game feel":
  https://kindatechnical.com/game-development/input-buffering-coyote-time-and-game-feel.html
- Eiserloh, S. "Math for Game Programmers: Juicing Your Cameras With Math", GDC 2016 (trauma shake).
- WCAG 2.2 SC 2.3.1: https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html
- Xbox Accessibility Guideline 118: https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/118
- Upstream `game-feel` skill, awesome-gamedev-agent-skills (Apache-2.0): tiers and feedback bundles,
  rewritten here.
- Last verified: 2026-12-17.

---

Based in part on the `game-feel` skill of [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) at commit
`70affc7` (Apache-2.0), rewritten and extended by ForjIA.
