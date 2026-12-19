# Foliage recipes

Contents: engine scatter tools, wind shader, impostors, interaction, overdraw.

## Engine scatter tools

| Engine | Tools |
|---|---|
| Unreal | Foliage Mode (paint, Hierarchical Instanced Static Meshes, cull distances per type); Procedural Foliage Spawner; PCG framework graphs (sample the landscape, filter by layer weights and slope, Poisson spacing, spawn instances), partitioned with World Partition |
| Unity | Terrain details (grass textures or detail meshes, GPU instancing on the detail prototype) and Terrain trees (LOD Group prefabs, billboard distance); for more control, `Graphics.RenderMeshInstanced` or `RenderMeshIndirect` from a compute-filled buffer |
| Godot | `MultiMeshInstance3D` with a script or the Populate tool; Terrain3D's instancer paints meshes per region; visibility ranges (`visibility_range_begin/end`) for LOD and fade |
| three.js | `InstancedMesh` per mesh and LOD, chunked by cells with frustum culling per chunk; `BatchedMesh` for mixed geometries |

## Wind (vertex shader)

```text
wind_dir, wind_strength, time are global uniforms
phase = dot(instance_position.xz, vec2(0.13, 0.07))       # per-instance offset
trunk = sin(time * 0.8 + phase) * wind_strength * height_weight   # height_weight = (y / height)^2
branch = sin(time * 2.1 + phase * 3.0) * vertex_color.r * 0.3
leaf = sin(time * 7.0 + dot(position, vec3(1.7))) * vertex_color.g * 0.05
position.xz += wind_dir * (trunk + branch) ; position += normal * leaf
```

Paint vertex colours in the modelling tool: red for branch weight, green for leaf flutter,
blue for phase variation (common practice from the Crysis approach).

## Impostors

- Octahedral impostors: render the tree from many directions on a hemisphere into an atlas
  (albedo, normal, depth); at runtime pick and blend the three nearest views. Holds up
  from any angle; best for trees seen from above.
- Billboards: one or a few views; cheap; fine for flat ground views.
- Bake with the same lighting model as the meshes; dither or cross-fade at the switch.

## Interaction

- Sphere list: the player and a few NPCs as spheres in a uniform array; vertices bend away by
  distance.
- Render target: a top-down texture around the player where movers draw; grass reads it and
  recovers over time.

## Overdraw

- Cut cards to the opaque shape (more vertices, far fewer transparent pixels).
- Use the GPU overdraw view; a field of grass should not exceed about 4 to 6 layers of overdraw
  at eye level (common practice).
- Phones: avoid alpha test where possible (it disables early depth on some tile-based GPUs);
  use modelled blades or depth pre-pass.
