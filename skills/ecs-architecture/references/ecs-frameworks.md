# ECS frameworks

Contents: storage models, Unity Entities, flecs, EnTT, Godot, web, migration path.

## Storage models

| Model | How | Good at | Weak at |
|---|---|---|---|
| Archetype (chunks) | Entities with the same component set share tables; components in columns | Fast iteration over many components | Adding or removing components moves the entity |
| Sparse set | One packed array per component plus a sparse index | Fast add and remove, simple | Joining several components needs lookups (groups help) |
| Arrays of structs, no framework | One array per entity type | Simplest; great for one hot type (bullets) | No generic queries |

## Unity Entities

- Authoring GameObjects in subscenes are baked into entities (`Baker<T>`); runtime data is
  `IComponentData` structs.
- Systems: `ISystem` with Burst-compiled `OnUpdate`, `SystemAPI.Query<RefRW<T>, RefRO<U>>()`,
  `IJobEntity` for parallel work; groups and `[UpdateAfter]`/`[UpdateBefore]` for order.
- Structural changes through `EntityCommandBuffer` from an `EntityCommandBufferSystem`.
- Rendering through Entities Graphics; physics through Unity Physics; networking through
  Netcode for Entities.
- From Unity 6.4 the Entities, Collections, Mathematics and Entities Graphics packages ship as
  core packages with the editor (Unity's December 2025 status post); check the editor version
  in `game.yaml`.

## flecs (C and C++)

- Archetype storage, queries with terms (`with`, `without`, optional), systems in pipeline
  phases (`OnLoad`, `PostLoad`, `PreUpdate`, `OnUpdate`, `OnValidate`, `PostUpdate`,
  `PreStore`, `OnStore`), relationships (`ChildOf`, custom pairs), observers for events,
  deferred mode for structural changes, multithreaded systems, REST explorer for debugging.

## EnTT (C++)

- Sparse-set registry: `registry.create()`, `emplace<T>`, `view<A, B>()` for iteration,
  groups for packed joins, signals on construct and destroy, no built-in scheduler (order
  systems yourself).

## Godot

- No ECS in the engine. For heavy counts: keep data in `PackedFloat32Array` or typed arrays,
  update in one loop, and drive the engine through servers (`RenderingServer` instances,
  `PhysicsServer3D` bodies, `MultiMesh` for drawing) instead of a node per entity.
- For more, a GDExtension wrapping flecs or EnTT, with nodes only for presentation.

## Web

- Typed arrays per component (`Float32Array` for positions), an index per entity; bitECS-style
  libraries follow this pattern; `InstancedMesh` for drawing.

## Migration path

1. Profile; pick the hottest system with the most entities.
2. Move its data to components and its loop to a system; keep everything else as objects.
3. Benchmark; continue only where it pays.
