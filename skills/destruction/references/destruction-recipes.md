# Destruction recipes

Contents: fracturing in Blender, engine paths, chunk pool, structural support.

## Fracturing in Blender

1. Install Cell Fracture: from Blender 4.2 it is an extension on extensions.blender.org;
   older versions bundle it as an add-on.
2. Source: own particles or a grease pencil stroke to concentrate pieces near the impact side;
   Source Limit sets the piece count.
3. Turn on Interior: Material Index to give inside faces their own material slot.
4. Apply, check each piece is closed (Mesh Analysis, non-manifold), name pieces
   `<object>_chunk_##`, export with the intact mesh as a separate object.
5. Collision: convex hulls per chunk, simplified to 8 to 32 vertices.

## Engine paths

| Engine | Path |
|---|---|
| Unreal | Chaos Destruction: Fracture Mode creates a Geometry Collection (Voronoi, cluster, slice, plane cuts); Damage Thresholds per cluster level; Anchor Field for fixed bases; Chaos Caching for scripted set pieces; Remove On Sleep and Max Debris for cleanup |
| Unity | No built-in fracture: pre-fractured prefab of chunks with Rigidbody and MeshCollider (convex); swap on break; pool chunks; Rigidbody sleep threshold in Physics settings |
| Godot | Pre-fractured scene of `RigidBody3D` chunks; swap on break; `can_sleep` on; free or pool after the lifetime; Jolt (default 3D engine for new projects since 4.6) handles many bodies better than the old engine |
| Web | Pre-fractured glTF chunks; Rapier or cannon-es bodies; instanced meshes for small debris |

## Chunk pool

```text
on break(object, impulse, point):
  hide(object.intact); disable(object.collider)
  for chunk in object.chunks:
    body = pool.take() or pool.evict_oldest()
    body.setup(chunk.mesh, chunk.hull, object.transform * chunk.offset)
    body.apply_impulse(impulse * falloff(distance(point, chunk.center)))
    body.collides = chunk.size > 0.2 m
    body.expire_at = now + lifetime
each frame: expired bodies fade or sink 0.5 m, then return to the pool
```

## Structural support

- Build a graph of chunks touching each other and anchors (ground, steel frame).
- After a break, flood-fill from anchors; chunks not reached become dynamic and fall.
- Run it on break events only, never every frame.
