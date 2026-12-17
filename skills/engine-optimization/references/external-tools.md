# External tools

Contents: when to leave the engine's tools; GPU frame debuggers; timeline profilers; vendor
GPU profilers; platform tools; licences and installs.

## When to leave the engine's tools

- The engine shows a GPU pass is slow but not why: use a GPU frame debugger or vendor profiler.
- The CPU cost is inside engine or driver code the engine profiler does not mark: use a
  sampling or timeline profiler.
- A platform problem (heat, scheduling, display timing): use the platform's own tool.

Installing any tool is the person's step or needs their yes (`tool-setup`); never download from
a mirror.

## GPU frame debuggers

- **RenderDoc** (MIT licence): single-frame capture for D3D11 and D3D12 (Windows), Vulkan and
  OpenGL ES 2.0–3.2 (Windows, Linux, Android) and OpenGL 3.2–4.6 Core (Windows, Linux); no
  Metal (RenderDoc README). Shows every draw,
  its state, textures and shaders, and per-draw GPU timings. O3DE loads it with the
  `rhi-gpu-profiler` switch; Unreal has a RenderDoc plugin (unverified name per version).
  Godot and Unity games can be launched from RenderDoc. Good first choice on any vendor.
- **PIX on Windows** (Microsoft; free download, licence terms on the download page
  (unverified)): for Direct3D 12. GPU captures for rendering, timing captures for CPU and GPU
  work and threading, and a System Monitor with live counters. O3DE has a `rhi-gpu-profiler`
  value for it (a PIX gem is (unverified)).
- **Xcode Metal debugger and Instruments** (Apple): GPU frame capture and the Game Performance
  template on macOS and iOS (see the mobile and handheld reference).

## Timeline profilers (CPU, with GPU zones)

- **Tracy** (BSD-3-Clause): instrumentation profiler with optional sampling, nanosecond
  timeline, memory and lock views. O3DE ships a Tracy gem in `o3de-extras`; other engines need
  integration code (Godot and Unity integrations exist as community projects (unverified)).
  Build the server yourself on Linux; Windows releases include `tracy-profiler.exe`.
- **Superluminal** (commercial): sampling profiler with instrumentation support, Windows; O3DE
  has a gem. Licence cost per seat: check the vendor site.
- **Optick**: free open-source profiler, development halted, Windows; O3DE has a gem.
- **Unreal Insights**: built into Unreal; prefer it over external tools for Unreal CPU work.

## Vendor GPU profilers

- **NVIDIA Nsight Graphics**: frame debugger and GPU Trace profiler for Direct3D 12, Vulkan
  (including ray tracing), OpenGL 4.2–4.6 and OpenXR, on Windows and Linux; RTX 20 series or
  newer, driver 535+. Free download with an NVIDIA developer account (licence terms
  (unverified)).
- **AMD Radeon GPU Profiler (RGP)**: low-level GPU timing for DirectX 12 and Vulkan on RDNA GPUs
  (Radeon RX 5000 series and newer, Ryzen with RDNA graphics, ROG Xbox Ally X); Windows 11 and
  Ubuntu 24.04 (Vulkan). Free download; source on GitHub (licence (unverified)).
- **Android GPU Inspector (AGI)** (Apache-2.0): system profiler and frame profiler for Android
  11+ supported devices; the app must be debuggable; choose Vulkan or OpenGL on ANGLE to match
  the game.
- Intel and Arm also publish GPU tools (Intel GPA, Arm Performance Studio) (unverified current
  names and licences).

## Platform tools

- **Windows**: PresentMon for frame pacing and present timings (see `performance-budgets`);
  PIX timing captures; Task Manager for process memory.
- **Linux and Steam Deck**: MangoHud overlay and logging (see `performance-budgets`).
- **macOS and iOS**: Instruments (Game Performance, Time Profiler, Allocations).
- **Android**: AGI; Android Studio profilers for CPU and memory.
- **Consoles**: platform holder tools under NDA; follow the platform's documentation, not this
  file.

## Licences and installs

| Tool | Licence (as checked) | Cost | Platforms |
|---|---|---|---|
| RenderDoc | MIT (repository LICENSE.md) | free | Windows, Linux, Android |
| Tracy | BSD-3-Clause (repository LICENSE) | free | Windows, Linux, macOS |
| PIX on Windows | Microsoft terms (unverified) | free download | Windows (D3D12) |
| Nsight Graphics | NVIDIA terms (unverified) | free download | Windows, Linux |
| Radeon GPU Profiler | (unverified) | free download | Windows, Linux |
| Android GPU Inspector | Apache-2.0 (repository LICENSE) | free | Windows, macOS, Linux host |
| Superluminal | commercial (O3DE docs) | paid | Windows |
| Optick | open source (O3DE docs; licence (unverified)) | free | Windows |
| Xcode Instruments | Apple developer tools | free with Xcode | macOS host |

Record the tool and version used in each log entry's `tool` field so the capture can be
repeated.
