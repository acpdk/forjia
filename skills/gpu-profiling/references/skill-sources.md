# Sources of gpu-profiling

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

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
