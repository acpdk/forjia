# GPU tools

Contents: which tool per device · engine profilers · where pass timings live · turning a
capture into timings.csv · common causes by symptom.

## Which tool per device

| Device and API | Tool | What it gives |
|---|---|---|
| Windows, Linux, Android with Vulkan, D3D11, D3D12, OpenGL or GLES | RenderDoc | Frame capture: every draw, its state, textures and shaders; relative event timings |
| Windows, Direct3D 12 | PIX on Windows | Timing captures (CPU and GPU timelines) and GPU captures with per-event timings and counters |
| NVIDIA GPUs | Nsight Graphics (GPU Trace) | Per-pass timings, unit throughput, shader hot spots |
| AMD GPUs, D3D12 or Vulkan | Radeon GPU Profiler | Wavefront occupancy, barriers, per-pass timings |
| Apple (macOS, iOS) with Metal | Xcode Metal debugger and Instruments (Metal System Trace) | GPU frame capture with per-encoder timings, shader cost, memory |
| Android, Vulkan or GLES | Android GPU Inspector | System profile (GPU counters, frame time) and Vulkan frame profiler |
| Arm Mali GPUs | Arm Performance Studio (Streamline, Frame Advisor, Mali Offline Compiler) | Counters, per-frame analysis, static shader cost |
| Qualcomm Adreno GPUs | Snapdragon Profiler | Counters, frame capture, render pass timings |
| Browser, WebGL | Spector.js | Frame capture of WebGL calls and states (no timings) |
| Browser, WebGPU | Chrome DevTools Performance panel; timestamp queries (three.js `trackTimestamp`) | GPU track; per-pass GPU time where the browser allows timestamp queries |

RenderDoc has no Metal support; on Apple use Xcode. On a laptop with two GPUs, make sure the
game and the tool run on the same one.

## Engine profilers

| Engine | GPU view | Pass breakdown |
|---|---|---|
| Godot 4 | Debugger > Visual Profiler (CPU and GPU ms per frame and per render step) | Visual Profiler rows; RenderDoc launched on the game for draw-level detail |
| Unity 6 | Profiler window, GPU Usage module (needs a supported API); Frame Debugger for passes and SRP batches | Profiler GPU module per marker; RenderDoc integration from the Game view |
| Unreal 5 | `stat unit` (Frame, Game, Draw, RHIT, GPU), `stat gpu`, `ProfileGPU` (Ctrl+Shift+Comma), Unreal Insights with the GPU trace channel | `stat gpu` and `ProfileGPU` list passes with ms |
| three.js | `forjia engine measure`: median GPU, compute and CPU time per frame; for one pass, `renderer.info` with timestamp tracking; browser DevTools | Per render and compute call with timestamps |

## Where pass timings live

- **Godot**: Visual Profiler lists render steps (shadows, opaque pass, transparent pass,
  post) with GPU ms; copy the rows of three frames.
- **Unity**: Profiler GPU module hierarchy view; group by the URP markers (DrawOpaqueObjects,
  DrawTransparentObjects, Shadows, post-processing passes).
- **Unreal**: `ProfileGPU` dumps a pass tree to the log; `stat gpu` shows averaged pass
  times on screen; `csvprofile` frames give CSV per stat.
- **RenderDoc**: Event Browser, clock button for durations; select the marker regions
  (render passes) and add their children.
- **PIX**: Timing capture, GPU timeline per event and marker.

## Turning a capture into timings.csv

1. Name passes consistently: map the tool's markers to the budget names (`shadows`,
   `depth_prepass`, `opaque`, `sky`, `transparent`, `post`, `ui`, plus effect names such as
   `water`, `outline`, `raymarch_fog`, `compute_particles`).
2. One row per pass per frame: `frame,pass,gpu_ms`. Several markers that belong to one pass
   in one frame are summed by the script.
3. Record the device, build, resolution and scene in `docs/performance.md` next to the file.

## Common causes by symptom

| Symptom in the capture | Likely cause | First fix |
|---|---|---|
| Time scales with resolution | Pixel cost: heavy shaders, overdraw, post at full res | Lower post resolution, cut overdraw, simplify the shader |
| Opaque pass long, few pixels covered | Vertex cost or too many draws | LOD, instancing, batching (`engine-optimization`) |
| Transparent pass long | Overdraw from particles, foliage, UI | Smaller particles, fewer layers, cutout instead of blend |
| Shadows long | Cascade count, shadow resolution, shadow casters | Fewer cascades, shorter shadow distance, disable small casters |
| Post long on phones | Full-screen passes and bandwidth | Merge passes, lower resolution, fewer render targets |
| Frame fine, then slows after minutes | Thermal throttling | More headroom and a frame cap |
| One draw very long | A single costly shader (raymarch, water) | Bound it to a proxy, lower its resolution, cap its steps |
