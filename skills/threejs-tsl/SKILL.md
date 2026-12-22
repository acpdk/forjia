---
name: threejs-tsl
description: >
  Writes three.js shaders in TSL (Three Shading Language) for WebGPURenderer: node materials
  and their slots, Fn functions, uniforms, varyings, control flow, compute with storage
  buffers, post-processing with RenderPipeline, the automatic WebGL 2 fallback, and porting
  ShaderMaterial GLSL to nodes. A script scans the project for GLSL materials under
  WebGPURenderer and for old import paths. Includes a ready
  realistic frame (GI, reflections, volumetric fog, TRAA). Use for "TSL", "photorealistic
  three.js", "port my ShaderMaterial". Not for scene setup (use threejs-scene-setup) or standard
  materials and lights (use threejs-materials-lighting).
---

# three.js TSL

Delivers shaders for a three.js game written as TSL node graphs that run on `WebGPURenderer`
with WebGPU or its WebGL 2 fallback: node materials for custom looks, compute nodes for GPU
simulation, a `RenderPipeline` for post effects, `scripts/tsl_check.py` passing on the source
tree, and browser captures from both backends. Targets three.js r187 (npm 0.187.0).

## When to use

- Custom materials in a three.js game that uses or moves to `WebGPURenderer`: toon, water,
  dissolve, holograms, vertex animation, instanced effects.
- GPU compute in the browser: particles, boids, simulation (`compute-shaders` for the
  method).
- Post-processing with `RenderPipeline` and `pass()` nodes.
- Porting `ShaderMaterial` or `onBeforeCompile` code to nodes.

**Not this skill:** renderer, camera and loop setup (`threejs-scene-setup`), built-in
materials and lights (`threejs-materials-lighting`), loading models (`threejs-gltf-loading`),
GLSL effect maths (`shader-programming`), PixiJS filters (`pixijs-rendering`).

## Inputs

1. `game.yaml`: engine `threejs`, `platform.profiles` (phones and browsers in scope).
2. `package.json`: the three.js version; the renderer the project creates.
3. Existing materials and shaders: `ShaderMaterial`, `onBeforeCompile`, addon effects.
4. `.forjia/decisions.json`. Ask only the card below; choose node structure, uniforms and
   buffer types yourself and say what you chose.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and send any look review to a fresh
reviewer agent (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Move the game to the new WebGPU renderer? | Yes: TSL everywhere, WebGL 2 fallback included / Not now: keep WebGLRenderer and GLSL, new effects in GLSL / Only for a new feature that needs compute | *Always*, at step 1, when the project uses `WebGLRenderer` with custom GLSL |

## Workflow

1. **Pick the renderer** with the card. `WebGPURenderer` from `three/webgpu` runs WebGPU where
   the browser has it and falls back to WebGL 2; it runs node materials only, so every
   `ShaderMaterial` must be ported in the same change.
2. **Imports**: `import * as THREE from 'three/webgpu'` and TSL functions from `three/tsl`.
   Create the renderer and `await renderer.init()` before the first frame, or render inside
   `setAnimationLoop`.
3. **Materials**: start from the node version of the closest built-in
   (`MeshStandardNodeMaterial`, `MeshToonNodeMaterial`, `MeshBasicNodeMaterial`,
   `SpriteNodeMaterial`) and replace only the slots needed: `colorNode`, `normalNode`,
   `positionNode` (vertex displacement), `opacityNode`, `emissiveNode`; `fragmentNode` replaces
   all lighting.
4. **Logic in `Fn`**: wrap multi-step code in `Fn(() => { ... })()`; uniforms with
   `uniform(value)` and update `.value` from game code; `If`, `Loop`, `select` for control
   flow; `varying()` or `vertexStage()` to move work to the vertex stage.
5. **Compute**: `instancedArray(count, type)` buffers, `Fn(...)().compute(count, [64])`,
   `renderer.compute(node)` per frame; draw from the same buffer with `.toAttribute()` or
   `.element(instanceIndex)` in `positionNode`. Size the work with `compute-shaders`'
   `dispatch_calc.py --api webgpu`.
6. **Post**: `const pipeline = new THREE.RenderPipeline(renderer)`, `const scenePass =
   pass(scene, camera)`, chain nodes into `pipeline.outputNode`, then `pipeline.render()` in
   the loop instead of `renderer.render()`.
   For a realistic look start from `assets/realistic-pipeline.js` (screen-space GI and occlusion,
   stochastic reflections, volumetric fog, temporal anti-aliasing, bloom, grade) and read
   [realistic rendering](references/realistic-rendering.md) for tuning and for path-traced stills.
7. **Scan**: `python scripts/tsl_check.py src/`.
8. **Capture both backends**: run the game in a browser with WebGPU and once with
   `new THREE.WebGPURenderer({ forceWebGL: true })`; capture the same view from each
   (`web-game-playtest`) and compare. Check the browser console for node build errors.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Renderer for new web games with custom shaders | `WebGPURenderer` with its WebGL 2 fallback | three.js docs; `shader-programming` browser support notes |
| Imports | `three/webgpu` and `three/tsl` only (one copy of three) | three.js package exports |
| Readiness | `await renderer.init()` once; `render()` afterwards | three.js r181 deprecation of `renderAsync()` |
| Post-processing | `RenderPipeline` (named `PostProcessing` before r183) | three.js r183 |
| Compute workgroup | `[64]` for 1D | three.js default; WebGPU limits |
| Time | The `time` node (seconds), not a hand-made accumulator | three.js TSL docs |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Built-in node materials with one or two custom slots; scan passes. |
| indie | Custom node materials for the look, compute where needed, `RenderPipeline` post, both backends captured. |
| aa | Shared TSL function library, quality presets (render scale, effect toggles), compute fallbacks per backend, performance captures on a phone browser. |
| aaa | Node material system across the game, automated captures of both backends in CI, GPU timing with timestamp queries. |

## Review gate

- **Scan** (always): `python scripts/tsl_check.py src/ --json`. Pass: exit 0.
- **Builds** (always): the page loads with no node build errors or warnings in the console on
  WebGPU and on the WebGL 2 fallback.
- **Captures** (always): the same view from both backends; differences are explained (colour
  space and precision may shift slightly, shapes and effects must not).
- **Cost** (indie and up): frame time in the browser on the weakest device profile
  (`gpu-profiling`, `performance-budgets`).

## Gotchas

- Meshes vanish after switching to `WebGPURenderer` → `ShaderMaterial` is not supported →
  port to node materials (the scan finds them).
- `colorNode` set but nothing changes → `WebGLRenderer` ignores node slots → use
  `WebGPURenderer` (the scan finds this too).
- Blank first frames or a "called before the backend is initialized" warning →
  rendering before `init()` → `await renderer.init()`.
- Import errors for `three/nodes` → old path → `three/tsl`.
- JavaScript `if` inside `Fn` runs once at build time → it is not shader control flow → `If()`
  or `select()`.
- `a + b` on nodes gives a string → JavaScript operators do not work on nodes → `.add()`,
  `.mul()`, `.sub()`.
- vec3 storage reads look shifted on the CPU → vec3 elements are padded to 16 bytes → read
  with a stride of 4 floats.
- A uniform changed every frame rebuilds the material → assigning a new node instead of
  `.value` → keep the node, change `.value`.

## Explain to the user

"I wrote the game's special effects in three.js's new shader system, which runs on the modern
WebGPU graphics in browsers that have it and falls back automatically elsewhere. A scan checks
nothing in the code still uses the old shader style that would vanish, and I captured the game
in both modes to make sure it looks the same."

## Resources

- `assets/toon-water.js`: a three-band toon material and a water colour as node materials;
  runs on three.js 0.187.0.
- `assets/realistic-pipeline.js`: `createRealisticPipeline()`, the whole frame of a realistic
  game with three quality presets; copy it into the game. Runs on three.js 0.187.0.
- `scripts/tsl_check.py`: run on the source folder after shader changes and before a release.
- `references/realistic-rendering.md`: read for a realistic or AAA look in three.js: what the scene
  must bring, wiring, tuning, path tracing, large levels, captures without a GPU, known traps.
- `references/tsl-guide.md`: read when porting GLSL to TSL, writing compute or post nodes, or
  looking up node names.

## Related skills

- `engine-threejs`, `threejs-scene-setup`: renderer setup, loop and captures.
- `threejs-materials-lighting`: built-in materials and lights.
- `shader-programming`: the maths behind effects and the GLSL side.
- `toon-shading`, `water-shaders`, `raymarching-sdf`, `compute-shaders`: recipes this skill
  implements in TSL.
- `web-game-playtest`: browser runs and captures.
- `gpu-profiling`: browser GPU timing.
- `decision-cards`: how every question here is asked.

## Sources

- three.js documentation, TSL (node functions, `compute`, `instancedArray`, `instanceIndex`,
  control flow): https://threejs.org/docs/TSL.html
- three.js wiki, "Three.js Shading Language" (imports, `Fn`, `uniform`, NodeMaterial slots,
  `varying`): https://github.com/mrdoob/three.js/wiki/Three.js-Shading-Language
- three.js r187 source: `renderAsync()` deprecated in r181, `PostProcessing` renamed
  `RenderPipeline` in r183 (`src/renderers/common/Renderer.js`, `PostProcessing.js`).
- Last verified: 2026-12-19 with three.js 0.187.0: `assets/toon-water.js` and the compute
  example in the reference render in headless Chromium on the WebGL 2 backend (no GPU adapter
  for WebGPU was available there).
