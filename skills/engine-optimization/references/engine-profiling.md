# Engine profiling

Contents: what every capture needs; Godot 4.x; Unity 6; Unreal Engine 5; O3DE; CRYENGINE;
reading a capture.

## What every capture needs

1. A release-like build on the reference device, the benchmark route, and the settings preset
   under test. Editor numbers are for finding the cost, not for the log.
2. Vsync off and frame cap off for diagnosis, then confirm at the shipping setting.
3. A capture long enough to include the slow moment, and a note of the frame number or time.
4. One screenshot or exported capture saved next to the runs, named after the log entry id.

## Godot 4.x

**Overlays and command line** (options from `main/main.cpp`):

- `--print-fps`: prints frames per second to stdout. Project setting
  `debug/settings/stdout/print_fps` does the same in exported builds.
- `--disable-vsync`, `--max-fps 0`: uncapped diagnosis runs.
- `--fixed-fps N`: fixed simulation step; good for repeatable CPU tests, useless for GPU time.
- `--gpu-profile`: shows a GPU profile of the rendering tasks that took the most time.
- `--benchmark`, `--benchmark-file PATH`: editor-only run-time benchmark (JSON with the file
  option); start-up and loading belong to `loading-and-streaming`.
- `--profiling`: enables profiling in the script debugger (debug templates only).

**Editor debugger** (Debugger panel, while the game runs from the editor):

- **Profiler** tab: script functions, physics and process time per frame. Start before the slow
  moment, stop after, sort by self time.
- **Visual Profiler** tab: CPU and GPU time per rendering category. It measures only rendering
  CPU work, not scripts or physics. Categories marked "(Parallel)" overlap on the GPU, so
  removing one may save less than it shows. Results change with viewport size: keep the
  window size fixed between runs.
- **Monitors** tab: FPS, process times, memory, object and node counts, orphan nodes, draw calls,
  primitives, video memory, pipeline compilations.

**Scripted counters** (for automated runs and the log):

- `Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)`,
  `RENDER_TOTAL_OBJECTS_IN_FRAME`, `RENDER_TOTAL_PRIMITIVES_IN_FRAME`, `RENDER_VIDEO_MEM_USED`,
  `RENDER_TEXTURE_MEM_USED`, `RENDER_BUFFER_MEM_USED`, `MEMORY_STATIC`, `MEMORY_STATIC_MAX`,
  `OBJECT_NODE_COUNT`, `OBJECT_ORPHAN_NODE_COUNT`, `PHYSICS_3D_ACTIVE_OBJECTS`,
  `PHYSICS_3D_COLLISION_PAIRS`, `PIPELINE_COMPILATIONS_*`.
- `TIME_PROCESS` and `TIME_PHYSICS_PROCESS` are per-second values; time frames yourself for
  per-frame statistics (see `performance-budgets`).
- `Performance.add_custom_monitor()` adds your own counter to the Monitors tab.
- `RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)`
  and the other `RENDERING_INFO_*` values give the same render counters in code.
- `RenderingServer.viewport_set_measure_render_time(viewport_rid, true)`, then
  `viewport_get_measured_render_time_cpu()` and `viewport_get_measured_render_time_gpu()`, give
  CPU and GPU render time for one viewport. `get_frame_setup_time_cpu()` gives frame set-up time.

**First moves by class:** `cpu_game` → Profiler tab; `cpu_render` → Monitors draw calls and the
Visual Profiler CPU side; `gpu` → Visual Profiler GPU side and a test at lower
`rendering/scaling_3d/scale`; `memory` → Monitors over a long run.

## Unity 6

- **Profiler window** (Window > Analysis > Profiler): attach to a Development build on the
  device. CPU Usage module, Hierarchy or Timeline view, main thread and render thread. GPU
  module where the platform supports it.
- **Deep Profile**: instruments every script method. The manual says the application "runs
  significantly slower" and large projects can run out of memory. Use it to find a call, never
  for logged numbers. Enable in Build Profiles (Development Build, Deep Profiling) or the
  Profiler toolbar.
- **Profiler markers**: wrap your own hot code in `ProfilerMarker` scopes instead of Deep
  Profile for permanent visibility.
- **ProfilerRecorder**: reads counters in code, also in release players. The manual's example
  uses `ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Main Thread", 15)` and memory
  counters `"System Used Memory"` and `"GC Reserved Memory"`.
- **FrameTimingManager**: CPU and GPU frame times in players; release players need frame timing
  stats enabled in Player Settings (see `performance-budgets`).
- **Frame Debugger** (Window > Analysis > Frame Debugger): every draw call and why batches
  broke. First stop for `cpu_render`.
- **Profile Analyzer** package (`com.unity.performance.profile-analyzer`): compare two captures,
  before and after a change, marker by marker.
- **Memory Profiler** package (`com.unity.memoryprofiler`): snapshots and snapshot comparison
  for leaks and texture memory.
- **Rendering Statistics** (Game view Stats): quick batches and triangles view; editor only.

**First moves by class:** `cpu_game` → CPU Usage Hierarchy sorted by self ms; `cpu_render` →
Frame Debugger and render thread; `gpu` → GPU Frame Time and render scale test on the URP or HDRP
asset; `memory` → Memory Profiler snapshots before and after a level unload.

## Unreal Engine 5

**Console stats** (from the stat commands page):

- `stat unit`: Frame, Game, Draw, GPU, RHIT and DynRes times. The starting point.
- `stat unitgraph`: the same as a graph over time; `stat raw` for unfiltered data.
- `stat fps`, `stat game` (gameplay ticks), `stat gpu` (GPU passes), `stat scenerendering`
  (draw calls and render stats), `stat initviews` (visibility culling cost and effectiveness),
  `stat rhi` (RHI memory and counts), `stat memory` (subsystem memory).
- `ProfileGPU`: one-frame GPU breakdown (the Lumen performance guide names it for detail).
- `r.ScreenPercentage 50`: quick pixel-bound test. Restore after.
- `r.Lumen.AsyncCompute 0`: profile Lumen passes alone; restore after.

**Unreal Insights** (trace channels from the Insights reference):

- Launch with `-trace=cpu,gpu,frame,bookmark,log` for timing; add `loadtime,file` for I/O and
  `memory` (= `memalloc,callstack,memtag`) for memory. `-tracehost=IP` streams to a machine;
  `-tracefile` writes a file. `-statnamedevents` adds stat names to the CPU track.
- Open the trace in Unreal Insights: Timing Insights for threads, Memory Insights for
  allocations.

**CSV profiler:** `csvprofile start` and `csvprofile stop`, or `csvprofile frames=N`; files go to
`Saved/Profiling/CSV`. Feed the frame-time column to `frame_stats.py`.

**Memory:** `-LLM` enables the Low-Level Memory Tracker; `stat LLM` and `stat LLMFULL` show it;
`-LLMCSV` writes it to CSV continuously.

**Build:** profile Development or Test builds; Shipping strips most stats.

**First moves by class:** `cpu_game` → `stat game` and Insights CPU track; `cpu_render` →
`stat unit` Draw, `stat scenerendering`, `stat initviews`; `gpu` → `stat gpu`, `ProfileGPU`;
`memory` → `stat memory`, LLM, Memory Insights.

## O3DE

- **Built-in profiler**: enable the `Profiler` gem in the Project Manager, then open the ImGui
  tools and choose Profiler. It keeps the last 10 frames; Begin and End record up to 2 minutes
  at 120 fps; Capture saves JSON. Switch between visualizer and statistics views.
- **Markers**: `AZ_PROFILE_FUNCTION(Budget)` and `AZ_PROFILE_SCOPE(Budget, "name")` from
  `AzCore/Debug/Profile.h`; default budgets include Animation, Audio, AzCore, Editor, Entity,
  Game, System, Physics. `AZ_DEFINE_BUDGET(NAME)` adds one.
- **External CPU profilers as gems** (one at a time): Tracy (all platforms), Optick (Windows),
  Superluminal (Windows, commercial); a PIX gem (unverified). Tracy, Optick and Superluminal are
  the three profilers of the ExternalProfilers gem (O3DE API reference), kept in `o3de-extras`.
- **GPU capture**: the Atom RHI loads RenderDoc or PIX from the command-line switch
  `rhi-gpu-profiler` (values `RenderDoc` or `PIX`, from the engine source); exact launcher
  syntax is (unverified) — try `--rhi-gpu-profiler=RenderDoc`.
- **Overlay**: `r_DisplayInfo=1` in the console or a `.cfg` file shows debug information in the
  viewport.
- Other `r_` render cvars for cost: (unverified); list them with the console's cvar window on
  the engine version in use.
- Profile release builds; the docs warn debug and release behave differently.

## CRYENGINE

From the CRYENGINE 5 Profiling Quick Guide:

- `r_DisplayInfo 1`: frame rate, draw calls (DP, ShadowGen, Total, Instanced), polygons, shader
  cache misses, streaming I/O, video and system memory. `2` adds streaming and texture pool
  detail; `3` shows only FPS and frame time.
- `sys_enable_budgetmonitoring 1`: visual budget monitor for memory, draw calls and triangles.
- `profile 6`: time and percentage per subsystem, the designer-friendly view; `profile 1`: most
  expensive functions; `profile 5`: worker thread use. `profile_allthreads 1`,
  `profile_filter <module>`, `profile_smooth` refine it. Scroll Lock pauses the list.
- `r_Profiler 1`: Main, Render and GPU time and CPU waiting on GPU, with GPU split into scene,
  shadows, lighting, VFX; `r_profilerTargetFPS 30` sets the target; `r_Profiler 2` shows full
  scene costs. The Render thread reads 0 % in the Editor.
- `r_MeasureOverdraw 1|2|3`, `r_DeferredShadingDebug 2` (light overdraw), `r_ParticlesDebug 1|2`
  (particle coverage and overdraw), `e_ParticlesProfile 1`, `e_DebugDraw 16` (per-object debug
  gun), `r_PostProcessEffects 2` (active post effects).
- `es_profileComponentUpdates=3`: entity event counts and cost (5.6+).
- `MemInfo 1`, `MemStats 2000`, `SaveLevelStats` (XML asset report).
- **Statoscope**: set `e_StatoscopeLogDestination` (0 file, 1 socket) and
  `e_StatoscopeDataGroups` (letters, `+` and `-` at run time). The `r` group records function
  profiler data; `e_StatoscopeMaxNumFuncsPerFrame`, `e_StatoscopeMinFuncLengthMs` and
  `e_StatoscopeDumpAll` control its size. Use file logging to compare benchmark runs.
- Build: Profile configuration for numbers (`r_DisplayInfo` shows the build).

## Reading a capture

- Find the slow frame first, then the longest bar on the slow side in that frame.
- Sort by self time to find the function to change; sort by total time to find the system.
- A thread waiting on another is not slow itself: follow the wait.
- GPU passes marked parallel or async overlap: turning one off may save less than its bar.
- Compare the same frame range before and after; one capture of each is enough to point, ten
  runs are needed to log.
