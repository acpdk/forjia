# The look in every engine

Contents: the rule · technique per engine for realistic 3D · technique per engine for the other
styles · when the engine or the device cannot do it · what to tell the person.

## The rule

The look the person asked for is the goal in every engine and in every style. The engine decides
the technique, never the ambition.

1. Aim every art, light and post task at the full target of the family (`style-targets.md`, or
   `aaa-target.md`), whatever the engine.
2. For each thing the look needs, take the best technique the engine has: the first cell of the
   table below that runs on the player's weakest device.
3. When the engine lacks a technique, get the same visible result another way, in this order: an
   official add-on or a library with a licence that fits, a shader written for the game, light or
   detail baked offline, a cheaper trick seen from the game's camera.
4. When the frame time does not hold, lower the samples, the internal resolution, the distance and
   the size of the space before dropping the effect that carries the look.
5. Never answer a hard look with a softer style, a lower target or another engine. Another engine is
   offered only when the person asks about engines, or when the engine cannot ship to a target.
6. Report what the capture reaches and what is missing, by pillar, with the technique tried.

## Realistic 3D

| The look needs | Unreal | Unity | Godot | three.js | O3DE |
|---|---|---|---|---|---|
| Bounced light | Lumen; GPU Lightmass baked where Lumen does not run (mobile renderer) | HDRP: screen-space GI, ray-traced GI; URP: Adaptive Probe Volumes, baked lightmaps | Forward+: SDFGI, VoxelGI, SSIL; every renderer: LightmapGI baked | `ssgi` node; lightmaps baked in Blender for what is off screen | Diffuse Probe Grid, Diffuse Global Illumination component |
| Reflections on wet or polished surfaces | Lumen reflections | HDRP: SSR, ray-traced; URP: SSR (not on WebGL), reflection probes | Forward+: SSR; every renderer: ReflectionProbe | `ssr` node in stochastic mode; `Reflector` for one flat mirror; environment map per space | Reflection Probe, cubemap capture |
| Contact and crevice darkening | Lumen and SSAO | HDRP: contact shadows, SSAO; URP: SSAO | Forward+: SSAO, SSIL; else AO baked in the ORM map | occlusion output of `ssgi`; `GTAONode` when that costs too much | SSAO component |
| Sun shadows over a large level | Virtual Shadow Maps | shadow cascades | 4-split PSSM on DirectionalLight3D | `CSMShadowNode` addon | Directional Light cascades |
| Light with volume | Volumetric Fog on Exponential Height Fog | HDRP: volumetric fog and clouds; URP: a full-screen raymarch pass written for the game | Forward+: volumetric fog and FogVolume; else fog planes and shaft meshes | `VolumeNodeMaterial` lit by the shadowed lights | Deferred Fog; shaft meshes |
| Clean edges, no shimmer | TSR | TAA, STP | TAA, FSR2; MSAA on every renderer | `steadyAntialiasing()` of `threejs-tsl`; MSAA without post | TAA, contrast adaptive sharpening |
| Dense geometry | Nanite | LOD groups, GPU Resident Drawer | mesh LOD made on import, visibility ranges, occlusion culling | `InstancedMesh`, `BatchedMesh`, `LOD`, meshopt compression | LODs from the scene pipeline |
| A captured real place | scans as Nanite meshes | scans with LODs | scans with LODs | scans, or Gaussian splats mixed with meshes (Spark, MIT, needs `WebGLRenderer`) | scans with LODs |
| Reference stills, trailers, key art | Path Tracer | HDRP path tracing | Movie Maker mode with every quality setting at its highest | `three-gpu-pathtracer` (MIT, needs WebGPU): hours without a GPU, never the running game | the highest quality settings |

Before using a cell, confirm it in the documentation of the installed version: features move
between renderers from one release to the next.

What makes an image look real is the same in all of them: relief, roughness that varies, dirt where
weather puts it, one motivated light, bounce, and depth. A material with those on a light engine
beats a flat material on a heavy one, so spend there first.

## Other styles

`assets/profiles.json` lists, under `extra_work`, how to reach a family in an engine that needs more
steps for it; `style_profile.py show FAMILY --engine ENGINE` prints it. The general routes:

| The look needs | Where the engine has no ready feature |
|---|---|
| A sharp pixel grid | A render target at the base resolution, whole-number scale, nearest filter; every temporal or blurring effect off |
| Light in bands, face shadows | A custom lit shader or material graph; every engine here allows one |
| Outlines | Inverted hull made in the model when there is no full-screen pass; an edge pass on depth and normals when there is |
| Brush strokes, smoothing | Strokes in textures and normals first; a Kuwahara full-screen pass where post is allowed |
| Colours exactly as painted | Unlit materials, a neutral tonemapper, auto exposure off |
| Fixed palette and tiles of a console | Limits kept in the art files, so the engine only has to show them unfiltered |

## When the engine or the device cannot do it

- **The person's computer is weak, the player's is not:** build and check at low editor settings,
  bake light on the CPU overnight, and capture the high preset on the target machine. The look does
  not change because the development machine is small.
- **The player's device is weak:** bake light, reflections and occlusion; one real-time light with
  shadows; fewer and smaller spaces with the same material quality.
- **No GPU for a capture:** a software renderer (SwiftShader, llvmpipe) draws the same image
  slowly. It proves the look and says nothing about frame rate; report that no fps was measured.
- **The file is too big for the web:** compress textures (KTX2), share trim sheets and load one
  space at a time, before lowering the resolution of what fills the screen.

## What to tell the person

"The look you asked for is the goal in this engine too. For X the engine has Y, so I used it; Z has
no equivalent, so I did it with W. The capture reaches N % of the target; what is missing is ..."

## Sources

- three.js 0.187.0 source (`examples/jsm/tsl/display`, `examples/jsm/csm`), rendered in Chromium
  for this table: `ssgi`, `ssr`, `steadyAntialiasing()`, `VolumeNodeMaterial`, `three-gpu-pathtracer` 0.0.31.
- Unity: render pipeline feature comparison, 6000.7
  (https://docs.unity.com/en-us/engine/6000.7/manual/render-pipelines/choose-a-render-pipeline/feature-comparison)
  and HDRP features
  (https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@17.1/manual/HDRP-Features.html).
- Unreal: Lumen technical details
  (https://dev.epicgames.com/documentation/unreal-engine/lumen-technical-details-in-unreal-engine)
  and GPU Lightmass
  (https://dev.epicgames.com/documentation/en-us/unreal-engine/gpu-lightmass-global-illumination-in-unreal-engine).
- Godot: environment and post-processing
  (https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html) and
  this repository's `godot-3d-essentials` renderer table.
- O3DE: Atom features (https://docs.o3de.org/docs/atom-guide/features/).
- Spark, Gaussian splats for three.js: https://github.com/sparkjsdev/spark
- Last verified: 2026-12-22. Only the three.js column was run; the other columns come from the
  engines' documentation and from this repository's engine skills.
