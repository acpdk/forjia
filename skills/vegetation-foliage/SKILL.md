---
name: vegetation-foliage
description: >
  Scatters and renders vegetation: density rules from terrain masks, instancing (HISM, GPU
  instancing, MultiMesh), grass on the GPU, LOD rings and cull distances, impostors for trees,
  wind in the vertex shader, alpha-test cost and overdraw, shadows per layer, and interaction
  (bending, trampling), in Unreal Foliage and PCG, Unity terrain details and trees, Godot
  MultiMesh and Terrain3D, and three.js. A script estimates visible instances and triangles
  per layer against a budget. Use for grass, forests, bushes, "grass kills the frame rate",
  "trees pop in". Not for the terrain itself (use terrain-systems) or LOD of other meshes
  (use lod-hlod).
---

# Vegetation and foliage

Delivers dense, living vegetation inside the frame budget: a layer table in
`docs/foliage.json` checked by `scripts/foliage_budget.py`, scatter rules driven by terrain
masks, LOD rings and impostors, wind, and captures from eye level and from the worst view.

## When to use

- Outdoor scenes with grass, flowers, bushes, trees, rocks and debris scattered over terrain.
- "Grass kills the frame rate", "trees pop in", "the forest looks fake", "foliage doesn't
  move", "the field looks empty in the distance".

**Not this skill:** the ground and its material layers (`terrain-systems`); LOD chains and HLOD
of buildings and props (`lod-hlod`); world streaming (`open-world-streaming`); shader code in
depth (`shader-programming` and the engine shader skills); hand-placed level dressing
(`level-design`).

## Inputs

1. `docs/terrain.json` and the terrain masks (slope, height, flow) from `terrain-systems`.
2. The art style profile (`art-style-profiles`): realistic, painted, low poly or toon
   foliage changes card shapes and wind.
3. `docs/performance.md` and `docs/platform.json`: frame, triangle and draw budgets per device.
4. `.forjia/decisions.json`. Choose densities, LOD distances and techniques yourself and say
   what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and let a reviewer agent judge the captures
of step 8.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Phones can't afford the full grass: what gives? | Shorter grass distance with a ground colour that fades it out / Sparser grass everywhere / Grass only on paths and play spaces | At step 2, when a mobile profile fails the budget |

## Workflow

1. **Write `docs/foliage.json`** from `assets/foliage.json`: per layer density per m², max
   draw distance, LOD rings with triangles, shadows on or off; camera field of view and the
   budgets per device.
2. **Check**: `python scripts/foliage_budget.py docs/foliage.json --device pc` and for every
   device in the brief. Reduce density, distances or triangles until it passes.
3. **Scatter rules**: place by terrain masks (no grass on rock slopes, reeds by water, trees
   avoid paths); Poisson-disk spacing for trees; clusters with falloff for flowers; keep the
   rules in the engine's procedural tool so the terrain can change.
4. **Instancing**: one instanced batch per mesh and material (Unreal HISM via Foliage or PCG,
   Unity terrain details and trees with GPU instancing, Godot `MultiMeshInstance3D`,
   three.js `InstancedMesh`); chunk instances by world cells for culling.
5. **LOD and impostors**: 2 or 3 mesh LODs for trees, then octahedral or billboard impostors;
   grass fades by density before its max distance (no hard edge).
6. **Materials**: alpha-tested cards with tight geometry around the opaque part to cut
   overdraw; on mobile prefer modelled blades or fewer cards; two-sided lighting or
   subsurface for leaves; ground colour matched to the terrain at the grass's fade distance.
7. **Wind and interaction**: vertex shader wind (a global wind direction, per-instance phase,
   trunk sway, branch and leaf flutter weighted by vertex colour); bending near the player
   from a small render target or a sphere list.
8. **Captures** at eye level in the densest field, a forest edge at distance and the worst
   view on the weakest device with GPU timings (`gpu-profiling`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Grass draw distance | 40 to 80 m on PC, 20 to 40 m on phones | Common practice |
| Grass density | 5 to 30 clumps per m² near the camera | Common practice |
| Tree LODs | 3 mesh LODs, impostor beyond 100 to 300 m | Common practice |
| Shadows | Trees cast; grass and small plants do not | Common practice |
| Wind | Global direction and strength, per-instance phase | Common practice; Sousa, "Vegetation Procedural Animation and Shading in Crysis", GPU Gems 3 |
| Tree spacing | Poisson-disk with a minimum distance per species | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine foliage paint with one grass and one tree, short distances. |
| indie | Checked layers, mask-driven scatter, LOD and impostors, wind. |
| aa | Procedural scatter tools (PCG, Terrain3D), interaction, seasonal variants, per-device density presets. |
| aaa | GPU-driven grass, world-scale scatter streamed with cells, nanite or virtualised geometry where the engine supports it, ecosystem rules. |

## Review gate

- **Budget** (always): `python scripts/foliage_budget.py docs/foliage.json --device DEVICE
  --json` exits 0 for each device in the brief.
- **Captures** (always): step 8 captures show no visible grass edge and no tree pop at the
  impostor switch; judged by a reviewer agent or the person.
- **GPU** (indie and up): `gpu-profiling`'s check on the worst view holds the budget.

## Gotchas

- Grass kills the frame rate → overdraw from large alpha cards and too many instances → tighter
  card geometry, density falloff, shorter distance.
- Hard line where grass ends → density cut at max distance → fade density and blend to the
  terrain colour.
- Trees pop at the impostor switch → impostor lit or coloured differently → bake impostors with
  the same lighting model, cross-fade or dither between them.
- Foliage shimmers in the distance → alpha-tested mips lose coverage → alpha-to-coverage or
  mip coverage preservation.
- Every plant moves in sync → wind without per-instance phase → phase from the instance
  position.
- Shadows cost more than the plants → every layer casts → shadows on trees only, lower
  shadow distance for foliage.

## Explain to the user

"The world now has grass, plants and forests spread by rules (no grass on cliffs, reeds by
the water) and drawn in big batches. Near plants are detailed, far ones become simple
flat versions, and a script checked how many plants and triangles are on screen against each
device's budget."

## Resources

- `assets/foliage.json`: example layer table with budgets for PC and phones.
- `scripts/foliage_budget.py`: visible instances and triangles per layer and LOD ring; run after
  changing a layer or budget.
- `references/foliage-recipes.md`: read when setting up scatter in Unreal, Unity, Godot or
  three.js, writing wind, or baking impostors.

## Related skills

- `terrain-systems`: masks the scatter reads.
- `lod-hlod`: LOD chains and impostors for other meshes.
- `open-world-streaming`: foliage cells streamed with the world.
- `gpu-profiling`, `performance-budgets`: measuring cost.
- `art-style-profiles`: foliage look per style family.
- `decision-cards`: how every question here is asked.

## Sources

- Tiago Sousa, "Vegetation Procedural Animation and Shading in Crysis", *GPU Gems 3*, ch. 16,
  2007.
- Unreal Engine documentation, "Foliage Mode", "Procedural Content Generation Framework" and
  "Hierarchical Instanced Static Mesh".
- Unity manual, "Grass and other details" and "Trees" on terrains.
- Godot documentation, "Using MultiMeshInstance3D".
- Densities and distances are common practice.
- Last verified: 2026-12-19. `foliage_budget.py` is tested on fixtures.
