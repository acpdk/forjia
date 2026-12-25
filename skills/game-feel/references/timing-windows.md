# Timing windows

Contents: why steps, not milliseconds; input buffer; coyote time; attack buffer; simulation-time
effects and hit-stop; Swink's thresholds; measuring latency; tests to write.

## Why steps, not milliseconds

A fixed-step simulation (60 Hz is one step every 16.7 ms) advances in whole steps, so a window of
"about 100 ms" means 6 steps on one machine and an untestable range on another. Write every window
as a number of simulation steps and convert to time only for explanation:
`ms = steps × 1000 / tick_hz`. At 120 Hz, double the step count to keep the same time.

## Input buffer

A press that arrives a few steps before it can act (jump just before landing, attack during the
previous attack's recovery) is stored and executed on the first step it becomes valid.

- Store the step number of the last press per action, not a boolean.
- On each step, an action is "buffered" if `current_step - press_step < buffer_steps`.
- Consume the press when it fires, so one press never fires twice.
- Typical buffers are 4 to 8 steps at 60 Hz. A long buffer (a second) makes the game act on stale
  intent and feels like it plays itself.

## Coyote time

The player may still jump for a few steps after walking off a ledge.

- Keep a counter reset to N every step the character stands on ground; decrement it in the air;
  allow a jump while it is above zero; set it to zero when a jump starts so it cannot double-jump.
- A start value of 5 steps at 60 Hz is a common example; 3–8 is the usual range (common practice).
- Combined with the buffer, a press slightly early and a press slightly late both succeed, which
  players experience as "tight" controls, not as help.

## Attack buffer

During an attack's recovery, store the next attack press. A press valid on the step it arrives
and the five steps after it (6 steps in total) is a reasonable default. Animation cancels or
combos read the buffer at their cancel window.

## Simulation-time effects and hit-stop

- **Hit-stop** freezes the world update for N steps after an impact (3 steps, about 50 ms, for a
  normal hit; longer for heavier hits). The step counter keeps running, input keeps being read and
  buffered, and the freeze ends by count, so it can never stick.
- **Overlap**: a second hit during a freeze extends the deadline to the later of the two; the speed
  restored at the end is the one from before the first hit.
- **Shake, flash and squash** advance per step and end at their exact rest values.
- **Control lock after being hit** and **flash duration** are also counted in steps (8 and 6 steps
  are the source's examples).
- **Engines with a time scale** (Godot `Engine.time_scale`, Unity `Time.timeScale`): if you use the
  time scale for hit-stop instead, timers that run on scaled time stop too; decay shake and end the
  stop on unscaled time (Godot `Time.get_ticks_usec()`, Unity `Time.unscaledDeltaTime` /
  `Time.realtimeSinceStartupAsDouble`). The engine skill shows the exact code.
- **Multiplayer**: do not freeze the shared simulation for one player's hit; freeze only the local
  presentation.

## Swink's thresholds

Swink describes three time thresholds for real-time control: the impression of motion, a
response perceived as instantaneous, and continuity of response (the player's correction cycle).
In practice: the first visible reaction to a press must appear on the next rendered frame, and the
whole chain from press to pixel must stay short enough that the player feels they cause the motion,
not trigger it.

## Measuring latency

First the part that is the game's own, which the bot counts in any engine: a `response` step per action in
a route (`playthrough-bot`, routes). Fix that before the settings. The rules and the settings of each
engine are in `gamedev-method`, `references/responsiveness.md`. Then the whole chain, with a person:

The chain from button press to visible change (controller polling, the game's input step, the
simulation step, rendering, display) can exceed 60 ms. To measure it:

1. Film the controller and the screen together with a phone in 240 fps slow-motion mode.
2. Count frames between the button bottoming out and the first pixel change; each frame is
   1000 / 240 ≈ 4.2 ms.
3. Repeat ten times and report the median and the slowest.

Common fixes, in order: process input before the simulation step, act on the press in the same
step, avoid extra frames of queuing (triple buffering, frame-rate caps that add delay), and offer
the platform's low-latency mode.

## Tests to write

Automated tests run through `forjia engine test`:

- Press jump N steps before landing (N = buffer − 1): the jump starts on the landing step.
- Press jump buffer + 1 steps before landing: no jump.
- Walk off a ledge and press jump coyote − 1 steps later: jump. Coyote + 1: no jump.
- Two hits 2 steps apart: normal speed returns exactly at the later deadline; shake reaches 0.
- Change scene mid-effect: no leftover time scale, offset or scale.
