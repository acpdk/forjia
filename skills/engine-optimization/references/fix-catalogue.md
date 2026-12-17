# Fix catalogue

Contents: how to use this catalogue; draw calls and batching; culling; LOD and HLOD; overdraw
and transparency; shadows; lighting and global illumination; post-processing; physics;
scripting hot paths; multithreading; memory; settings presets.

## How to use this catalogue

- Find the section for the class and cost the profiler showed. Try the first fix that applies.
- Each fix is one log entry. Re-measure before trying the next.
- Fixes marked **visible** change what players see: show a before and after capture and follow
  the recorded "too slow: what gives?" answer from `performance-budgets` first.
- Asset-side fixes (new LOD meshes, smaller textures) go to `blender-to-engine` and
  `textures-to-engine`; this catalogue says when to ask for them.

## Draw calls and batching (`cpu_render`)

Signs: high draw call count, render thread or "Draw" near frame time, GPU waiting.

- **Share materials and atlas textures** so objects can batch: fewer unique materials per scene
  (common practice).
- **Godot**: the RenderingDevice renderers instance `MeshInstance3D` nodes that share the same
  mesh and material automatically; materials must be opaque for this. For thousands of copies
  (grass, rocks, crowds), use `MultiMeshInstance3D` with a `MultiMesh`. 2D canvas items batch
  automatically.
- **Unity (URP and HDRP)**: keep shaders SRP Batcher compatible. For many objects, enable the
  **GPU Resident Drawer**: Forward+ or Deferred+ renderers only, compute-capable APIs except
  OpenGL ES and visionOS, Enlighten realtime GI off; set Graphics > Shader Stripping >
  BatchRendererGroup Variants to Keep All, SRP Batcher on, GPU Resident Drawer to Instanced
  Drawing. Objects with MaterialPropertyBlocks, non-default sorting, an Animator or Animation in
  their hierarchy, `OnBecameVisible`/`OnBecameInvisible`/`OnWillRenderObject` or more than 128
  materials are drawn the old way. Build times grow because of BRG variants. GPU instancing per
  material helps outside the SRP Batcher path. Static batching for static geometry.
- **Unreal**: Instanced Static Mesh (and hierarchical instancing for foliage) for repeated
  meshes; Nanite for dense static geometry, which also removes per-mesh LOD work.
- **O3DE**: (unverified) check the Atom renderer's instancing options for the version in use.
- **CRYENGINE**: `r_DisplayInfo 1` shows instanced draw calls; merged meshes for vegetation
  (`e_MergedMeshesDebug 1|2` to inspect them).

## Culling (`cpu_render`, `gpu`)

Signs: many objects drawn that are behind walls or off screen; `stat initviews` (Unreal)
shows poor culling.

- **Frustum culling** is automatic in every engine; make it effective by splitting huge meshes
  into chunks so off-screen parts are skipped (common practice).
- **Godot**: enable `rendering/occlusion_culling/use_occlusion_culling`, add
  `OccluderInstance3D` nodes and bake them; tune `bake_simplification_distance`. Set
  `ignore_occlusion_culling` on objects that must always draw. Use
  `visibility_range_begin`/`visibility_range_end` on `GeometryInstance3D` to stop drawing small
  props at distance.
- **Unity**: baked occlusion culling (Occluder Static and Occludee Static flags, Window >
  Rendering > Occlusion Culling > Bake) is deprecated; projects created in 6.7 or later hide it.
  GPU occlusion culling (URP: enable the GPU Resident Drawer, then GPU Occlusion on the
  renderer) is the remaining built-in occlusion path. Camera far clip and
  per-layer cull distances (`Camera.layerCullDistances`) cut distant small objects.
- **Unreal**: hardware occlusion queries are on by default (unverified for every platform);
  precomputed visibility volumes for static scenes on weak hardware (unverified in UE 5.x);
  cull distance volumes for small props.
- **CRYENGINE**: vis areas and portals for interiors (unverified names for 5.7).

## LOD and HLOD (`gpu`, `cpu_render`)

Signs: high primitive count; distant objects with full detail.

- **Godot**: automatic mesh LOD is generated on import;
  `rendering/mesh_lod/lod_change/threshold_pixels` sets how aggressive it is; `lod_bias` per
  `GeometryInstance3D`. Visibility ranges with `visibility_range_fade_mode` give manual LOD
  swaps and impostors.
- **Unity**: LOD Group per object with 2–4 levels and a culled level (common practice); the GPU
  Resident Drawer does not support animated LOD cross-fade.
- **Unreal**: Static Mesh LODs (auto-generated or imported); Nanite meshes use no LODs. Nanite
  supports Opaque and Masked materials only, not Translucent; not forward rendering, MSAA,
  stereo VR, lighting channels or distance culling; it needs D3D12 SM6-class hardware. World
  Partition HLOD layers merge distant actors (layer types and builder (unverified)).
- **Asset side**: missing or poor LOD meshes → `blender-to-engine`.

## Overdraw and transparency (`gpu`)

Signs: GPU time drops a lot at lower resolution; particles or foliage fill the screen.

- Fewer and smaller transparent layers; cut alpha cards tighter to the visible shape so fewer
  empty pixels blend (common practice).
- Separate the small transparent part of a mesh into its own surface (Godot docs).
- Opaque or alpha-tested (masked) instead of alpha-blended where the look allows. **visible**
- Lower particle count first; if GPU time stays, lower each particle's screen size: that tests
  fill rate against count (upstream `performance-optimization`).
- Inspect: Godot Visual Profiler transparent pass; Unity Frame Debugger; Unreal shader
  complexity and quad overdraw view modes (unverified names in 5.x); CRYENGINE
  `r_MeasureOverdraw 1`, `r_ParticlesDebug 2`.

## Shadows (`gpu`, `cpu_render`)

- **Shadow distance first**: shorter max distance for the sun (Godot
  `DirectionalLight3D.directional_shadow_max_distance`; Unity URP asset Max Distance; Unreal
  cascade distance) usually saves most for least visible loss (common practice). **visible**
- **Cascades**: fewer cascades on weak hardware (Godot `directional_shadow_mode`; Unity URP
  Cascade Count). **visible**
- **Resolution**: smaller shadow atlas or map (Godot
  `rendering/lights_and_shadows/directional_shadow/size` and `.mobile`). **visible**
- Turn off shadow casting on small props and on lights the player cannot tell apart
  (Godot `cast_shadow`; per-light shadows off). CRYENGINE `r_DisplayInfo` ShadowGen counts
  shadow draw calls.
- Bake shadows of static lights into lightmaps where the engine and scope allow.

## Lighting and global illumination (`gpu`)

- **Baked** lighting (lightmaps, light probes) costs memory and bake time, little GPU at run
  time; best for weak targets and static worlds (common practice).
- **Realtime GI** costs GPU every frame:
  - Unreal Lumen targets 8 ms at 30 fps (Epic scalability) and 4 ms at 60 fps (High) on
    current consoles (High excludes Switch 2) at 1080p, per Epic's Lumen performance guide. Use `stat gpu` for Lumen passes and
    profile with `r.Lumen.AsyncCompute 0`. Lower the GI scalability level on weak hardware.
  - Godot SDFGI (`Environment.sdfgi_enabled`, `sdfgi_cascades`; project settings
    `rendering/global_illumination/sdfgi/probe_ray_count`, `frames_to_converge`,
    `frames_to_update_lights`) is Forward+ only (unverified for every version); fewer cascades
    and rays cost less. VoxelGI and LightmapGI are the cheaper static options.
  - Unity: Enlighten realtime GI blocks the GPU Resident Drawer; Adaptive Probe Volumes are the
    probe path (costs (unverified)).
- Fewer realtime lights touching each pixel; limit light ranges. **visible**
- Ask the heavy-features card before turning realtime GI off: it changes the mood.

## Post-processing (`gpu`)

- Measure each effect off one at a time on the route: bloom, depth of field, motion blur,
  screen-space reflections, ambient occlusion, volumetric fog, temporal upscaling.
- Lower quality tiers before removing an effect; remove only with the person's agreement.
  **visible**
- Upscaling (render scale under 100 % plus an upscaler) trades sharpness for GPU time; the
  options live in `settings-and-options`.
- CRYENGINE `r_PostProcessEffects 2` lists active effects.

## Physics (`cpu_game`)

- **Step rate**: Godot `physics/common/physics_ticks_per_second` and
  `max_physics_steps_per_frame`; Unity Fixed Timestep; Unreal substepping. A lower rate costs
  less but feels less precise; test feel with `physics-tuning`.
- **Collision layers and masks** so bodies only test what they can hit; simpler collision
  shapes (boxes, capsules, convex) instead of concave meshes (common practice).
- **Sleeping**: let resting bodies sleep; check Godot `PHYSICS_3D_ACTIVE_OBJECTS` and
  `PHYSICS_3D_COLLISION_PAIRS` monitors.
- **Threaded physics**: Godot `physics/3d/run_on_separate_thread` (and `2d`); measure, it can
  add a frame of latency (common practice).

## Scripting hot paths (`cpu_game`)

- Sort the profiler by self time; fix the top function only.
- Do less: run AI, pathfinding and searches every Nth frame or spread over frames
  (time-slicing); cache lookups (`Camera.main`, `get_node`, `GetComponent`) once.
- No allocation in per-frame code: reuse arrays and lists, pool spawned objects (upstream
  `performance-optimization` has the patterns).
- Disable processing on idle objects (Godot `set_process(false)`; Unity disable the component;
  Unreal tick intervals or tick off).
- Event-driven instead of polling for rare checks.

## Multithreading (`cpu_game`)

- **Godot**: `WorkerThreadPool.add_task()` and `add_group_task()`, then
  `wait_for_task_completion()` or `wait_for_group_task_completion()`. Do not touch the scene
  tree from tasks; hand results back on the main thread. Pool size:
  `threading/worker_pool/max_threads`.
- **Unity**: C# Job System with the Burst compiler for data-parallel work (crowds, particles,
  procedural meshes); jobs show on worker threads in the Profiler Timeline.
- **Unreal**: the task graph and async tasks for gameplay work off the game thread; check the
  worker tracks in Unreal Insights.
- **CRYENGINE**: `profile 5` shows worker thread use.
- Threads help only when work is independent; measure, because synchronisation can cost more
  than it saves.

## Memory (`memory`)

- Texture memory is usually the largest part: compression format, max size per platform and
  mipmaps come from `textures-to-engine`.
- Unload what the level no longer needs; free pools on level exit.
- Leaks and soak tests have their own reference (memory and soak).
- Audio: stream long music and ambience instead of decompressing in memory (`audio-to-engine`).

## Settings presets

- Every visible fix becomes a preset value, not a global cut: Low and handheld presets carry
  the cheap shadows, GI and post settings; High keeps the look.
- Record each preset's values and the measured cost per setting, then hand them to
  `settings-and-options`, which owns the menu, auto-detection and the config file.
- Measure each preset on its target device with the same route and protocol.
