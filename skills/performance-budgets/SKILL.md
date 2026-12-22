---
name: performance-budgets
description: >
  Sets and enforces performance budgets as data in game.yaml: frame time from the target frame
  rate (16.6 ms at 60 fps, 33.3 ms at 30), the worst 1 % of frames measured over at least ten
  runs of a fixed route, and memory, texture, triangle, draw-call and build-size budgets per
  scope and platform, checked by script and by forjia budget. Use when starting a project, before
  milestones, for "will it run on Steam Deck/Switch/phones", stutter reports or when assets keep
  growing. Not for finding and fixing bottlenecks (use engine-optimization) or load times (use
  loading-and-streaming).
---

# Performance budgets

Deliver budgets that everyone can check: the target frame rate and frame-time budgets, memory and
content budgets per platform written into `game.yaml`, a fixed benchmark route, and a measurement
protocol of ten or more runs judged by a script. A budget makes "it feels slow" a number and stops
regressions at the asset that causes them.

## When to use

- After `gamedev-start`, to write budgets for the scope and targets.
- Before each milestone, to measure the benchmark route on the reference hardware.
- When artists add content (meshes, textures), so it is checked against budgets on arrival.
- When a player reports stutter, low frame rate or crashes from memory.

**Not this skill:** profiling and fixing the bottleneck per engine (`engine-optimization`, with
the generic loop in `performance-optimization` upstream); load times, shader stutter and
streaming (`loading-and-streaming`); asset optimisation in the tools
(`blender-modeling`, `textures-to-engine`); network bandwidth (`multiplayer-design`).

## Inputs

- `game.yaml`: `scope`, `targets`, `dims`, existing `budgets`.
- `docs/platform.json` from `platform-profile`: the frame rate, memory and download budget of each
  device profile; mobile adds the soak and headroom.
- The reference hardware for each target (the weakest machine the game promises to run on).
- `.forjia/decisions.json`: choices already taken. Ask the cards in Decision points that are not
  recorded there. Decide every other number yourself.
- The style family's profile for this stage: `docs/art-direction.md`, or `python
  <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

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
| What is the weakest device the game must run well on? (In a one-shot run the brief's `lowest_hardware` answers it.) | A normal laptop with no graphics card (recommended: more players, less detail) / your own computer / a handheld or phone (strict memory and heat limits) | *Always*, at step 1 |
| How smooth must the game feel? | 60 frames per second (recommended for fast action and PC) / 30 (fine for slower games on weak hardware; frees time for visuals) / 120 (very fast play on high-refresh screens; needs strong hardware) | *Always*, at step 1 |
| The game is too slow on the weakest device: what gives? | Lower visual detail on weak devices with a quality setting (recommended: the game plays the same) / lower the frame rate target / cut or simplify content in the heaviest scene | At step 9 |

## Workflow

1. **Pick the target frame rate per platform**: ask the weakest-device and smoothness cards
   (Decision points), then derive the frame budget: `1000 / fps` ms
   (60 → 16.6 ms, 30 → 33.3 ms, 120 → 8.3 ms). Keep headroom for weaker or throttling devices.
2. **Split the frame** into sub-budgets (gameplay, physics, animation, rendering, UI, audio) so each
   system owner knows their share. See [budget tables](references/budget-tables.md).
3. **Set content and memory budgets** per platform: total memory, texture memory, triangles per
   hero character and per scene, draw calls, build size. Start from the tables, then replace with
   measurements on the reference hardware.
4. **Write them into `game.yaml`** under `budgets:` (numbers only; see
   [budgets snippet](assets/budgets-game-yaml.md)) and validate: `forjia project validate`.
5. **Define the benchmark route** with [the route template](assets/benchmark-route.md): the
   heaviest scene, a fixed path, a fixed seed, 60–120 seconds, the same camera every time.
6. **Measure**: on a release-like build on the reference hardware, record frame times for the
   route ten times or more, one file per run. See [measuring](references/measuring.md).
7. **Judge**: `python scripts/frame_stats.py runs/*.csv` (budget from `game.yaml`) or
   `--target-fps 60`. Pass: median frame time and median worst 1 % within budget over ≥ 10 runs.
8. **Check content**: `forjia budget` (triangles, texture memory, build size against `game.yaml`)
   and `forjia asset check PATH --budget KEY` for each new asset.
9. **On failure**, ask the over-budget card, then hand the route, the numbers and the captures to
   `engine-optimization` (hitches at loads or first-time effects: `loading-and-streaming`);
   re-measure with the same protocol after each fix.

## Defaults

| Item | Default | Source |
|---|---|---|
| Frame budget | 1000 / fps: 16.6 ms at 60, 33.3 ms at 30, 8.3 ms at 120 | arithmetic |
| Target frame rate | 60 fps for fast action and PC; 30 fps acceptable for slower games on weak hardware | common practice |
| Runs per measurement | ≥ 10, same route, seed, build and machine; report fastest, median, slowest | brief; `verify` |
| Worst-frame metric | worst 1 % = mean of the slowest 1 % of frames; budget = frame budget unless set | common practice ("1 % low") |
| Noise | run means within 10 % of each other, else fix the setup and remeasure | common practice |
| Build to measure | release-like build on target hardware, never the editor | upstream performance-optimization |
| Mobile headroom | keep 20–30 % of the frame free for thermal throttling | upstream performance-optimization |
| Content budgets | starting points in the budget tables, then measured | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Target fps only; check the game holds it on the dev machine with the script over a few runs. |
| indie | Full `budgets:` block, benchmark route, 10-run measurement on the reference device each milestone, `forjia budget` on every asset batch. |
| aa | Sub-budgets per system with owners, per-platform budgets, automated benchmark in CI on reference hardware, memory soak tests. |
| aaa | Budgets per level and per feature, performance team, nightly benchmark dashboards per platform, platform certification memory and frame requirements. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Budgets recorded | `forjia project validate` on `game.yaml` with a `budgets:` block | exit 0, frame and content budgets present |
| Frame time | `python scripts/frame_stats.py runs/*.csv --json` | exit 0: ≥ 10 runs, median mean and median worst 1 % within budget |
| Content | `forjia budget --build BUILD` | `data.problems` empty |
| New assets | `forjia asset check PATH --budget KEY` | exit 0 |

## Gotchas

- **Measuring in the editor or a debug build** → numbers mean nothing → release-like build on target.
- **Average fps only** → stutter hides in the average → judge the worst 1 % too.
- **One run** → noise looks like a regression or a win → ten runs, same route and seed.
- **FPS instead of milliseconds** → 60→50 fps (3.3 ms) and 30→25 fps (6.7 ms) look alike → budgets in ms.
- **Budgets set after content exists** → months of rework → write budgets at the start.
- **Dev PC as reference** → players have weaker machines → the weakest promised device.
- **VSync on during measurement** → frame times quantised to the refresh → measure with vsync off
  for diagnosis, confirm at the shipping setting.
- **Thermal throttling ignored** (handhelds, phones) → fine for 2 minutes, slow after 10 → run a
  10-minute soak at milestones.
- **Optimising without a budget** → endless polishing → stop when the route passes.
- **Choosing 30 or 60 fps without asking** → the person feels the difference and did not
  choose it → ask the smoothness card with the trade-off in plain words.

## Explain to the user

"I set performance targets for your game, like 'each frame must take under 16.6 milliseconds so it
runs at 60 frames per second on a Steam Deck', and limits for memory and model detail. I measure a
fixed route through the heaviest scene ten times, judging the slowest moments too, because stutter
is what players notice. New models and textures are checked against the limits as they arrive."

## Resources

- [Budget tables](references/budget-tables.md): read at steps 1–3 for frame splits, platform memory
  facts and starting content budgets per scope.
- [Measuring](references/measuring.md): read at step 6 for capturing frame times per engine, the
  ten-run protocol and reading the results.
- [Budgets snippet for game.yaml](assets/budgets-game-yaml.md) and
  [benchmark route](assets/benchmark-route.md): fill at steps 4–5.
- `scripts/frame_stats.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 over budget or too
  few runs, 2 bad input.

## Related skills

- `platform-profile`: the per-device budgets this skill measures.
- `engine-optimization`: profiling and fixing per engine when a budget fails.
- `loading-and-streaming`: load times, streaming and shader stutter.
- `performance-optimization` (upstream): the generic profile-and-fix loop.
- `gpu-profiling`: GPU captures and pass timings when the GPU misses the budget.
- `verify`: runs `forjia budget` on every change.
- `asset-conventions`, `asset-production-plan`: budgets per asset type in the production plan.
- `blender-modeling`, `textures-to-engine`: making assets that fit.
- `release-checklist`: final measurement on each platform.
- `settings-and-options`: graphics presets and the frame cap, each measured against these budgets.
- `lod-hlod`, `vegetation-foliage`, `open-world-streaming`, `net_budget` in
  `netcode-authoritative`: per-system plans checked against these budgets.
- `decision-cards`: how every question here is asked.

## Sources

- Upstream `performance-optimization` skill, awesome-gamedev-agent-skills (Apache-2.0): frame-budget
  arithmetic, release-build rule, mobile headroom.
- Platform memory figures: manufacturers' published specifications (see the budget tables).
- Last verified: 2026-12-17.
