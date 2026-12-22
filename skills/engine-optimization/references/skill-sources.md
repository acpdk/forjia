# Sources of engine-optimization

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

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
