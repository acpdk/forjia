# three.js: the twelve contract operations

Contents: access levels · operation table · scene JSON · feature folders · scripts · input bindings · run and
capture · measure · test · build · logs · raw commands

Every operation runs at CLI level through `forjia engine <op> --engine threejs` (or with
`engine.name: threejs` in `game.yaml`). There is no MCP level: the browser is the editor.
Manual steps are only for installing Bun and Chromium.

## Access levels

| Level | When | How |
|---|---|---|
| MCP | Not used | — |
| CLI | Every operation | `forjia engine <op>`; it calls Bun, Vite, Vitest and Playwright from the project |
| Manual | Installing Bun or Chromium | Numbered steps, then `forjia engine project.info` |

## Operation table

| Operation | forjia | What forjia does | Verified by |
|---|---|---|---|
| project.create | `project.create --path DIR --name N --template 3d/2d --version r187` | copies the template, writes `package.json` and `src/scenes/main.json`, `bun install`, `vite build` | build has no errors |
| project.info | `project.info` | reads `package.json`, installed `three`, scenes, scripts, actions | — |
| asset.import | `asset.import --file F [--dest src/...]` | checks the file (glTF 2.0 header and JSON, image and audio signatures), copies it and any `.gltf` buffers and images | `data.asset` path exists |
| scene.create | `scene.create --name N --kind 3d/2d/ui` | writes `src/scenes/N.json` with a camera (and lights in 3D) | file exists; `run --scene N` clean |
| scene.add | `scene.add --scene N (--asset src/assets/... or --primitive box/sphere/capsule/cylinder/plane/camera/light/group) [--name] [--parent] [--position x,y,z]` | appends a node; images become sprites | node in the file; `run` clean |
| script.add | `script.add --name player (--code or --code-file) [--scene N] [--parent NODE]` | writes `src/scripts/player.js`, `bun build --no-bundle`, attaches to the node or the scene | `compiles: true`; a failed check keeps the previous file |
| input.map | `input.map --actions JSON-or-file` | merges canonical bindings into `src/input-map.json` | `project.info` lists the actions |
| run | `run [--scene N] [--seconds 5]` | `vite build --sourcemap` to `.forjia/preview`, serves it on 127.0.0.1, opens headless Chromium, waits | `ok`, frames advanced, no console errors, no failed requests |
| capture | `capture [--scene N] [--resolution 1280x720] [--out F]` | as run, waits 30 frames, screenshots the viewport | PNG exists, `blank` false |
| logs | `logs [--since 30m]` | latest `.forjia/logs/threejs-*.log` in the project | — |
| test | `test [--suite tests/x.test.js]` | `vitest run --reporter=json` | `failed` = 0, `passed` > 0 |
| build | `build [--out dist] [--platform web/windows/linux/macos/android/ios] [--configuration release]` | `vite build`, with `VITE_RELEASE=1` for a release; then Electron for desktop or Capacitor for phones ([packaging](packaging.md)) | `dist/index.html` exists; `data.artifact`, `data.bytes` |

`--platform` refuses consoles: three.js cannot ship there.

## Scene JSON

`src/scenes/NAME.json`; the runtime opens `?scene=NAME` (default `main`).

```json
{
  "name": "level-01", "kind": "3d", "background": "#1d2330", "shadows": false,
  "nodes": [
    {"name": "camera", "type": "camera", "position": [0, 3, 8], "target": [0, 0, 0], "fov": 60},
    {"name": "sky", "type": "light", "light": "ambient", "intensity": 1},
    {"name": "sun", "type": "light", "position": [5, 10, 5], "intensity": 2.5},
    {"name": "hero", "type": "asset", "asset": "src/assets/models/SK_Hero.glb",
     "position": [0, 0, 0], "rotation": [0, 90, 0], "scale": [1, 1, 1], "script": "player",
     "props": {"speed": 4}},
    {"name": "lamp", "type": "box", "parent": "hero", "color": "#f2c14e", "position": [0, 2, 0]}
  ],
  "scripts": ["level-rules"]
}
```

Rules:

- `name` is unique in the scene; `parent` names an earlier or later node, default the scene.
- `type`: `box`, `sphere`, `capsule`, `cylinder`, `plane` (1 × 1, lying flat), `camera`,
  `light`, `asset` (glTF), `sprite` (image), `group`.
- `rotation` is in degrees (XYZ order); `target` makes a camera or light look at a point.
- The first `camera` node is the active camera. In `kind: 2d` a camera is orthographic. `size` is the
  visible height in units, and the window's shape decides the width: right for a landscape game.
  `width` is the visible width, and the window's shape decides the height: right for a portrait
  game, because phones differ in height (9:16 to 9:21) and never cut its sides. With both, the whole
  area of `width` x `size` always shows and the longer side shows more: design the extra strip.
- `light` is directional unless `"light": "ambient"` (hemisphere).
- `props` is free data a script reads as `node.userData.props`.
- `scripts` at the top level run on the scene itself (level rules, spawners, UI).
- An asset path is under `src/`: any file in `src/assets/`, and models, images, HDR, OGG, MP3, WAV
  and WOFF2 fonts in the folder of a feature. The build includes only what the runtime finds there.

## Feature folders

A plan gives each task its own folder of `src/` (`src/core/`, `src/levels/level-01/`,
`src/characters/`, `src/audio/music/`). The runtime reads them like its own:

| In a feature folder | Its name | Found as |
|---|---|---|
| `src/levels/level-01/main.json`, a scene | `levels/level-01/main` | `--scene`, `?scene=`, `game.loadScene(...)` |
| `src/core/player.js`, a script | `core/player` | `"script"` of a node, `"scripts"` of a scene |
| `src/characters/SK_Hero.glb` | its path | `"asset"` of a node, `assetUrl(...)` |

`src/scenes/NAME.json` and `src/scripts/NAME.js` win over the same name elsewhere. A build holds only
the scripts that a scene names and the modules they import (`onlyNamed` in `vite.config.js`), so a
page that shows work in progress never ships; a release also leaves out the scenes in a folder called
`test`. Rules and data
that no node runs are plain modules that a script imports. In a planned game `core-loop`, then
`integration`, own what joins the features: `src/main.js`, `src/input-map.json`,
`src/scenes/main.json` and `src/scripts/`. `project.create` in `setup-project` writes them as the
template has them; its report lists only the files that task owns.

## Scripts

```js
// src/scripts/player.js
export default function player(node, game) {
  const speed = node.userData.props.speed ?? 4;
  game.state.score = 0;                      // read by run, bots and tests
  return {
    update(dt) {
      node.position.x += game.input.axis('left', 'right') * speed * dt;
      if (game.input.justPressed('jump')) game.state.jumps = (game.state.jumps ?? 0) + 1;
    },
    dispose() {},
  };
}
```

`game` holds `THREE`, `renderer`, `scene`, `camera`, `input`, `state`, `find(name)`,
`loadScene(name)`, `loader` (a `GLTFLoader`) and `mixers`. A glTF node keeps its clips in
`node.userData.animations` and its `AnimationMixer` in `node.userData.mixer`; the runtime
updates every mixer. Pure logic (scoring, rules) goes in modules without `three` imports so
Vitest can test it directly.

The function may be `async` (to load textures or physics first): the scene waits for it.

**Pixel-art sprites.** The `sprite` node smooths its image, which blurs pixel art. Import the
sheet's PNG, copy the sheet's JSON into `src/data/` and draw one quad from a script:

```js
import { assetUrl } from '../forjia/runtime.js';
import sheet from '../data/hero.json';

export default async function hero(node, game) {
  const { THREE } = game;
  const map = await new THREE.TextureLoader().loadAsync(assetUrl('src/assets/textures/SPR_Hero.png'));
  map.colorSpace = THREE.SRGBColorSpace;
  map.magFilter = map.minFilter = THREE.NearestFilter;
  map.generateMipmaps = false;
  const { width, height } = map.image;
  const { frames, fps } = sheet.clips.idle;
  const { w, h } = sheet.frames[frames[0]].frame;
  map.repeat.set(w / width, h / height);
  node.add(new THREE.Mesh(new THREE.PlaneGeometry(w, h),
    new THREE.MeshBasicMaterial({ map, transparent: true })));
  let time = 0;
  return {
    update(dt) {
      time += dt;
      const { x, y } = sheet.frames[frames[Math.floor(time * fps) % frames.length]].frame;
      map.offset.set(x / width, 1 - (y + h) / height);
    },
  };
}
```

One unit is one art pixel here. Make the camera's `size` the art's height (such as 216) so that
the window shows whole multiples of a pixel, and clone the texture for each sprite that plays
its own clip.

**A custom draw.** The runtime calls `renderer.render(scene, camera)` once per frame. For a style
kit or a post pass, keep that method in a variable, replace it, call the kept one inside, restore
it in `dispose`, and create the pass again when the window changes size.

## Input bindings

`input.map` accepts friendly names and stores canonical ids:

| Given | Stored |
|---|---|
| `space`, `enter`, `escape`, `tab`, `shift`, `ctrl`, `alt`, `left`, `right`, `up`, `down` | `key:Space`, `key:ArrowLeft`, ... |
| a letter `w` or digit `1` | `key:KeyW`, `key:Digit1` |
| a `KeyboardEvent.code` such as `KeyW`, `F5`, `NumpadEnter` | `key:KeyW` |
| `mouse:left`, `mouse:middle`, `mouse:right` | `mouse:0`, `mouse:1`, `mouse:2` |
| `joy:a` `b` `x` `y` `lb` `rb` `lt` `rt` `select` `start` `ls` `rs` `up` `down` `left` `right` | `pad:0` ... `pad:15` (standard gamepad mapping) |
| `joy:ls-left` `ls-right` `ls-up` `ls-down`, the same with `rs-` | `pad:axis0-` ... `pad:axis3+`: a stick leaning more than 0.4 that way reads as a button |

Keys use physical positions (`code`), so WASD works on AZERTY keyboards.

## Run and capture

- The runtime sets `window.__forjia = {ready, frames, scene, state, error, backend}`. The driver waits
  up to 30 s for `ready`, then for run waits `--seconds` of wall time and checks that `frames`
  grew; for capture it waits 30 frames.
- Problems: console errors, uncaught exceptions, failed requests, HTTP 4xx/5xx, a scene that
  never became ready, or a stopped loop. Each appears as an `ERROR:` line in the log.
- Chromium runs WebGL on SwiftShader (software), so frame counts say nothing about speed on a
  real GPU: use `measure`.
- `FORJIA_CHROMIUM=/path/to/chrome` uses that binary instead of Playwright's download. When the
  project's Playwright misses its own build, forjia opens the newest one that another version left in
  `PLAYWRIGHT_BROWSERS_PATH` or the default cache.
- `blank` is `null` with a warning when Pillow is missing: open the PNG yourself.

## Measure

`forjia engine measure [--scene N] [--seconds 8] [--target 60] [--resolution 1920x1080] [--webgl]
[--frames FILE.csv] [--out PNG]` is not one of the twelve operations.
It builds the game, opens it in a window of the installed Chrome (else Playwright's Chromium) on the
real graphics card, waits 6 s for shaders and textures, and keeps the time of every frame.

| In `data` | Meaning |
|---|---|
| `gpu`, `backend` | The card and the API that drew the game. A number without them compares with nothing |
| `fps`, `frame_ms`, `frame_ms_p95`, `frame_ms_p99` | Frames drawn (`frame_ms` is the median). Vsync and `maxFps` stay on, so a light game shows 60 and not its headroom |
| `gpu_ms`, `gpu_ms_p95`, `compute_ms` | Time of the card per frame, the median and the slow end: this is the headroom. `gpu_frames` says for how many frames the card answered, and few of them give a warning. A light scene lets the card slow down to save power, so its small differences mean little. Empty with `renderer: 'webgl'` and in a browser that does not give it |
| `cpu_ms` | Median time of scripts, physics and draw submission per frame |
| `draw_calls`, `triangles` | Last frame; empty with `renderer: 'webgl'` |
| `speed` | The same in every engine that measures: `low_1_fps` (the 1 % low), `work_ms` (the slowest 1 % of the work, without the wait for the screen) and `bottleneck` (`cpu`, `gpu`, `both`, `unknown`) |
| `resources` | Use of the card, its memory and temperature, the processor and RAM during the run |

- It fails under 97 % of `--target` (common practice), on any browser problem, and when the browser
  draws in software: a container or a server has no valid number, so say that it was not measured.
- The card also draws the person's desktop. A run lasts 60 s at most, ends early under 5 frames a
  second, and never lifts the frame limit (`gpu-profiling`, On a person's computer).
- `--webgl` hides WebGPU, to measure what a browser without it draws.
- `--frames` writes the CSV that `frame_stats.py` of `performance-budgets` reads.
- `forjia engine profile [--target N]` measures from 1280x720 up and says the largest resolution that fits
  30, 60 and 120 frames a second. It opens the window once for each resolution.
- `--save FILE` keeps the numbers and `--baseline FILE` compares with them.
- "runtime.js is older than `measure`": the game was made by an earlier forjia. Replace that file.

## Test

`tests/scenes.test.js` ships with the template: unique node names, known parents, assets and
scripts on disk. Add logic tests next to it (`tests/score.test.js`). A run with no tests fails,
on purpose.

## Build

`vite build` writes `dist/` with hashed file names and `base: './'`, so `dist/index.html` works
from any folder. Zip the folder for itch.io or similar portals. Source maps are only in the
preview build. `vite.config.js` puts every script of `src/` in one `game` file, so the top level of
each runs when the first one loads: start work in the default function. `--configuration release`
leaves out what the game imports only when `import.meta.env.VITE_RELEASE` is not set, such as the
bot's hooks; the bot plays a build made without it.

`build` and `test` work in any project with Vite and Vitest, made by forjia or not; the other
operations need the template's `runtime.js`.

## Raw commands

When forjia is missing, from the project folder:

```bash
bun install
bunx --bun vite build --outDir .forjia/preview --sourcemap
bunx --bun vite preview                       # open http://127.0.0.1:4173/?scene=main
bunx --bun vitest run
VITE_RELEASE=1 bunx --bun vite build          # release build in dist/
```
