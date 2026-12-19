---
name: compute-shaders
description: >
  Writes and wires compute shaders for games: GPU particles and boids, grass and crowd
  culling, fluid and wave simulation, terrain and voxel meshing, image filters. Covers
  workgroup sizes, dispatch counts, buffers and textures, barriers, readback without stalls,
  and each engine's path (Godot RenderingDevice, Unity ComputeShader, Unreal global shaders and
  Niagara, three.js TSL compute). A script sizes the dispatch against each API's limits. Use
  for "move this to the GPU", "100,000 particles", "simulate on the GPU". Not for per-pixel
  material effects (use shader-programming).
---

# Compute shaders

Delivers a compute pass the game can run every frame or on demand: the kernel, a dispatch
sized by `scripts/dispatch_calc.py` for every target API, buffers created once and reused, a
CPU reference for a small case that the GPU result matches, and a GPU capture showing its
cost. Compute pays off when thousands of independent items do the same work; for a few
hundred items the CPU is often faster once upload and readback are counted.

## When to use

- Simulating many things at once on the GPU: particles, boids, grass blades, crowds,
  cloth, fluid grids, wave spectra (FFT oceans), cellular automata.
- Generating data: terrain heightmaps, voxel meshes, distance fields, navigation flow
  fields, mipmaps and blurs of custom textures.
- GPU culling and indirect drawing for large instance counts.
- "Move this to the GPU", "the CPU can't keep up with this many objects".

**Not this skill:** material effects that run per pixel of a mesh (`shader-programming`, the
engine shader skill), the particle authoring tools (`unreal-niagara`, `vfx`), measuring whether
the GPU is the bottleneck (`gpu-profiling`), CPU-side multithreading
(`performance-optimization`).

## Inputs

1. `game.yaml` or `.forjia/brief.json`: `engine`, `platform.profiles` (web and mobile change
   what compute is available).
2. The CPU version of the work, or a description: item count, inputs, outputs, and who reads
   the result (only the GPU for drawing, or game code on the CPU).
3. The frame budget for the pass (`performance-budgets`, `gpu-profiling`).
4. `.forjia/decisions.json`. Ask only the card below; choose group size, buffer layout,
   precision and synchronisation yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
option the brief and the device list imply, else the recommended one, and record it with
`"auto": true`. A review that waits on the person goes to a fresh reviewer agent (autonomy
contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Devices without compute (older phones, WebGL-only browsers): what happens? | A simpler CPU version with fewer items / The feature is off there / Those devices are not supported | *Always*, at step 1, when a device in the brief may lack compute |
| How many items at most? | The count the design needs, capped for the weakest device / As many as the best device holds, scaled per quality preset | Before step 3, when the count changes what the player sees |

## Workflow

1. **Confirm compute exists on every target**: Godot needs Forward+ or Mobile (not
   Compatibility); Unity checks `SystemInfo.supportsComputeShaders`; WebGPU in the browser
   or three.js `WebGPURenderer`, whose WebGL 2 backend emulates only simple compute. Plan the
   fallback from the card.
2. **Write a CPU reference** for 8 to 64 items that produces the expected output; keep it as a
   test.
3. **Lay out the data**: structure of arrays or 16-byte aligned structs (std430 rules; vec3
   occupies 16 bytes), double buffers for state that reads neighbours, one buffer per role.
4. **Size the dispatch**: `python scripts/dispatch_calc.py --items 100000 --group 64 --api
   webgpu` and again for each target API. Use the group size it passes everywhere; 64 is the
   safe default for 1D work, 8 × 8 for images.
5. **Write the kernel** (`references/compute-recipes.md`): one invocation per item, an early
   return past the item count, no divergent loops over neighbours without a bound.
6. **Wire it in the engine**: create buffers and pipelines once at load; dispatch per frame;
   bind the output straight to the draw (indirect draw or a vertex buffer) so nothing returns
   to the CPU.
7. **Read back only when game code needs the data**, and late: two or three frames after the
   dispatch, asynchronously (`AsyncGPUReadback` in Unity, `buffer_get_data_async` or a
   delayed `sync()` in Godot's local device, `getArrayBufferAsync` in three.js).
8. **Match the reference**: run the kernel on the reference input, read back once in a test,
   compare within a tolerance (1e-4 relative for float maths).
9. **Profile**: capture a frame (`gpu-profiling`) and record the pass time per device.

## Defaults

| Decision | Default | Source |
|---|---|---|
| 1D group size | 64 | Common practice: a multiple of both 32- and 64-wide hardware waves |
| 2D group size | 8 × 8 | Common practice |
| WebGPU guaranteed limits | 256 invocations, 256 × 256 × 64, 65,535 groups per axis, 16 KiB shared | WebGPU spec defaults (MDN GPUSupportedLimits) |
| Vulkan and GLES 3.1 guaranteed limits | 128 invocations, 128 × 128 × 64, 65,535 groups, 16 KiB shared | Vulkan required limits; OpenGL ES 3.1 |
| D3D11 cs_5_0 limits | 1,024 invocations, z ≤ 64, 65,535 groups, 32 KiB shared | Microsoft `numthreads` and Direct3D 11 resource limits |
| Readback | Asynchronous, 2 or 3 frames later | Godot compute shader tutorial; common practice |
| Buffer layout | std430, vec4-aligned structs | GLSL std430 rules |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One kernel, fixed counts, no readback; CPU fallback skipped if every target has compute. |
| indie | Dispatch checked per API, CPU reference test, fallback from the card, captured cost. |
| aa | Double-buffered state, indirect drawing, quality presets for counts, async readback, per-device cost budgets. |
| aaa | GPU-driven culling and LOD, async compute queues where the API has them, shader permutation control, automated captures in CI. |

## Review gate

- **Dispatch** (always): `python scripts/dispatch_calc.py --items N --group G --api API --json`
  for every target API. Pass: exit 0 on each.
- **Reference match** (indie and up): the test that runs the kernel on the reference input and
  compares with the CPU result passes.
- **Compile** (always): `glslangValidator` on `.comp` files, the engine's compile for the rest.
- **Cost** (indie and up): the compute pass in a GPU capture fits its budget
  (`gpu-profiling`).

## Gotchas

- Items past the end get processed → the dispatch rounds up → early return when the id is
  past the count.
- Garbage in the second half of a vec3 array → std430 pads vec3 to 16 bytes → use vec4 or
  three floats.
- Frame time spikes when compute runs → synchronous readback stalls the CPU until the GPU
  finishes → read back late and asynchronously, or never.
- Neighbour reads see half-updated data → reading and writing the same buffer → ping-pong
  two buffers.
- Works on desktop, fails on WebGPU → group of 512 or 1,024 → stay within 256
  (`dispatch_calc.py`).
- Godot compute does nothing under the Compatibility renderer → it has no RenderingDevice →
  switch renderer or use the CPU fallback.
- Windows driver reset on a long dispatch → TDR after about two seconds of GPU work → split
  the work across frames or dispatches.
- Shared memory races → missing `barrier()` / `GroupMemoryBarrierWithGroupSync()` between
  writes and reads.

## Explain to the user

"I moved the heavy, repeated work to the graphics card, which handles thousands of small jobs
at once. It runs every frame without waiting on the rest of the game, a test checks it gives
the same answers as a simple version, and a capture shows how much of the frame it costs."

## Resources

- `scripts/dispatch_calc.py`: run for every target API whenever item counts or group sizes
  change.
- `references/compute-recipes.md`: read when writing the kernel or wiring it: GLSL kernel,
  Godot RenderingDevice, Unity ComputeShader and three.js TSL compute, and the barrier rules.

## Related skills

- `water-shaders`: FFT oceans and wave buffers.
- `raymarching-sdf`: distance fields baked by compute.
- `unity-shaders`, `unreal-materials`, `threejs-tsl`, `godot-shaders`: engine shader syntax.
- `unreal-niagara`, `vfx`: authored GPU particles.
- `gpu-profiling`: what the pass costs.
- `performance-budgets`: the budget it must fit.
- `decision-cards`: how every question here is asked.

## Sources

- MDN, GPUSupportedLimits (WebGPU default limits):
  https://developer.mozilla.org/en-US/docs/Web/API/GPUSupportedLimits
- Khronos, Vulkan specification, Required Limits table (maxComputeWorkGroupInvocations 128,
  maxComputeWorkGroupSize 128 × 128 × 64, maxComputeWorkGroupCount 65,535,
  maxComputeSharedMemorySize 16,384).
- Microsoft, `numthreads` (cs_5_0: z ≤ 64, 1,024 threads) and Direct3D 11 resource limits:
  https://learn.microsoft.com/en-us/windows/win32/direct3dhlsl/sm5-attributes-numthreads
- Godot documentation, Using compute shaders (Forward+ and Mobile only, local
  RenderingDevice, submit and sync, TDR):
  https://docs.godotengine.org/en/stable/tutorials/shaders/compute_shaders.html
- three.js TSL documentation (`compute()`, `instancedArray`, `instanceIndex`):
  https://threejs.org/docs/TSL.html
- Last verified: 2026-12-19. The GLSL kernel compiles with glslangValidator 15.1.0; the TSL
  compute example runs on three.js 0.187.0 (WebGL 2 backend in headless Chromium).
