# Sources of compute-shaders

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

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
