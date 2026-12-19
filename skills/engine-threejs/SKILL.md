---
name: engine-threejs
description: >
  Operates three.js browser games through the ForjIA engine contract: a Vite project whose
  scenes are JSON data, with create, import, scenes, scripts, input, headless Chromium run and
  capture, logs, Vitest tests and a static web build. The engine for games that only target a
  web browser. Use when game.yaml names threejs, or the user says "a browser game", "it only
  has to run on the web" or "upload it to itch.io". Not for three.js API detail (use
  threejs-scene-setup and the other threejs-* skills) or choosing an engine (use gamedev-start).
---

# Engine: three.js (browser only)

Drive a three.js game from the command line through `forjia engine <op>`. Each project is a
Vite app with a small runtime that builds scenes from `src/scenes/NAME.json` and runs the
scripts attached to their nodes. Because of that, scenes and input are data the agent can edit and
check, and every change is proved in a real headless browser by a run, a screenshot and a
log. Pick three.js when the game ships only to the web. A game that also ships to desktop,
phones or consoles uses another engine, because three.js has no native export.

## When to use

- `game.yaml` has `engine.name: threejs`, or `game.targets` is only `web` and no engine
  project exists yet (`gamedev-start` chooses three.js then).
- The user wants to create, import, build scenes, map input, run, capture, test or build a
  browser game.
- A three.js game shows a black canvas, a 404 for an asset, an uncaught error or a build that
  will not load from a sub-folder.

**Not this skill:** renderer, camera and loop detail (`threejs-scene-setup`), models,
compression and animation (`threejs-gltf-loading`), materials, lights and shadows
(`threejs-materials-lighting`), browser playtests with real input (`web-game-playtest`), store
pages and uploads (`build-and-ship`).

## Inputs

- `game.yaml`: `engine.version` (`r187` style), `engine.path`, `game.targets` (must be only
  `web`), `game.dims` (2D uses an orthographic camera and sprites).
- `package.json` and `node_modules/three/package.json`: the installed release wins over
  memory. Read both with `forjia engine project.info`.
- `src/scenes/*.json`, `src/input-map.json`, `src/scripts/`: the game's data and code.
- `.forjia/decisions.json`: choices already taken. Decide tooling (Vite, Vitest, Playwright,
  folder layout) yourself; ask only the cards in Decision points.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the brief
or the pillars imply, else the recommended one, and record it with `"auto": true`. Any step that
waits on the person (a confirmation, a play test, a second reviewer) is done by a fresh reviewer
agent or a bot run instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which devices must the game run well on? | Laptops and phones: modest lighting, no real-time shadows, pixel ratio capped at 2 (recommended) / desktop browsers only: shadows and richer lighting / phones first: lowest cost, touch controls from day one | *Always*, at step 2 |
| The game will also be wanted on Steam, phones or consoles later? | No, browser only: keep three.js (recommended) / yes: switch to Godot now, before any content exists | At step 1 when `targets` lists anything besides `web` |

## Workflow

| User says | Operation | Command |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --engine threejs --path game --name lantern-keeper --template 3d --version r187` |
| "What's in the project?" | project.info | `forjia engine project.info` |
| "Use this model/texture/sound" | asset.import | `forjia engine asset.import --file hero.glb` (to `src/assets/models/`) |
| "Make a level" | scene.create | `forjia engine scene.create --name level-01 --kind 3d` |
| "Put X in the level" | scene.add | `forjia engine scene.add --scene level-01 --asset src/assets/models/hero.glb --position 0,0,0` |
| "Make it move / add logic" | script.add | `forjia engine script.add --name player --code-file player.js --scene level-01 --parent hero` |
| "Jump with space or A" | input.map | `forjia engine input.map --actions '{"jump": ["space", "joy:a"]}'` |
| "Does it run?" | run | `forjia engine run --scene level-01 --seconds 5` |
| "Show me" | capture | `forjia engine capture --scene level-01 --resolution 1280x720` |
| "Any errors?" | logs | `forjia engine logs --since 30m` |
| "Test it" | test | `forjia engine test` |
| "Make a build" | build | `forjia engine build` (writes `dist/`) |

1. **Read state.** `forjia engine project.info`. If the installed `three` differs from
   `game.yaml`, stop and report it; a three.js release can rename or remove addons. If
   `targets` lists more than `web`, ask the second card before creating anything.
2. **Create** only when no `package.json` exists. Ask the devices card. `project.create` writes
   the Vite project, runs `npm install` and checks that it builds. Then add `.gitignore` and
   `.gitattributes` from `env/` with `forjia setup apply` (see
   [project and setup](references/project-and-setup.md)).
3. **Import** each file with `asset.import`: glTF 2.0 (`.glb` preferred), PNG, JPEG, WebP, KTX2,
   OGG, MP3, WAV. FBX and OBJ are refused; export `.glb` with
   `forjia export ASSET.blend --engine threejs`.
4. **Build scenes** with `scene.create` and `scene.add`. For fields the CLI does not set
   (rotation, scale, colour, props, shadows) edit the scene JSON by the rules in
   [contract](references/contract.md); the scene test checks the result.
5. **Code.** Write each behaviour as a module in `src/scripts/` that exports
   `default function (node, game)` and returns `{ update(dt), dispose() }`. Apply it with
   `script.add`, which refuses code that does not parse and keeps the last good file. Hand
   three.js API questions to the `threejs-*` skills.
6. **Input.** `input.map` writes `src/input-map.json`; scripts read
   `game.input.isDown('jump')`, `justPressed`, `justReleased` and `axis('left', 'right')`.
7. **Verify** every change: `run` → `capture` (open the PNG) → `logs` → `test`. Put values a bot
   or test must read on `game.state`; `run` returns them in `data.state`. Hand off to
   `web-game-playtest` for real input and to `verify` for the full loop.
8. **Build** with `build`; upload the whole `dist/` folder. The build uses relative paths, so it
   runs from a portal sub-folder.

## Defaults

| Item | Default | Source |
|---|---|---|
| three.js for new projects | r187 (`0.187.0`, npm `latest` on 2026-12-18), pinned with `~` | npm registry |
| Tooling | Vite 8 dev server and build, Vitest 5 tests, Playwright 1.66 Chromium for run and capture | npm registry, 2026-12-18 |
| Renderer | `WebGLRenderer`, antialias on, pixel ratio capped at 2 | common practice; three.js manual, responsive design |
| Units and axes | 1 unit = 1 m, +Y up, glTF 2.0 binary for models | glTF 2.0 specification; three.js uses +Y up |
| Frame step | Variable delta capped at 0.1 s; `run` and `capture` use a fixed 1/60 s step | common practice |
| Shadows | Off; a scene turns them on with `"shadows": true` | common practice for phones and laptops |
| Folders | `src/scenes`, `src/scripts`, `src/assets/{models,textures,audio}`, `tests` | forjia template |
| Download budget | Under 20 MB for a jam game, first scene playable under 5 s on a laptop | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One scene, a few scripts, `run` + `capture` per change, one `build` uploaded as a zip. |
| indie | A scene per level, Vitest tests for game logic, `web-game-playtest` route per milestone, compressed models (Draco or Meshopt) and KTX2 textures. |
| aa | CI job per push (`npm ci`, `forjia engine test`, `build`, a Playwright run), loading screens and asset streaming, a performance pass per milestone on a mid-range phone. |
| aaa | Everything above plus a custom renderer setup (WebGPU where the audience supports it), a CDN with cache headers, and soak runs; a large browser game is still bounded by download size and browser memory. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project builds | `forjia engine build` | `ok: true`, `dist/index.html` exists, size inside the budget |
| Scene runs | `forjia engine run --scene NAME --seconds 5` | `ok: true`, `data.frames` > 0, `data.problems` empty |
| Capture non-blank | `forjia engine capture --scene NAME` | PNG exists, `data.blank` is false, the image shows the change |
| Logs clean | `forjia engine logs --since 30m` | `errors` empty; warnings explained |
| Tests pass | `forjia engine test` | `failed` = 0 and `passed` > 0 |

## Gotchas

- **Black or flat-colour capture** → no light in a 3D scene, the camera inside a mesh, or a
  material that needs light → `scene.create` adds a camera and two lights; keep them or add your
  own, and check `data.blank`.
- **`Asset not found: src/...`** → the file was copied by hand outside `src/assets`, or the
  scene path has a typo → use `asset.import` and the exact path it prints.
- **Works in `npm run dev`, 404s after upload** → absolute URLs (`/assets/x.glb`) or files in
  `public/` referenced from code → reference assets only through scene paths or
  `assetUrl('src/assets/...')`; `vite.config.js` keeps `base: './'`.
- **`Cannot read properties of undefined` inside GLTFLoader** → the glTF has no buffers or
  points at missing textures → re-export from Blender as `.glb` with `forjia export`.
- **Code from an older three.js** → `Geometry`, `outputEncoding`, `examples/jsm` paths do not
  exist in r187 → use `three/addons/...` and `threejs-scene-setup`'s release notes.
- **Run fails with "Chromium for Playwright"** → the browser is not downloaded → run
  `npx playwright install chromium` in the project, or set `FORJIA_CHROMIUM` to a Chrome binary.
- **Audio silent in the browser** → browsers block sound until the first click or key → start
  the `AudioContext` on the first input event.
- **Edits to `src/forjia/` lost** → that folder belongs to forjia → put game code in
  `src/scripts/` and `src/main.js`.

## Explain to the user

"Your game is a web page: it runs in any modern browser, on a laptop or a phone, with nothing to
install. After each change I open it in a hidden browser, take a screenshot and read the error
console, so you only see work that actually runs. To publish it we upload one folder to a site
such as itch.io."

## Resources

- [contract](references/contract.md): read before editing a scene JSON or a script by hand,
  writing a test, or when a forjia command fails.
- [project and setup](references/project-and-setup.md): read when installing Node and Chromium,
  creating a project, setting up Git, or publishing the build.

## Related skills

- `threejs-scene-setup`: renderer, camera, loop, resize, WebGPU.
- `threejs-gltf-loading`: GLTFLoader, Draco, KTX2, Meshopt, animation clips.
- `threejs-materials-lighting`: materials, lights, shadows, environment maps.
- `threejs-tsl`: TSL node materials, compute and post-processing on `WebGPURenderer`.
- `web-game-playtest`: Playwright playtests with real input and screenshots.
- `gamedev-start`: chooses three.js when the game is browser only.
- `verify`: the full check loop; `blender-to-engine`: `.glb` exports; `build-and-ship`:
  uploads to web portals; `game-code-quality`: code structure rules.
- `decision-cards`: how every question here is asked.

## Sources

- three.js manual and docs (r187): https://threejs.org/manual/ · https://threejs.org/docs/
- three.js releases: https://github.com/mrdoob/three.js/releases
- Vite build options and `base`: https://vite.dev/config/shared-options.html#base
- Vitest CLI and JSON reporter: https://vitest.dev/guide/cli.html
- Playwright for Node: https://playwright.dev/docs/intro
- glTF 2.0 specification: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- Last verified 2026-12-18.
