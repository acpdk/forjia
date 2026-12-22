# Placing the layout in each engine

Contents: the file · axes · engines · three.js loader · wear · cost · exporting back.

## The file

`dress_place.py place` writes `placed`: a list of `{id, group, model, variant, tier, pos, yaw, size,
on?, wall?}`. `pos` is the centre of the base in metres, Y up; `yaw` is in degrees around Y; the
front of a model looks along +Z. Models need their origin at the centre of the base
(`asset-conventions`). Drop each thing without `on` or `wall` to the surface under it with a ray
downwards, and move the things stacked on it by the same height.

## Axes

| Engine | Position | Turn |
|---|---|---|
| three.js, Godot | `x, y, z` | `yaw` around Y |
| Unity (left-handed) | `x, y, -z` | `180 - yaw` around Y for a model whose front is +Z after import; test with one asymmetric model |
| Unreal (left-handed, Z up, cm) | `x * 100, z * 100, y * 100` | `90 - yaw` around Z for a model whose front is +X; test with one asymmetric model |

## Engines

| Engine | Build | Repeated things | Wear on surfaces |
|---|---|---|---|
| Godot | An editor script or the level's scene builder adds one scene per model under a `Dressing` node | `MultiMeshInstance3D` above some tens of equal meshes | `Decal` node on Forward+ and Mobile; on Compatibility a thin quad with alpha just above the surface |
| Unity | An editor script instantiates prefabs under one parent per group, marked static | GPU Resident Drawer or static batching | URP: Decal Renderer Feature; `Screen Space` on tile-based phones, `DBuffer` does not run on OpenGL |
| Unreal | A Python editor script spawns Static Mesh Actors | Packed Level Actor per finished group: it turns its meshes into instances | Decal Actor |
| three.js | The loader below | `InstancedMesh` per model and variant | A quad with `polygonOffset`, or `DecalGeometry` on curved shapes |
| O3DE, CryEngine | Prefab per group, from the engine's Python | the engine's instancing | the engine's decal component |

## three.js loader

```js
export function dress(scene, placed, models, groundAt) {
  const byId = new Map(placed.map((p) => [p.id, p]));
  const root = (p) => (p.on ? root(byId.get(p.on)) : p);
  for (const p of placed) {
    const base = root(p); // a stack follows the ground under its lowest thing
    const thing = models[p.model][p.variant].clone();
    const lift = p.wall ? 0 : groundAt(base.pos[0], base.pos[2]);
    thing.position.set(p.pos[0], p.pos[1] + lift, p.pos[2]);
    thing.rotation.y = THREE.MathUtils.degToRad(p.yaw);
    thing.name = p.id;
    scene.add(thing);
  }
}
```

On ground made by a height function `groundAt` is that function; a large thing takes the lowest
height under its corners, with a plinth or posts that reach down. With no `.glb` for a prop, a
function of the style kit (`art-style-profiles`, `world-kit.js`) that adds its shapes to one merged
mesh is as good as a model: `models[p.model](kit, matrix, p.variant)`.

Use `InstancedMesh` when a model and variant appears more than about ten times (common practice).

## Wear

- Inside the material when it follows the object's shape (edges, handles): `texture-painting`.
- A decal when it follows the place (a leak down a wall, tyre lines, soot over a lamp).
- Keep a decal within 1 to 5 mm of the surface and give it the roughness of what it is: water is
  smooth, moss is rough.

## Cost

- Things under 0.1 m stop drawing at a distance (visibility range, LOD) and cast no shadow.
- Colliders: a box or none. Nothing on small things.
- Merge or instance per material; check draw calls against `performance-budgets`.

## Exporting back

After moving things by hand, write the same list from the engine: id, model, variant, tier, size,
`pos` and `yaw` turned back to the axes above. On terrain set `"grounded": true` on what the ray
found resting. Then run `check`.

## Sources

- Unity decals: https://docs.unity.com/en-us/engine/6000.7/manual/visual-effects/decals/renderer-feature-decal/reference
- Unreal level instancing: https://dev.epicgames.com/documentation/en-us/unreal-engine/level-instancing-in-unreal-engine
- Godot decals: https://docs.godotengine.org/en/4.6/tutorials/3d/using_decals.html
- Last verified: 2026-12-22. Only three.js was run; the axis rows of the other engines are derived,
  so place one asymmetric model first.
