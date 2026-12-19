---
name: gpu-profiling
description: >
  Finds where GPU time goes: frame captures with RenderDoc, PIX, Nsight, Radeon GPU Profiler,
  Xcode, Android GPU Inspector, Arm and Snapdragon tools and each engine's GPU profiler, the
  resolution test for pixel-bound frames, overdraw, shader cost, bandwidth on phones, and
  thermal soaks. Checks pass timings from a capture against per-device budgets with a script.
  Use for "the GPU is the bottleneck", "which pass is slow", "shader too expensive", "phone
  gets hot", "profile rendering". Not for CPU and script profiling (use
  performance-optimization) or setting the budgets (use performance-budgets).
---

# GPU profiling

Delivers a measured answer to "what does the GPU spend the frame on": captures of the same
view on each device profile, pass timings in `timings.csv` checked by
`scripts/gpu_frame_check.py` against `assets/gpu-budget.json`, the one change that recovers
the most time, and a re-capture proving it. Measure first; a shader rewrite on a frame that
is CPU-bound changes nothing.

## When to use

- The frame misses its target and `performance-optimization` shows the GPU side is the
  slower one.
- A new shader or effect (toon outlines, water, raymarching, compute) needs its cost known
  before it ships.
- "Which pass is slow", "phones get hot and slow down after a few minutes", "it's fine on my
  PC but not on the laptop", "the effect tanks the frame rate when it fills the screen".

**Not this skill:** CPU, script, physics and garbage collection profiling
(`performance-optimization`), setting frame and memory budgets (`performance-budgets`),
engine-wide settings and LOD (`engine-optimization`), loading hitches and shader compile
stutter (`loading-and-streaming`).

## Inputs

1. `game.yaml` and `docs/platform.json`: devices, base resolution, target frame rate.
2. `docs/performance.md`: the frame budget and earlier measurements (`performance-budgets`).
3. A release-like build (not the editor) and a repeatable view: a named test scene and
   camera, or a bot run that stops at the same spot.
4. `.forjia/decisions.json`. Ask only the card below; choose tools, captures and the order of
   fixes yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and send the before-and-after captures to a
fresh reviewer agent (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| The frame is over budget on a device: what gives? | Lower internal resolution with upscaling, same effects / Cut or simplify the costliest effect there / Accept a lower frame rate on that device | At step 7, when the biggest single fix still misses the budget |

## Workflow

1. **Confirm the GPU is the limit**: compare CPU and GPU frame times in the engine profiler
   (`performance-optimization`). With vsync off, the larger one bounds the frame.
2. **Resolution test**: render at half the internal resolution. Time drops by about half →
   pixel-bound (shaders, overdraw, post, bandwidth); barely moves → vertex-bound, draw
   submission or a fixed-cost pass (shadows, compute).
3. **Capture** the repeatable view with the tool for the device (`references/tools.md`):
   engine GPU profiler first, then RenderDoc, PIX, Nsight, RGP, Xcode, AGI, Arm or Snapdragon
   tools for detail. Capture several frames.
4. **Write the timings**: one row per pass per frame in `timings.csv` (`frame,pass,gpu_ms`),
   with pass names matching `gpu-budget.json`.
5. **Check**: `python scripts/gpu_frame_check.py timings.csv --budget gpu-budget.json --device
   pc --cpu-ms CPU_MS`. Read the top passes and the problems.
6. **Find the cause in the worst pass**: overdraw view (transparency, particles, full-screen
   quads), shader cost per pixel (instruction counts, texture samples), vertex count, shadow
   cascades and resolution, render target formats and loads/stores on tiled mobile GPUs.
7. **Make one change**, re-capture the same view, re-run the check. Keep it only if the pass
   got faster and the capture still looks right.
8. **Thermal soak on phones**: play or run the bot for 10 to 15 minutes, logging frame time;
   the end of the soak, not the start, must hold the budget.
9. **Record** before and after timings, the change and the captures in `docs/performance.md`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Frame budget | 16.67 ms at 60 fps, 33.33 ms at 30 fps | Arithmetic |
| Headroom kept free | 15 % on PC, 25 % on phones | Common practice (spikes, thermal throttling) |
| Frames per capture set | 3 or more, median per pass | Common practice |
| Build to measure | Release or development build on the device, vsync off | Common practice; `performance-optimization` |
| Soak length on phones | 10 to 15 minutes | Common practice |
| First tool | The engine's GPU profiler, then a frame debugger for the slow pass | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine profiler on the dev machine; one capture of the worst view. |
| indie | Timings checked per device profile, resolution test, one fix at a time with before and after, a phone soak when phones are in the brief. |
| aa | Captures per level on the weakest device of each profile, pass budgets enforced, overdraw and shader cost reviews for every new effect. |
| aaa | Automated GPU captures in CI per platform, per-pass regressions flagged, vendor tool reviews per console and GPU family. |

## Review gate

- **Budget** (always): `python scripts/gpu_frame_check.py timings.csv --budget gpu-budget.json
  --device DEVICE --json` for every device profile in the brief. Pass: exit 0.
- **Repeatable view** (always): the capture's scene, camera and build are named in
  `docs/performance.md` so anyone can re-run it.
- **Before and after** (indie and up): each fix has both timings and both captures.
- **Soak** (indie and up, phones in the brief): frame-time log of the soak; the last two
  minutes hold the budget.

## Gotchas

- Optimising shaders on a CPU-bound frame → no gain → run step 1 first.
- Editor numbers reported as results → editor overhead and different settings → measure a
  build on the device.
- Timings jump between runs → vsync, dynamic resolution or GPU clocks ramping → vsync off,
  fixed resolution, warm up 30 seconds before capturing.
- Phone fine for a minute, slow after five → thermal throttling → soak test, more headroom.
- A full-screen effect costs more than its shader suggests → overdraw or bandwidth → check
  the overdraw view and render target sizes and formats.
- MSAA kills a deferred renderer → multisampled G-buffer → use FXAA, SMAA or TAA there; MSAA
  suits forward renderers and tiled mobile GPUs.
- RenderDoc timings look odd → per-event timings are relative and include capture overhead
  → compare passes within one tool, not across tools.
- Godot's local RenderingDevice compute is missing from RenderDoc → local devices are not
  captured → profile compute on the main device.

## Explain to the user

"I measured how long the graphics card spends on each part of a frame, on each of your
devices, instead of guessing. A script compares those times against the budget for each
device, I changed the one thing that cost the most, and measured again to prove it helped."

## Resources

- `assets/gpu-budget.json`: frame and pass budgets per device; edit the pass names to match
  the engine's capture.
- `assets/timings.csv`: the timing file format with a sample capture.
- `scripts/gpu_frame_check.py`: run on every capture set.
- `references/tools.md`: read when choosing a tool for a device or engine and finding pass
  timings in it.

## Related skills

- `performance-optimization`: CPU versus GPU triage and CPU-side fixes.
- `performance-budgets`: the frame and memory budgets.
- `engine-optimization`: engine settings, LOD and culling.
- `toon-shading`, `water-shaders`, `raymarching-sdf`, `compute-shaders`: effects whose cost
  this measures.
- `unity-shaders`, `unreal-materials`, `threejs-tsl`, `godot-shaders`: where shader fixes are
  made.
- `platform-profile`: the devices and their base resolutions.
- `decision-cards`: how every question here is asked.

## Sources

- RenderDoc documentation (supported APIs and platforms, event timings):
  https://renderdoc.org/docs/
- Microsoft PIX on Windows documentation: https://devblogs.microsoft.com/pix/documentation/
- Android GPU Inspector documentation: https://developer.android.com/agi
- Apple, "Metal debugger" and "Analyzing your Metal workload" (Xcode GPU frame capture).
- Godot documentation, The Profiler and the Visual Profiler; Unity manual, Frame Debugger and
  the GPU Usage Profiler module; Unreal Engine documentation, `stat gpu`, `ProfileGPU` and
  Unreal Insights.
- Headroom, soak length and capture counts are common practice.
- Last verified: 2026-12-19. `gpu_frame_check.py` is tested on fixtures.
