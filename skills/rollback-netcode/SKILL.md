---
name: rollback-netcode
description: >
  Builds GGPO-style rollback netcode for fighting, sports and other twitchy peer-to-peer
  games: deterministic fixed-frame simulation, a few frames of input delay, prediction of the
  remote player's input, save and load of the whole game state, re-simulation on a late
  input, desync checksums and spectators. A script checks that the worst rollback fits the
  frame budget. Use for "online fights feel laggy", "delay-based netcode", GGPO, GGRS,
  rollback or desyncs. Not for dedicated-server shooters (use netcode-authoritative) or
  determinism itself (use deterministic-simulation).
---

# Rollback netcode

Delivers peer-to-peer rollback that makes a fighting or sports game feel offline at normal
pings: a plan in `docs/rollback.json` checked by `scripts/rollback_budget.py`, a simulation that
can save, load and re-run frames, the session loop of a rollback library or your own, checksum
desync detection and a test run at simulated latency.

## When to use

- Two to four players act every frame and a late input must not delay everyone
  (fighting, sports, platform fighters, racing with contact).
- "Online is laggy and inputs feel late", "it desyncs", "GGPO", "GGRS", "rollback".
- `multiplayer-design` chose rollback as the authority model.

**Not this skill:** server-authoritative shooters and MMOs (`netcode-authoritative`); making
the simulation bit-exact (`deterministic-simulation`, needed first); move frame data and
balance (`fighting-game`).

## Inputs

1. `docs/multiplayer.md`: players, PvP or co-op, platforms (cross-play needs cross-platform
   determinism).
2. The simulation: how its state is stored, which systems run per frame, how long one frame
   step takes (profile it).
3. `.forjia/decisions.json`. Pick the library, buffer sizes and test tools yourself and say what
   you chose; ask only the cards below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let two bot clients run the latency
test in step 8.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much input delay online? | 2 frames, rest by rollback (feels close to offline) / Adjusts to the ping, 1 to 4 frames (fewer visual jumps on bad links) / Let the player choose in options | At step 1 |
| A player's connection is very bad: what happens? | Freeze and wait up to a few seconds, then end the match as a disconnect / Keep playing with more input delay / End the match at once | At step 6 |

## Workflow

1. **Write `docs/rollback.json`** from `assets/rollback.json`: frame rate, input delay, the
   worst round trip supported, the maximum prediction window, measured step, save, load and
   render times.
2. **Check it**: `python scripts/rollback_budget.py docs/rollback.json`. If the worst
   rollback does not fit, speed up the step or the save first, then raise input delay.
3. **Make the simulation deterministic** with `deterministic-simulation` before any network
   code: fixed frame, ordered updates, seeded random, no wall-clock time in game logic.
4. **Separate state from presentation.** All game state (positions, health, timers, RNG
   seed, hitbox state) lives in one struct or a small set that can be copied; sounds,
   particles and camera read it but are not saved.
5. **Save and load**: snapshot the state every frame into a ring buffer of `max_rollback + 2`
   frames; loading must restore everything that affects the next step.
6. **Session loop** (library or own): each frame add local input for `frame + input_delay`,
   predict missing remote input as "same as last frame", step; when the real input arrives and
   differs, load the frame it belongs to and re-step to the present without rendering. Stall
   (wait) when ahead of the peer by more than the prediction window.
7. **Desync detection**: every N frames exchange a checksum of the confirmed state; on a
   mismatch dump both states and stop. Use `deterministic-simulation`'s `desync_check.py` on
   the per-frame logs.
8. **Test** with two clients at 0, 100 and 200 ms round trip with jitter (tools in
   `references/rollback-recipes.md`); record rollbacks per second and the longest one.
9. **Hide rollbacks**: sound and particles are triggered by confirmed state or deduplicated
   by event id; long rollbacks may skip a hit spark, never replay it twice.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Frame rate | 60 fixed simulation frames per second | Common practice in fighting games |
| Input delay | 2 frames | Common practice; GGPO examples use small delays |
| Prediction window | 8 frames | GGPO and GGRS default maximum prediction |
| Remote input prediction | Repeat the last input | GGPO |
| Checksum interval | Every confirmed frame in testing, every 10 to 60 frames in release | Common practice |
| Re-sim cost target | Worst rollback plus render inside one frame | Arithmetic |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Delay-based lockstep at 3 to 4 frames of delay; rollback only if a library drops in. |
| indie | Library-based rollback, checked budget, checksums on, latency test before release. |
| aa | Spectators and replays from the input log, adaptive delay, cross-platform determinism tests, desync dumps uploaded. |
| aaa | Relay servers for NAT, rollback-aware audio and effects, ranked integrity checks, per-region telemetry on rollback length. |

## Review gate

- **Budget** (always): `python scripts/rollback_budget.py docs/rollback.json --json` exits 0.
- **Determinism** (always): two runs of the same input log give identical checksum logs;
  `desync_check.py` (from `deterministic-simulation`) exits 0.
- **Latency test** (indie and up): log from step 8 at 200 ms round trip shows no desync over
  5 minutes and the longest rollback within the prediction window.
- **Effects** (indie and up): in a forced 7-frame rollback test, each hit plays its sound once.

## Gotchas

- Desync after minutes → floats differ across machines, unordered containers, or an
  uninitialised field missing from the save → `deterministic-simulation` scan and a field-by-field
  state dump at the first bad frame.
- Frame-rate drops during rollbacks → step or save is too slow for 8 re-simulated frames →
  profile the step, copy flat memory instead of serialising objects.
- Hit sounds play twice → effects fired inside re-simulated frames → fire from confirmed
  frames or dedupe by event id.
- Characters teleport on bad links → prediction window too long for the game's speed →
  raise input delay rather than the window.
- Rendering inside re-simulation → time wasted on frames nobody sees → render only the last
  frame.
- Physics engine inside the rolled-back state → most engine physics cannot be saved and
  restored exactly → write the game's own simple physics for the rolled-back part.

## Explain to the user

"Online matches now play like the same couch: your inputs are used straight away, and when your
opponent's input arrives a little late the game quietly rewinds a few frames and replays them.
A script checked that even the longest rewind fits in one frame, and I tested it on a slow
simulated connection."

## Resources

- `assets/rollback.json`: plan file to copy to `docs/rollback.json`.
- `scripts/rollback_budget.py`: computes the worst rollback at the supported ping and checks it
  fits the frame; run after any change to the step or the plan.
- `references/rollback-recipes.md`: read when choosing a library, writing save and load, or
  setting up the latency test.

## Related skills

- `deterministic-simulation`: bit-exact steps and checksum logs.
- `netcode-authoritative`: dedicated-server alternative.
- `multiplayer-design`: whether rollback fits the game.
- `fighting-game`: frame data and move design that rollback must preserve.
- `decision-cards`: how every question here is asked.

## Sources

- GGPO SDK, "GGPO Developer Guide" (input delay, prediction, save/load/advance callbacks):
  https://github.com/pond3r/ggpo
- GGRS, Rust rollback library (default max prediction 8): https://github.com/gschup/ggrs
- Tony Cannon, interview "Fight the lag!", Game Developer Magazine, September 2012.
- Infil, "Netcode explained" (rollback vs delay-based): https://words.infil.net/w02-netcode.html
- Last verified: 2026-12-19. `rollback_budget.py` is tested on fixtures.
