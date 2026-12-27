# Open sky and far distance in three.js

Contents: when · what it gives · version trap · wiring · the sun from the game's clock · with the
realistic frame · nothing from another server · loading · night, clouds · traps found.

Verified on 2026-12-27 with three.js 0.187.0 and `@takram/three-atmosphere` 0.19.1 in headless
Chromium, on WebGPU and on the WebGL 2 fallback, both on a software renderer.

## When

A realistic outdoor scene where the sky, the time of day or things kilometres away are seen.
`@takram/three-atmosphere` (MIT, marked beta by its author) computes how air scatters sunlight. Not
for interiors, stylised skies or a sky the camera hardly sees: a gradient or an HDRI costs nothing.

## What it gives

One sun direction drives four things, so they always agree:

- the sky, with sun, moon and stars (`aerialPerspective` draws it behind the scene);
- the colour and strength of the sunlight, with shadows (`AtmosphereLight`);
- the fill light from the sky, in the same light or as an environment map (`skyEnvironment`);
- the air between the camera and each surface, which pales and tints distant things.

It replaces `Sky`, `HemisphereLight`, the sun's `DirectionalLight` and `scene.fog`. Remove them, or
the scene is lit twice.

## Version trap

0.19.1 reads a field that three.js 0.185 removed, so its import stops with "Cannot read
properties of undefined (reading 'name')". It was made with three.js 0.184, which lacks functions the
realistic pipeline uses. Until a newer version fixes it, give the field back in `vite.config.js`:

```js
const structLayout = { // @takram/three-atmosphere 0.19.1 with three.js 0.185 and later
  name: 'struct-layout',
  enforce: 'pre',
  transform(code, id) {
    const end = 'return nodeProxyConstructor( struct, structType );';
    if (!/three[\\/]build[\\/]three\.(tsl|webgpu)/.test(id) || !code.includes(end)) return null;
    return { code: code.replace(end, `struct.layout = structType.layout = structType; ${end}`), map: null };
  },
};
// plugins: [..., structLayout]
// optimizeDeps: { exclude: ['three', '@takram/three-atmosphere', '@takram/three-geospatial'] }
```

Install with `npm install @takram/three-atmosphere@0.19.1 @takram/three-geospatial@0.9.1`, pinned.
Try first without the plugin: a later version may not need it.

## Wiring

```js
import * as THREE from 'three/webgpu';
import { context } from 'three/tsl';
import { AtmosphereContext, AtmosphereLight, AtmosphereLightNode, StarsNode, aerialPerspective }
  from '@takram/three-atmosphere/webgpu';
import { Ellipsoid, Geodetic } from '@takram/three-geospatial';

await renderer.init();
const air = new AtmosphereContext();
air.camera = camera;
renderer.contextNode = context({ ...renderer.contextNode.value, getAtmosphere: () => air });
// the scene stands on the planet: x north, y up, z east
Ellipsoid.WGS84.getNorthUpEastFrame(
  new Geodetic(0, latitude, 0).toECEF(), air.matrixWorldToECEF.value);

renderer.library.addLight(AtmosphereLightNode, AtmosphereLight); // before the light is used
const sun = new AtmosphereLight(distance); // distance: as far as the shadow camera needs
sun.castShadow = true;
scene.add(sun, sun.target);
```

One unit is one metre, and the scene's origin is at sea level. Set the shadow camera as for any
`DirectionalLight`; large levels need cascades ([realistic rendering](realistic-rendering.md)).

## The sun from the game's clock

The library's own functions take a date and a place. A game that sets its own time gives the
direction instead, in scene axes, and moves it when the clock moves:

```js
air.sunDirectionECEF.value.copy(towardsSun).transformDirection(air.matrixWorldToECEF.value);
```

Give `air.moonDirectionECEF` a direction too: at zero, its first value, the moon has none. Below
about 10 degrees every degree of sun height changes the whole picture; higher up little changes.

## With the realistic frame

`createRealisticPipeline` takes the air as a step between the lit scene and the anti-aliasing:

```js
air: (image, depth) => aerialPerspective(image, depth).rgb.mul(exposure).min(ceiling),
```

- `exposure` brings the library's physical brightness to the frame's: 10 gave a readable day and
  sunset in the check. Adapt it slowly when the sun moves, as an eye does.
- `ceiling` stops the sun's disc from flooding the bloom: without it the picture went white. 4 kept
  a glow around the sun.
- Leave the pipeline's `fog` for shafts and mist near the camera; the far haze comes from the air.

Without that pipeline: `pass(scene, camera, { samples: 0 })`, `aerialPerspective(colour, depth)`,
`vec4(result.rgb, 1)`, then `renderOutput`. The alpha of 1 is needed: the sky keeps the empty
background's, and the page shows through.

## Nothing from another server

The library downloads two files from GitHub while the game runs: a list of stars and a noise
texture. A finished game must not (offline play, privacy, a link that dies). Before the first frame:

```js
const noise = URL.createObjectURL(new Blob([
  Uint8Array.from({ length: 128 * 128 * 64 }, () => Math.random() * 256)]));
THREE.DefaultLoadingManager.setURLModifier((url) => url.endsWith('/stbn.bin') ? noise
  : url.endsWith('/stars.bin') ? starsUrl : url); // starsUrl: the game's own copy
```

Copy `stars.bin` from the package's `assets/`. Plain noise in place of the library's was enough
under temporal anti-aliasing. Without anti-aliasing over time set `air.raymarchScattering = false`.

## Loading

The first frames compute tables on the graphics card, in four steps. Until the last one the sky is
black and shadows have no fill: keep the loading screen up, and keep rendering, or they never start.

```js
let steps = 0;
air.lutNode.addEventListener('update', () => { if (++steps === 4) skyReady(); });
```

It took 6 to 15 s on a software renderer. A graphics card is far quicker, but it was not measured:
time it (`gpu-profiling`), and make captures wait for it.

## Night, clouds

- With the sun well below the horizon the scene is black, as in nature. A playable night needs the
  game's own moonlight and a higher exposure.
- Clouds: `@takram/three-clouds` works only with `WebGLRenderer`, so not with this. Use the game's
  own cloud layer, lit by the same sun direction.

## Traps found

- Shader error "'AtmosphereParameters' : syntax error" on the WebGL 2 fallback, and a black sky →
  the stars do not build there → `showStars = false` on the `skyNode` of the `aerialPerspective`
  node when `renderer.backend.isWebGPUBackend` is not true.
- `skyEnvironment()` as `scene.environmentNode` with the light's own fill → twice the fill →
  `sun.indirect.value = false`.
- A warning that `addLight` is deprecated comes from three.js 0.187 and does no harm.
