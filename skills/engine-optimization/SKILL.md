---
name: engine-optimization
description: >
  Finds and fixes frame-rate and memory problems with each engine's own tools after a budget
  fails: classifies game thread, render thread, GPU, memory or I/O, profiles in Godot, Unity,
  Unreal, O3DE or CRYENGINE and with RenderDoc, PIX or Tracy, then applies one fix at a time
  (batching, culling, LOD, shadows, lighting, physics, threads), re-measures and logs it, with
  soak and handheld checks. Use for "it runs slow", "drops on Steam Deck" or "memory keeps
  growing". Not for setting budgets (use performance-budgets) or loading, streaming and shader
  stutter (use loading-and-streaming).
---

# Engine optimization

Turn a failed performance budget into a passing one with the engine's own tools. Deliver a
classified bottleneck, a profiler capture that shows it, one change at a time measured with the
`performance-budgets` protocol, an optimisation log (`docs/perf-log.json`) that a script checks,
and a memory soak result. The person keeps the look they chose; every visible loss is their call.

## When to use

- `performance-budgets` reports a failure: median or worst 1 % over budget on the route.
- "It runs slow", "drops on Steam Deck", "the phone gets hot and slows down", "memory keeps
  growing", "it crashes after an hour".
- Choosing whether heavy features (Nanite, Lumen, SDFGI, ray tracing) fit the target hardware.
- Preparing a handheld or low-end preset that must hold its frame target for a whole session.

**Not this skill:** setting targets, budgets, the benchmark route and the ten-run protocol
(`performance-budgets`); hitches from loading, streaming or shader and pipeline compilation
(`loading-and-streaming`); the generic loop, pooling and GC patterns (`performance-optimization`,
upstream); preset menus and their UI (`settings-and-options`); fixing meshes and textures in the
tools (`blender-to-engine`, `textures-to-engine`).

## Inputs

- The failing `frame_stats.py --json` output, the route file and `runs/` captures from
  `performance-budgets`.
- `game.yaml`: `engine`, `scope`, `targets`, `budgets`.
- `docs/perf-log.json` if it exists: what was already tried and reverted.
- `.forjia/decisions.json`: read first; ask only the cards below that are not recorded there.
- Decide yourself and say what you chose: which profiler, capture length, which cvar or setting
  to try first, pool sizes, thread counts.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option. Attach a before and after capture (`forjia engine capture`) when a choice
changes the look. The weakest-device, smoothness and "too slow: what gives?" cards belong to
`performance-budgets`; read their answers from `.forjia/decisions.json` and ask them through that
skill only if they are missing (steps 1 and 5).

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Should the game use the engine's heaviest lighting and detail features? | only where the weakest target holds its budget, with a cheaper preset for the rest / everywhere, and drop weaker hardware / off: baked lighting and classic LODs (runs on most hardware, more set-up work) | *Always* for 3D games, at step 5, when Nanite, Lumen, SDFGI or ray tracing is on or proposed |
| How long should the memory and heat soak test run? | 30–60 minutes per milestone on the weakest device (catches leaks and heat) / 10 minutes (jam and small games) / overnight runs on every build (large games with automation) | at step 9 |

## Workflow

1. **Start from the failure.** Read the failing `frame_stats.py --json`: which number fails
   (median, worst 1 %, or both), on which device and route. No budget yet: run
   `performance-budgets` first; it also owns the weakest-device card.
2. **Reproduce.** Run the same route, same build type, same device. Godot:
   `forjia engine run --scene <route scene> --seconds 90`; other engines per their skill. The
   median must land within the protocol's spread of the failing run before you profile.
3. **Classify the bottleneck** with the diagnosis tree below: `cpu_game`, `cpu_render`, `gpu`,
   `memory` or `io`. A failing worst 1 % with a healthy median that lines up with loads or
   first-time effects goes to `loading-and-streaming`.
4. **Profile with the engine's tool** on a release-like build: capture the route, find the one
   largest cost in the class you found. Per-engine steps are in
   [engine profiling](references/engine-profiling.md); when the engine tool is not enough, use
   [external tools](references/external-tools.md).
5. **Pick one fix** for that cost from the [fix catalogue](references/fix-catalogue.md). When
   the fix changes what players see, follow the recorded "too slow: what gives?" answer from
   `performance-budgets`, and ask the heavy-features card here. Prefer doing
   less work over doing the same work faster.
6. **Change one thing.** One setting, one asset batch or one code path. Note it in a sentence.
7. **Re-measure** with the `performance-budgets` protocol: ≥ 10 runs, same route, build and
   device, then `python ../performance-budgets/scripts/frame_stats.py runs/<route-date>/*.csv
   --json`. Capture before and after images when the look may change.
8. **Log it.** Add an entry to `docs/perf-log.json`
   ([log format](assets/perf-log-format.md), [example](assets/perf-log.json)). Keep only if
   median and worst 1 % both did not get worse; otherwise revert the change and log `revert`.
9. **Soak memory and heat** once the route passes, per the soak card, with
   [memory and soak](references/memory-and-soak.md); handhelds and phones also follow
   [mobile and handheld](references/mobile-and-handheld.md). Record the result in `soak`.
10. **Run the checker:** `python scripts/check_perf_log.py docs/perf-log.json`. Fix every
    problem; read every warning.
11. **Repeat steps 3–10** until `frame_stats.py` passes. Then run `forjia budget`, and hand
    the per-preset values you changed to `settings-and-options` and, for asset fixes, to
    `blender-to-engine` or `textures-to-engine`.

## Diagnosis tree

Read frame time and the CPU and GPU times side by side first. The slowest side sets the frame
rate; fixing the other side changes nothing (upstream `performance-optimization`).

| Class | Sign | Godot 4.x | Unity 6 | Unreal 5 | O3DE | CRYENGINE |
|---|---|---|---|---|---|---|
| first look | which side is near the frame time | `--print-fps`; Debugger > Visual Profiler (CPU vs GPU render) | Profiler: CPU Main Thread, Render Thread, GPU | `stat unit` (Frame, Game, Draw, RHIT, GPU) | ImGui > Profiler; `r_DisplayInfo=1` | `r_DisplayInfo 3`; `r_Profiler 1` (Main, Render, GPU, wait) |
| `cpu_game` | game thread near frame time, GPU waits | Profiler tab: script and physics functions | Profiler CPU Usage, Hierarchy on the main thread | `stat game`, Unreal Insights `-trace=cpu,frame` | Profiler gem timeline by budget | `profile 6`, then `profile 1` |
| `cpu_render` | render submit near frame time, many draw calls | Visual Profiler CPU side; Monitors draw calls | Profiler Render Thread; Frame Debugger | `stat unit` Draw; `stat scenerendering`; `stat initviews` | Profiler gem render events | `r_DisplayInfo 1` DP and ShadowGen counts |
| `gpu` | GPU time near frame time; halving resolution saves much (common practice) | Visual Profiler GPU side; `rendering/scaling_3d/scale` test | GPU Frame Time; Frame Debugger; render scale test | `stat gpu`, `ProfileGPU`, `r.ScreenPercentage 50` test | `--rhi-gpu-profiler=RenderDoc` or `PIX` | `r_Profiler 1` GPU section; `r_MeasureOverdraw 1` |
| `memory` | memory climbs, crashes, texture thrash | Monitors: static memory, video memory, orphan nodes | Memory Profiler package snapshots | `stat memory`, `-LLM` and `stat LLM`, `-trace=memory` | OS tools (engine tool unverified) | `MemInfo 1`, `MemStats 2000` |
| `io` | spikes when areas or assets load | hand to `loading-and-streaming` | same | `-trace=loadtime,file` then hand over | same | `r_DisplayInfo 2` streaming rows, then hand over |

## Defaults

| Item | Default | Source |
|---|---|---|
| Measurement | ≥ 10 runs, same route, build, device; median and worst 1 % | `performance-budgets` |
| Build to profile | Godot release export; Unity Development build (profiler attached); Unreal Development or Test; CRYENGINE Profile | engine docs; upstream `performance-optimization` |
| Changes per measurement | one | common practice |
| Keep rule | keep only if median and worst 1 % are not worse | this skill (checker) |
| Noise | a change smaller than the run-to-run spread is noise | upstream `performance-optimization` |
| Deep profiling | diagnosis only, never for numbers | Unity manual: "runs significantly slower" |
| Soak growth limit | 5 % from first load to end (set per project) | common practice |
| Soak length | 30–60 min at aa and above; 10 min minimum on handhelds | `performance-budgets` (measuring reference) |
| Steam Deck default config | 30 fps at 800p for Verified | Steamworks Deck compatibility |
| Steam Deck 40 fps target | optional preset for a 40 Hz screen cap | common practice (unverified as a Valve rule) |
| Lumen budget | 8 ms at 30 fps (Epic), 4 ms at 60 fps (High), current consoles except Switch 2, 1080p | Epic Lumen performance guide |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Built-in overlay only (`--print-fps`, `stat unit`, `r_DisplayInfo`); fix the one worst cost; a short log entry; no soak. |
| indie | Diagnosis tree on the weakest target; engine profiler captures; log every change; 30 min soak per milestone; a Low or handheld preset. |
| aa | External GPU tools (RenderDoc, PIX, vendor profilers); per-system budgets from the log; unload and reload soak; thermal run on each handheld. |
| aaa | Automated route captures and soak in CI per platform; Insights, Tracy or Superluminal sessions per regression; log reviewed at every milestone. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Route passes | `python ../performance-budgets/scripts/frame_stats.py runs/<route>/*.csv --json` | exit 0 on every target device |
| Log is honest | `python scripts/check_perf_log.py docs/perf-log.json --json` | exit 0; every kept entry improved or held both numbers |
| Bottleneck shown | profiler capture or screenshot per log entry, saved next to the runs | the named cost is visible in it |
| Look kept | `forjia engine capture` before and after for visible changes | the person approved each visible loss (one-shot run: a fresh reviewer accepted it against the art direction) |
| Memory stable | `soak` section in the log | growth within `allowed_growth_pct` |
| Content budgets | `forjia budget` | `data.problems` empty |

## Gotchas

- **Optimising the side that is not slow** → GPU-bound frame, CPU micro-fixes → classify first.
- **Numbers from the editor or a debug build** → editor overhead → release-like build only;
  the checker rejects `debug` and `editor`.
- **Two changes in one measurement** → no idea which helped → one per entry.
- **Keeping a change that made the worst 1 % worse** → median improved, stutter grew → revert;
  the checker fails it.
- **Deep Profile timings reported as results** (Unity) → instrumentation slows everything → use
  it to find the call, then measure without it.
- **Unity baked occlusion does nothing in a new 6.7 project** → baked occlusion is deprecated
  and its window hidden → GPU occlusion culling (needs the GPU Resident Drawer) or distance
  culling.
- **GPU Resident Drawer has no effect** → wrong rendering path, OpenGL ES, MaterialPropertyBlocks
  or Animator in the hierarchy → Forward+ or Deferred+, check the eligibility list.
- **Godot instancing does not happen** → transparent materials or different materials per mesh
  → opaque shared material, or MultiMesh.
- **Nanite mesh renders with a default material** → translucent material → Opaque or Masked
  only; keep translucent meshes non-Nanite.
- **Lumen timings look wrong when profiled** → async compute overlaps passes → profile with
  `r.Lumen.AsyncCompute 0`, ship with the default.
- **Visual Profiler numbers change between runs** (Godot) → window size changed → same viewport
  size every run.
- **Handheld fine for two minutes, slow after ten** → thermal throttling → soak at least 10
  minutes before calling it fixed.
- **Memory "leak" that is a cache** → pools fill once → compare after a full unload and reload.

## Explain to the user

"Your game was too slow on the weakest device, so I measured where each frame's time goes and
found the part that was holding it back. I changed one thing at a time and measured again ten
times, keeping only changes that really helped; anything that changes the look, I asked you
first. I also ran the game for a long session to check it does not slowly use more memory or
overheat."

## Resources

- [Engine profiling](references/engine-profiling.md): read at steps 3–4 for each engine's
  profilers, overlays, commands and cvars.
- [Fix catalogue](references/fix-catalogue.md): read at step 5 for fixes by cause, per engine.
- [Memory and soak](references/memory-and-soak.md): read at step 9 and for any `memory` class.
- [Mobile and handheld](references/mobile-and-handheld.md): read at steps 1 and 9 for phones,
  Steam Deck and other handhelds: heat, battery, frame caps.
- [External tools](references/external-tools.md): read at step 4 when the engine's tool cannot
  show the cost: RenderDoc, PIX, Tracy, vendor GPU profilers, Instruments, Android GPU Inspector.
- [Log format](assets/perf-log-format.md) and [example log](assets/perf-log.json): copy at
  step 8.
- `scripts/check_perf_log.py`: run at step 10 and after every entry. `--help`, `--json`; exit 0
  pass, 1 problems, 2 bad input.

## Related skills

- `performance-budgets`: targets, budgets, the benchmark route, the ten-run protocol and
  `frame_stats.py`; this skill starts where it reports a failure.
- `performance-optimization` (upstream): the generic loop, CPU vs GPU, draw calls, pooling, GC.
- `loading-and-streaming`: load times, streaming, and shader or pipeline compilation hitches.
- `settings-and-options`: quality presets, upscalers and frame caps that carry the fixes.
- `blender-to-engine`: LOD meshes and export settings for geometry fixes.
- `textures-to-engine`: texture compression, sizes and mipmaps for memory fixes.
- `engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`, `engine-cryengine`,
  `engine-threejs`: the `forjia engine` operations (`run`, `capture`, `logs`, `build`) used to
  reproduce and measure.
- `lod-hlod`, `vegetation-foliage`, `crowd-simulation`: the usual fixes when many objects or
  agents are the cost.
- `decision-cards`: how every question here is asked.

## Sources

- Godot class reference and CLI options (`doc/classes`, `main/main.cpp`):
  https://github.com/godotengine/godot/tree/master/doc/classes,
  https://github.com/godotengine/godot/blob/master/main/main.cpp; Godot docs, Debugger panel,
  Optimizing 3D performance, GPU optimization:
  https://docs.godotengine.org/en/stable/tutorials/scripting/debug/debugger_panel.html,
  https://docs.godotengine.org/en/stable/tutorials/performance/optimizing_3d_performance.html,
  https://docs.godotengine.org/en/stable/tutorials/performance/gpu_optimization.html
- Unity manual (deep profiling, ProfilerRecorder, GPU Resident Drawer, occlusion culling) and
  packages (Memory Profiler, Profile Analyzer, Adaptive Performance):
  https://docs.unity.com/en-us/engine/6000.6/manual/analysis/profiler/deep-profiling,
  https://docs.unity.com/en-us/engine/6000.6/script-reference/unity/profiling/profilerrecorder,
  https://docs.unity.com/en-us/engine/6000.7/manual/analysis/graphics-performance-profiling/in-urp/reduce-draw-calls-urp/reduce-rendering-work-on-cpu/gpu-resident-drawer,
  https://docs.unity.com/en-us/engine/6000.7/manual/cameras/occlusion-culling/getting-started,
  https://docs.unity3d.com/Packages/com.unity.memoryprofiler@1.1/manual/index.html,
  https://docs.unity3d.com/Packages/com.unity.performance.profile-analyzer@1.4/manual/compare-view.html,
  https://docs.unity3d.com/Manual/adaptive-performance/track-timing-thermal-data.html
- Unreal Engine 5: stat commands, Insights trace channels, LLM, Nanite, Lumen performance guide,
  CSV profiler (UE 4.27 page, same commands):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/stat-commands-in-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-insights-reference-in-unreal-engine-5,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-low-level-memory-tracker-in-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/nanite-virtualized-geometry-in-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-performance-guide-for-unreal-engine,
  https://docs.unrealengine.com/4.27/TestingAndOptimization/PerformanceAndProfiling/CSVProfiler
- O3DE CPU profiling and console docs, and the `rhi-gpu-profiler` switch in engine source:
  https://docs.o3de.org/docs/user-guide/profiling/cpu_profiling/,
  https://docs.o3de.org/docs/user-guide/editor/console/,
  https://github.com/o3de/o3de/blob/development/Gems/Atom/RHI/Code/Source/RHI.Profiler/Utils.cpp
- CRYENGINE 5 Profiling Quick Guide and Logging Data in Statoscope:
  https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/35260143,
  https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756813/pages/23306649
- Steam Deck compatibility (30 fps at 800p): https://partner.steamgames.com/doc/steamdeck/compat;
  Apple Game Performance template:
  https://developer.apple.com/documentation/xcode/analyzing-the-performance-of-your-metal-app
- Tools: RenderDoc (MIT) https://github.com/baldurk/renderdoc, Tracy (BSD-3-Clause)
  https://github.com/wolfpld/tracy, PIX https://devblogs.microsoft.com/pix/introduction/,
  Nsight Graphics https://developer.nvidia.com/nsight-graphics/get-started, RGP
  https://gpuopen.com/rgp/, AGI (Apache-2.0) https://developer.android.com/agi/start,
  Superluminal (commercial) https://superluminal.eu/
- Upstream `performance-optimization` (awesome-gamedev-agent-skills, Apache-2.0): CPU vs GPU,
  release-build and noise rules.
- Last verified: 2026-12-17 (Godot master XML and docs source, Unity 6.6–6.7 manual, Unreal
  Engine 5 docs, O3DE docs and source, CRYENGINE 5 docs, Steamworks, Apple, tool sites). Not
  verified: O3DE memory tools and `r_` cvars beyond `r_DisplayInfo`, and the exact launcher
  syntax of `rhi-gpu-profiler`; Unreal `memreport`, HLOD layer types and builder; PIX, Nsight
  Graphics and RGP licence terms (free downloads); Steam Deck 40 fps as a Valve rule.
