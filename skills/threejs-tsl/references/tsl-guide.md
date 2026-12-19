# TSL guide

Contents: GLSL to TSL table · material slots · uniforms and varyings · control flow ·
compute · post-processing · debugging.

Verified against three.js 0.187.0 (`three/webgpu`, `three/tsl`).

## GLSL to TSL

| GLSL | TSL |
|---|---|
| `uniform float speed;` | `const speed = uniform(1.0);` then `speed.value = 2.0` from game code |
| `vec3(1.0, 0.5, 0.0)` | `vec3(1, 0.5, 0)` |
| `a + b`, `a * b` | `a.add(b)`, `a.mul(b)` (JS operators do not work on nodes) |
| `mix(a, b, t)`, `step(e, x)`, `smoothstep(a, b, x)` | `mix(a, b, t)`, `step(e, x)`, `smoothstep(a, b, x)` |
| `clamp(x, 0.0, 1.0)` | `x.clamp(0, 1)` or `clamp(x, 0, 1)`; `saturate(x)` |
| `texture(tex, uv)` | `texture(tex, uv)` |
| `vUv` (built-in uv) | `uv()` |
| `gl_FragCoord.xy / resolution` | `screenUV` |
| world position, normal | `positionWorld`, `normalWorld` |
| local position before skinning | `positionGeometry`; `positionLocal` after skinning and morphs |
| `time` uniform | `time` node (seconds) |
| `if (x > 0.5) { ... }` | `If(x.greaterThan(0.5), () => { ... })` |
| `x > 0.5 ? a : b` | `select(x.greaterThan(0.5), a, b)` |
| `for (int i = 0; i < 8; i++)` | `Loop(8, ({ i }) => { ... })` |
| `discard;` | `Discard()` inside `Fn`, or `alphaTest` on the material |
| `varying vec3 v;` | `varying(node, 'name')` or `vertexStage(node)` |
| `#include` of a GLSL helper | A shared `Fn` exported from a module |
| raw WGSL helper | `wgslFn('fn f(x: f32) -> f32 { ... }')` |

## Material slots

| Slot | Replaces |
|---|---|
| `colorNode` | Base colour before lighting |
| `normalNode` | The shading normal (normal maps, procedural bumps) |
| `positionNode` | Vertex position in local space (waves, wind, instancing from buffers) |
| `opacityNode`, `alphaTestNode` | Alpha and cutout |
| `emissiveNode` | Added emission |
| `roughnessNode`, `metalnessNode` | PBR inputs on standard and physical node materials |
| `fragmentNode` | The whole fragment output, lighting included |
| `vertexNode` | The whole clip-space output |

## Uniforms and varyings

```js
import { uniform, color, mix, positionLocal, sin, time, vec3, vertexStage } from 'three/tsl';

export const sway = uniform(0.2);          // change sway.value from game code each frame
export function swayNodes(material) {
  const bend = sin(time.mul(2).add(positionLocal.x)).mul(sway).mul(positionLocal.y);
  material.positionNode = positionLocal.add(vec3(bend, 0, 0));
  const height = vertexStage(positionLocal.y);   // computed per vertex, interpolated
  material.colorNode = mix(color(0x2f5d2a), color(0x9bc45a), height.clamp(0, 1));
}
```

Every TSL function used must be imported from `three/tsl`; a missing import fails at load,
not at shader build.

## Control flow inside Fn

```js
// lightDir: a uniform(vec3(...)); baseColor: a color() node.
const banded = Fn(([ndl]) => {
  const out = float(0.45).toVar();      // toVar makes a mutable shader variable
  If(ndl.greaterThan(0.6), () => { out.assign(1); })
    .ElseIf(ndl.greaterThan(0.15), () => { out.assign(0.72); });
  return out;
});
material.colorNode = baseColor.mul(banded(dot(normalWorld, lightDir).clamp(0, 1)));
```

A JavaScript `if` inside `Fn` runs once while the graph is built; use it only to choose which
nodes to build (a quality preset), never for per-pixel decisions.

## Compute

See `compute-shaders`' reference for the full particle example. The pattern:

1. `const buf = instancedArray(count, 'vec4')` (types: `float`, `vec2`, `vec3`, `vec4`,
   `uint`, `int`).
2. `const job = Fn(() => { const item = buf.element(instanceIndex); ... })().compute(count, [64])`.
3. After `await renderer.init()`: `renderer.compute(job)` each frame.
4. Draw: `material.positionNode = buf.toAttribute()` on an instanced mesh or sprite, or
   `buf.element(instanceIndex)` inside a node.
5. Read back only for tests or rare game logic: `await renderer.getArrayBufferAsync(buf.value)`.

## Post-processing

```js
import * as THREE from 'three/webgpu';
import { pass } from 'three/tsl';

const pipeline = new THREE.RenderPipeline(renderer);
const scenePass = pass(scene, camera);
const sceneColor = scenePass.getTextureNode('output');
pipeline.outputNode = sceneColor;           // chain effect nodes from the addons here
renderer.setAnimationLoop(() => pipeline.render());
```

Effect nodes (bloom, outline, depth of field, FXAA, SMAA, film) live under
`three/addons/tsl/display/`. Use `mrt()` on the scene pass to write normals or emissive into
extra targets for edge detection or selective bloom.

## Debugging

- Node build errors appear in the browser console with the generated WGSL or GLSL; read the
  first error.
- Force the fallback with `new THREE.WebGPURenderer({ forceWebGL: true })` to compare
  backends.
- `renderer.backend.isWebGPUBackend` tells which backend runs.
- GPU timing: enable `trackTimestamp: true` on the renderer where the backend supports
  timestamp queries, then read `renderer.info` (`gpu-profiling`).
