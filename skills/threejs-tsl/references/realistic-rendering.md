# Realistic rendering in three.js

Contents: three levels · what the scene must bring · wiring · tuning · cost · anti-aliasing · path-traced stills ·
large levels, splats · captures without a GPU · traps found.

Verified on 2026-12-22 with three.js 0.187.0 in headless Chromium, on a wet night alley of 1.2
million triangles with computed PBR textures, on both backends (WebGL 2 on SwiftShader, WebGPU on
llvmpipe).

## Three levels

| Level | What it is | Use it for |
|---|---|---|
| Basic | `MeshStandardMaterial`, shadow maps, environment map, ACES (`threejs-materials-lighting`) | The floor of every game, and the low preset |
| Real time, advanced | `assets/realistic-pipeline.js`: screen-space GI and occlusion, stochastic reflections, volumetric fog, temporal anti-aliasing, bloom, grade | The realistic look in the running game |
| Path traced | `three-gpu-pathtracer` | Reference to compare light against, key art, trailers |

## What the scene must bring

The pipeline adds light transport, not detail. The same alley looked real only after:

- Every map of a surface came from one height field, so relief, dirt, water and roughness agree.
- Water is flat in the height map, with roughness near 0.03 and a darker base colour; wet stone
  around it has roughness 0.25 to 0.5.
- The ground has real displaced geometry (about 1.4 cm per quad) under its normal map.
- Openings are holes with depth: frame, sill and lintel, never a picture of a window.
- Hard edges have a bevel (4 to 20 mm), so each one catches a highlight.
- One cold key from behind, one warm lamp near the camera, one coloured sign: three motivated lights.

## Wiring

1. `new THREE.WebGPURenderer({ antialias: false })`, shadows on, `await renderer.init()`.
2. Copy `assets/realistic-pipeline.js` and `assets/steady-antialiasing.js` into the game and pass every shadowed light in `lights`.
3. Fit `fog.min` and `fog.max` to the space; the march is spread over that box.
4. Call `frame.render()` in the loop. After changing camera or quality call `frame.dispose()` and
   build it again; a resize is followed by the passes.
5. For lenses, depth of field and motion blur pass `lens` (the
   `cinematography` skill's `assets/threejs-cine-camera.js`).
6. For a real sky, sunsets and haze over distance pass `air` ([open sky](open-sky.md)).
7. Keep `renderer.toneMapping` out of it: the pipeline applies ACES once.

## Tuning

| Symptom | Setting |
|---|---|
| Image washed out, blacks grey | Lower `fogAmount` first (0.05 to 0.15 at night) |
| No visible colour bounce | Raise `bounce` (3 to 10) |
| Dirty halos around objects | Lower `occlusion` or `reach` |
| Reflections cut off behind objects | Raise `mirror.thickness` a little; add an environment map for the space |
| Wet stone sparkles | Raise its lowest roughness to 0.24 or more; check mipmaps and anisotropy |
| Neon or lamps do not glow | `emissiveIntensity` 20 or more, so they pass the bloom threshold of 1 |

## Cost

Screen-space GI, reflections and fog are the expensive passes. Lower `quality`, then the pixel
ratio, then shadow map sizes. Measure on the weakest device in `platform.profiles`
(`gpu-profiling`).

One measurement exists: a horror corridor built from parts of this pipeline, 1.2 million triangles
drawn per frame with its shadows, 1920x1080, GTX 1050 Ti 4 GB, 2026-12-22. Without GI, reflections and
fog, drawn at 0.6 of the size and upscaled: 122 fps. With all three at 0.75: 16 fps. The computer froze
during that benchmark, which ran with the frame limit off. The cause was not proven, but the
desktop is drawn by the same card, so every realistic game does this:

- Starts on `low`, the default. A higher level is the player's choice or follows a measurement.
- Draws at most 60 frames a second and nothing while a menu or pause covers the scene. The ForjIA
  runtime has the limit (`maxFps`); a game with its own loop writes it.
- Lowers the quality by itself when the mean frame of two seconds passes 25 ms (common practice).
- Refuses to start on a software renderer (`SwiftShader`, `llvmpipe` in the WebGL renderer name)
  unless a test asks for it: the processor would draw every pixel.
- Is measured as `gpu-profiling` says under "On a person's computer".

## Anti-aliasing

`steadyAntialiasing()` takes the place of three.js's `traa()`: it limits the colour of the past to the
lowest and highest colour around the pixel, not to their average and standard deviation, a step that a
patent in force describes (`patent-check`, `references/techniques.md`). Do not put `traa()`, `taau()` or
`temporalReproject()` back without reading that page: in r187 the three use that step. In a test
scene of thin posts and a moving ball (960x540, `low`, on a GTX 1050 Ti in Chrome, WebGPU and WebGL 2,
2026-12-28) a still picture flickered about 30 % less than with `traa()`, almost no coloured trail was
left, and the whole frame took the same time within 0.2 ms. The price: what was just uncovered, and a
thin far edge while the camera moves, stay jagged for a few frames. Do not smooth only those pixels with
a second method: the same page lists patents on picking a method pixel by pixel. Headless Chrome gave
WebGPU a software adapter; it needed a window to use the card.

## Path-traced stills

```js
import { WebGPUPathTracer, FogVolumeNodeMaterial } from 'three-gpu-pathtracer/webgpu';

const tracer = new WebGPUPathTracer(renderer); // needs the WebGPU backend, not the fallback
tracer.maxBounces = 4;
await tracer.setScene(scene, camera);          // builds the BVH
renderer.setAnimationLoop(() => tracer.renderSample());
```

- Reads standard and physical materials and the same lights, so the scene needs no second version.
  Bake skinned characters to still geometry first.
- Clean it with Open Image Denoise: `OIDNDenoiser` in the browser, or the `pyoidn` package on
  saved float pixels.
- Version 0.0.31 calls its WebGPU tracer not yet stable: pin it and `three-mesh-bvh`.

## Large levels and captured places

- Sun over a large level: `CSMShadowNode` from `three/addons/csm/CSMShadowNode.js`, three or four
  cascades, instead of one stretched shadow map.
- A real place: Gaussian splats with Spark (`@sparkjsdev/spark`, MIT) mix with meshes, but need
  `WebGLRenderer`, so they do not combine with this pipeline. Splats carry their own light: use them
  for backgrounds, with simple invisible meshes for collision.
- Neither was run for this reference.

## Captures without a GPU

- WebGL 2 on SwiftShader renders the pipeline at about 5 s per frame at 960x540 on 4 cores. Let 6 to
  16 frames accumulate before the capture.
- WebGPU on SwiftShader lost the device after 15 s of work. Mesa's llvmpipe
  (`mesa-vulkan-drivers`) with `--enable-features=Vulkan --use-vulkan=native` ran it.
- Stop the free-running loop and render counted frames, so two captures can be compared.

## Traps found

- Video memory grows with every change of quality → `RenderPipeline.dispose()` frees only its last
  quad, and the passes and effects keep their textures (about 180 MB per change at 1920x1080 for this asset) →
  dispose every node, as `disposeNodes()` in the asset does; check that
  `renderer.info.memory.texturesSize` returns to its first value.
- Black screen on WebGPU, fine on the WebGL 2 fallback, console says "color attachment bytes per
  sample (40) exceeds maximum (32)" → five render targets in the scene pass → keep four: put
  metalness and roughness in the alpha of base colour and normal.
- `ssr` in stochastic mode without `metalnessNode` → the shader fails to build and reflections are
  black, although the option is documented as optional → pass it.
- Fog volume black → the lights are not on the fog's layer → `light.layers.enable(layer)`.
- A baked skinned mesh vanishes at some angles → it kept the old bounds →
  `geometry.computeBoundingSphere()`.
- `FogVolumeNodeMaterial` crashes the path tracer 0.0.31 with "Cannot destructure property
  'geometry'" → its raster-only opacity graph is evaluated → set `material.opacityNode = null` on the
  tracer's copy of the fog.
- Double tone mapping → `renderOutput` and the pipeline both convert → `outputColorTransform = false`.
