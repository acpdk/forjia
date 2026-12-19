# Crowd recipes

Contents: spatial hash, boids, RVO and ORCA, formations, engine crowd systems, rendering.

## Spatial hash

```text
cell = floor(position / cell_size)          # cell_size = neighbour radius
key = hash(cell.x, cell.y)                   # or index into a fixed grid
rebuild each tick: counting sort agents by cell into one array plus cell start offsets
query: the 3 x 3 cells around the agent, keep the k nearest within the radius
```

A counting sort into flat arrays beats per-cell lists: no allocation, cache friendly.

## Boids (Reynolds)

```text
separation = sum((self - n) / |self - n|^2) over close neighbours
alignment  = average(n.velocity) - self.velocity
cohesion   = average(n.position) - self.position
steer = ws*separation + wa*alignment + wc*cohesion + wg*toward_goal
velocity = clamp_length(velocity + steer * dt, max_speed)
```

Start with ws 1.5, wa 1.0, wc 1.0 and tune (common practice).

## RVO and ORCA

- Each agent picks a velocity closest to its preferred velocity (toward the next path point)
  outside the velocity obstacles of its neighbours within a time horizon; ORCA builds half-plane
  constraints and solves a small linear program per agent.
- Parameters: neighbour distance, max neighbours, time horizon (agents), time horizon
  (obstacles), radius, max speed.
- Libraries: RVO2 (C++, Apache-2.0), and engine integrations below.

## Formations

- Slots: offsets from the leader in the leader's facing frame (line, column, wedge, box).
- Each unit's goal = leader position + rotated offset; units out of position speed up by
  up to 20 %; the leader slows when the formation stretches.
- Assign slots by minimal total distance when a formation forms (greedy is fine for under 50).

## Engine crowd systems

| Engine | System |
|---|---|
| Godot | `NavigationAgent3D`/`2D` with `avoidance_enabled` (RVO in the NavigationServer); `MultiMeshInstance3D` for drawing many agents |
| Unreal | MassEntity with Mass AI and Mass Crowd plugins (movement, avoidance, LOD, ZoneGraph lanes); Detour Crowd via `DetourCrowdAIController`; instanced static meshes or vertex animation for far crowds |
| Unity | Entities with jobs and Burst for movement; Entities Graphics for instanced drawing; NavMesh agents only for small counts |
| Web | Flat typed arrays, spatial hash, `InstancedMesh` in three.js |

## Rendering crowds

- Near: skinned meshes with animation LOD (lower update rate with distance).
- Middle: vertex animation textures (animation baked into a texture, played in the vertex
  shader) with instancing.
- Far: impostors or billboards.
- Vary colour and scale per instance; offset animation time per instance.
