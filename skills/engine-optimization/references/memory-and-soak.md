# Memory and soak

Contents: what to measure; the baseline rule; the unload and rotation test; the soak run;
finding a leak per engine; texture memory; reading the result.

## What to measure

- **Process memory** (what the OS charges the game), from the platform tool or the engine's
  counter. This is what crashes a console or handheld.
- **Engine-tracked memory** by category: textures, meshes, audio, scripts, physics.
- **GPU memory** where the engine reports it (Godot `RENDER_VIDEO_MEM_USED`; CRYENGINE
  `r_DisplayInfo` Vid).
- **Object counts**: nodes, actors, entities, orphan nodes. A count that only grows is a leak
  even while memory looks flat.

Log values in MB with the time and the point in the loop where they were taken.

## The baseline rule

Memory must return to its baseline after a level unload. Take the baseline at a fixed point,
for example 10 seconds after the first level finishes loading. Every later sample is taken at
the same point of the loop. Pools, caches and streaming pools fill once and then stay flat: that
is fine. A value that rises on every loop is a leak (common practice).

## The unload and rotation test

1. Start the game, load level A, wait for the baseline point, record.
2. Load level B (or the main menu), then load A again. Record at the same point.
3. Repeat the A → B → A rotation 5–10 times (common practice), or rotate through every level.
4. Plot the samples. Flat after the first one or two loops passes; a steady slope fails.
5. For each failure, compare two snapshots (after loop 1 and after the last loop) and look for
   the type whose count grows.

## The soak run

- Run the benchmark route in a loop, or an automated play loop, on the weakest device for the
  length chosen on the soak card. Include at least one unload and reload.
- Record memory at the start (first baseline) and at the end (same loop point), and frame time
  at the start and the end.
- Write the result to the `soak` section of `docs/perf-log.json`: `duration_minutes`,
  `memory_start_mb`, `memory_end_mb`, `allowed_growth_pct`. The checker fails when growth is
  above the limit.
- Frame time that rises across the run while memory is flat points to heat (see the mobile and
  handheld reference) or to work that accumulates (lists that grow, timers never removed).

## Finding a leak per engine

**Godot 4.x**

- Monitors: `MEMORY_STATIC`, `OBJECT_COUNT`, `OBJECT_NODE_COUNT`, `OBJECT_ORPHAN_NODE_COUNT`,
  `OBJECT_RESOURCE_COUNT`, `RENDER_TEXTURE_MEM_USED`.
- Orphan nodes are nodes removed from the tree but never freed: call `queue_free()` instead of
  only `remove_child()`.
- Signals connected to lambdas or long-lived objects keep the target alive; disconnect on exit.

**Unity 6**

- Memory Profiler package: take a snapshot after loop 1 and after the last loop, then compare.
  Look for growing counts of a type, textures still referenced after unload, and managed objects
  kept by static fields or event handlers.
- `ProfilerRecorder` with `"System Used Memory"` and `"GC Reserved Memory"` logs memory in
  release players for long runs.
- `Resources.UnloadUnusedAssets()` after a scene unload frees assets no longer referenced
  (unverified as needed in every loading path; measure).
- Addressables: every load needs a matching release.

**Unreal Engine 5**

- `stat memory` for subsystem memory; `-LLM` plus `stat LLM` or `stat LLMFULL` for tagged
  categories; `-LLMCSV` for a CSV over the whole soak.
- Memory Insights: launch with `-trace=memory` (memalloc, callstack, memtag) and compare two
  points of the timeline.
- `memreport` writes a memory report (unverified in current docs).
- Objects kept alive by strong references (UPROPERTY pointers, root set) survive garbage
  collection.

**O3DE**

- Engine memory tools: (unverified). Use the OS (Task Manager, `top`, platform tools) for
  process memory, and Tracy's memory view with the Tracy profiler gem (unverified for O3DE
  builds).

**CRYENGINE**

- `MemInfo 1` per module, `MemStats 2000` with sub-modules, `r_DisplayInfo 1|2` (Mem, Peak, Vid,
  texture pool), `SaveLevelStats` for an XML list of loaded assets per level.
- Statoscope file logging over the soak gives memory over time.

## Texture memory

- The usual largest category. Check the engine's texture memory counter against the
  `performance-budgets` texture budget.
- Too large: lower max size per platform, use the platform's compressed formats, make sure
  mipmaps exist; all of these are set in `textures-to-engine`.
- Streaming pools (Unreal, CRYENGINE, Unity mipmap streaming) hide large textures until the
  pool thrashes: blurry textures and hitches together point to a pool that is too small for the
  content, and belong to `loading-and-streaming`.

## Reading the result

| Pattern | Likely cause | Next step |
|---|---|---|
| Rises in the first loop, then flat | caches and pools filling | pass; note it |
| Rises every loop by a similar amount | leak per load | snapshot compare after loop 1 and last |
| Rises slowly during play, not at loads | per-frame or per-event allocation kept | object counts over time |
| Jumps at one place in the route | content loaded and never freed there | asset list before and after |
| Flat memory, frame time rising | heat, or growing work lists | mobile and handheld steps; CPU profile late in the run |
