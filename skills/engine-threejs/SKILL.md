---
name: engine-threejs
description: >
  Operates three.js games, ForjIA's choice for quick prototypes, through the engine contract: a Vite project
  whose scenes are JSON data, with create, import, scenes, scripts, input, headless Chromium run
  and capture, logs, Vitest tests and builds for the web, desktop (Electron) and phones
  (Capacitor). Use for a new prototype whose engine nobody named, when game.yaml names threejs, or
  for "a browser game", "upload it to itch.io" or "make it an app". Not for three.js API detail (use
  threejs-scene-setup and the other threejs-* skills) or choosing an engine (use gamedev-start).
---

# Engine: three.js (prototypes)

Drive a three.js game from the command line through `forjia engine <op>`. Each project is a
Vite app with a small runtime that builds scenes from `src/scenes/NAME.json` and runs the
scripts attached to their nodes. Because of that, scenes and input are data the agent can edit and
check, and every change is proved in a real headless browser by a run, a screenshot and a
log. The same game ships to the web, to desktop inside Electron and to phones inside Capacitor.
It does not reach consoles.

ForjIA recommends three.js for quick prototypes and an engine with an editor for the finished game
(`gamedev-start`). A person who chooses three.js for a finished game gets it, with everything below.

## The stack

| Part | Choice | Skill |
|---|---|---|
| Graphics | three.js with `WebGPURenderer`, which falls back to WebGL 2 by itself | `threejs-scene-setup`, `threejs-tsl` |
| Physics, characters, vehicles | Rapier | `threejs-physics` |
| Exact hits on detailed meshes | three-mesh-bvh | `threejs-physics` |
| Paths for enemies | recast-navigation | `threejs-physics` |
| Art, sound, music | ForjIA's own generators, its recordings and Web Audio | `art-2d`, `model-sourcing`, `audio-sfx`, `music-production` |
| Online play | chosen by what the game sends | `web-multiplayer` |
| Desktop, phones | Electron, Capacitor | this skill |

Install a library only when the game needs it: a puzzle or card game uses three.js and sound alone.

## When to use

- `game.yaml` has `engine.name: threejs`, or a prototype is wanted, no engine project exists
  yet and nobody named another engine (`gamedev-start` chooses three.js then).
- The user wants to create, import, build scenes, map input, run, capture, test or build a
  browser game.
- A three.js game shows a black canvas, a 404 for an asset, an uncaught error or a build that
  will not load from a sub-folder.

**Not this skill:** renderer, camera and loop detail (`threejs-scene-setup`), models,
compression and animation (`threejs-gltf-loading`), materials, lights and shadows
(`threejs-materials-lighting`), physics and paths (`threejs-physics`), browser playtests with real input (`web-game-playtest`), store
pages and uploads (`build-and-ship`), moving a prototype to another engine (`gamedev-start`,
prototype-to-engine reference).

## Inputs

- `game.yaml`: `engine.version` (`r187` style), `engine.path`, `game.targets` (web,
  windows, linux, macos, android, ios), `game.dims` (2D uses an orthographic camera and sprites).
- `package.json` and `node_modules/three/package.json`: the installed release wins over
  memory. Read both with `forjia engine project.info`.
- `src/scenes/*.json`, `src/input-map.json`, `src/scripts/`: the game's data and code.
- `.forjia/decisions.json`: choices already taken. Decide tooling (Vite, Vitest, Playwright,
  folder layout) yourself; ask only the cards in Decision points.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which devices must the game run well on? | Laptops and phones: modest lighting, no real-time shadows, pixel ratio capped at 2 (recommended) / desktop browsers only: shadows and richer lighting / phones first: lowest cost, touch controls from day one | *Always*, at step 2 |
| The game is wanted on a console: which engine? | Another engine now, before any content exists: three.js cannot ship there (recommended) / keep three.js and drop the console | At step 1 when `targets` lists switch, playstation or xbox |

## Workflow

| User says | Operation | Command |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --engine threejs --path . --name your-game --template 3d --version r187` |
| "What's in the project?" | project.info | `forjia engine project.info` |
| "Use this model/texture/sound" | asset.import | `forjia engine asset.import --file SK_Hero.glb` (to `src/assets/models/`; `--dest src/characters` for a feature's own folder) |
| "Make a level" | scene.create | `forjia engine scene.create --name level-01 --kind 3d` |
| "Put X in the level" | scene.add | `forjia engine scene.add --scene level-01 --asset src/assets/models/SK_Hero.glb --position 0,0,0` |
| "Make it move / add logic" | script.add | `forjia engine script.add --name player --code-file player.js --scene level-01 --parent hero` |
| "Jump with space or A" | input.map | `forjia engine input.map --actions '{"jump": ["space", "joy:a"], "left": ["a", "left", "joy:left", "joy:ls-left"]}'` |
| "Does it run?" | run | `forjia engine run --scene level-01 --seconds 5` |
| "Show me" | capture | `forjia engine capture --scene level-01 --resolution 1280x720` |
| "Is it smooth?" | measure | `forjia engine measure --scene level-01 --seconds 8` (opens a window on the real graphics card) |
| "Any errors?" | logs | `forjia engine logs --since 30m` |
| "Test it" | test | `forjia engine test` |
| "Make a build" | build | `forjia engine build` (writes `dist/`) |
| "Make it a PC program" | build | `forjia engine build --platform windows` (or `linux`, `macos`; writes `release/`) |
| "Make it a phone app" | build | `forjia engine build --platform android` (or `ios`; writes the native project) |

1. **Read state.** `forjia engine project.info`. If the installed `three` differs from
   `game.yaml`, stop and report it; a three.js release can rename or remove addons. If
   `targets` lists a console, ask the second card before creating anything.
2. **Create** only when no `package.json` exists. Ask the devices card. `project.create` writes
   the Vite project, runs `bun install` and checks that it builds. Then add `.gitignore` and
   `.gitattributes` from `env/` with `forjia setup apply` (see
   [project and setup](references/project-and-setup.md)).
3. **Import** each file with `asset.import`: glTF 2.0 (`.glb` preferred), PNG, JPEG, WebP, KTX2,
   OGG, MP3, WAV. FBX and OBJ are refused; export `.glb` with
   `forjia export ASSET.blend --engine threejs`. Name them by `asset-conventions`
   (`check_names.py --engine threejs`); for phones add an MP3 copy of each OGG, because Safari plays
   OGG only since iOS 18.4 (`audio-to-engine`).
4. **Build scenes** with `scene.create` and `scene.add`. A name may hold folders: `test/greybox`
   is in `src/scenes/`, `src/levels/level-01/main` in the level's own folder (opened as
   `levels/level-01/main`). A 2D game held upright sets the camera's `width`, so a taller phone
   never cuts the sides. For fields the CLI does not set
   (rotation, scale, colour, props, shadows) edit the scene JSON by the rules in
   [contract](references/contract.md); the scene test checks the result.
5. **Code.** Write each behaviour as a module in `src/scripts/`, or in the folder of its feature
   (attached as `core/player`), that exports
   `default function (node, game)` and returns `{ update(dt), dispose() }`. Apply it with
   `script.add`, which refuses code that does not parse and keeps the last good file. Hand
   three.js API questions to the `threejs-*` skills.
6. **Input.** `input.map` writes `src/input-map.json`; scripts read
   `game.input.isDown('jump')`, `justPressed`, `justReleased` and `axis('left', 'right')`.
7. **Verify** every change: `run` → `capture` (open the PNG) → `logs` → `test`. Put values a bot
   or test must read on `game.state`; `run` returns them in `data.state`. Hand off to
   `web-game-playtest` for real input and to `verify` for the full loop.
8. **Measure** a scene with real lighting or many objects: `measure`, on the person's computer, after
   saying that a game window opens and for how long. Compare the same scene and resolution before and
   after a change, and report the graphics card's name with the number ([contract](references/contract.md)).
9. **Build** with `build`; upload the whole `dist/` folder. The build uses relative paths, so it
   runs from a portal sub-folder. For each other target run `build --platform`: desktop gives a
   finished app folder; phones give a native project and the steps to compile and sign it
   ([packaging](references/packaging.md)).

## Defaults

| Item | Default | Source |
|---|---|---|
| three.js for new projects | r187 (`0.187.0`, npm `latest` on 2026-12-18), pinned with `~` | npm registry |
| Tooling | Vite 8 dev server and build, Vitest 5 tests, Playwright 1.66 Chromium for run and capture | npm registry, 2026-12-18 |
| Renderer | `WebGPURenderer` with its WebGL 2 fallback, antialias on, pixel ratio capped at 2; `data.backend` of `run` says which one drew | three.js source, `WebGPURenderer`; common practice |
| When to use `WebGLRenderer` | The look needs GLSL (`ShaderMaterial`, `onBeforeCompile`) or `EffectComposer`, such as the ready kits in `art-style-profiles/assets/threejs/`: set `renderer: 'webgl'` in `src/main.js` | `threejs-scene-setup` |
| Desktop, phones | Electron 45 with electron-builder 26, Capacitor 9, run by Bun | npm registry, 2026-12-22 |
| Units and axes | 1 unit = 1 m, +Y up, glTF 2.0 binary for models | glTF 2.0 specification; three.js uses +Y up |
| Frame step | Variable delta capped at 0.1 s; `run` and `capture` use a fixed 1/60 s step | common practice |
| Rules at a fixed step | Draw everything that moves between its last two steps (`last + (now - last) * owed / step`), never the last step as it is: one frame holds one step, the next three, and the player trembles. Prove it with a `smooth` step (`playthrough-bot`) | common practice; found by a player on a real screen |
| Shadows | Off; a scene turns them on with `"shadows": true` | common practice for phones and laptops |
| Folders | `src/scenes`, `src/scripts`, `src/assets/{models,textures,audio}`, `tests`; a planned game also has one folder per feature (`src/core`, `src/levels/level-01`, `src/ui/hud`, `src/audio/music`), which the runtime reads the same way ([contract](references/contract.md)) | forjia template; `game-orchestrator` |
| Download budget | Under 20 MB for a jam game, first scene playable under 5 s on a laptop | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One scene, a few scripts, `run` + `capture` per change, one `build` uploaded as a zip. |
| indie | A scene per level, Vitest tests for game logic, `web-game-playtest` route per milestone, compressed models (Draco or Meshopt) and KTX2 textures. |
| aa | CI job per push (`bun ci`, `forjia engine test`, `build`, a Playwright run), loading screens and asset streaming, a performance pass per milestone on a mid-range phone. |
| aaa | Everything above plus a custom render pipeline, a CDN with cache headers, and soak runs; a large browser game is still bounded by download size and browser memory. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project builds | `forjia engine build` | `ok: true`, `dist/index.html` exists, size inside the budget |
| Scene runs | `forjia engine run --scene NAME --seconds 5` | `ok: true`, `data.frames` > 0, `data.problems` empty |
| Capture non-blank | `forjia engine capture --scene NAME` | PNG exists, `data.blank` is false, the image shows the change |
| Smooth on real hardware | `forjia engine measure --scene NAME` | `ok: true`; not measured, and said so, where there is no graphics card |
| Logs clean | `forjia engine logs --since 30m` | `errors` empty; warnings explained |
| Tests pass | `forjia engine test` | `failed` = 0 and `passed` > 0 |
| Neither empty nor still | Captures during play, then `forjia review visual` and `visual-verdict` (`visual-review`) | exit 0: made things in every view (`set-dressing`), an effect for what the player does (`vfx`, `fx-kit.js`) |

## Gotchas

- **A mesh or effect is missing, or "is not compatible" in the log** → GLSL material under
  `WebGPURenderer` → port it to TSL (`threejs-tsl`) or set `renderer: 'webgl'`; one game uses one
  renderer.
- **`run` passes but the game is slow** → `run` and `capture` draw in software → use `measure`.
- **Slower than expected on one computer** → WebGPU is not faster in every scene → `measure` both
  values of `renderer` on the weakest target before choosing, and keep the three.js version pinned.
- **Black or flat-colour capture** → no light in a 3D scene, the camera inside a mesh, or a
  material that needs light → `scene.create` adds a camera and two lights; keep them or add your
  own, and check `data.blank`.
- **`Asset not found: src/...`** → the file is outside `src/`, its type is not one the runtime reads
  outside `src/assets`, or the scene path has a typo → use `asset.import` and the exact path it prints.
- **Works in `bun run dev`, 404s after upload** → absolute URLs (`/assets/x.glb`) or files in
  `public/` referenced from code → reference assets only through scene paths or
  `assetUrl('src/assets/...')`; `vite.config.js` keeps `base: './'`.
- **`Cannot read properties of undefined` inside GLTFLoader** → the glTF has no buffers or
  points at missing textures → re-export from Blender as `.glb` with `forjia export`.
- **Code from an older three.js** → `Geometry`, `outputEncoding`, `examples/jsm` paths do not
  exist in r187 → use `three/addons/...` and `threejs-scene-setup`'s release notes.
- **Run fails with "Chromium for Playwright"** → no Chromium of any version of Playwright is on
  this computer → run `bunx playwright install chromium` in the project, or set `FORJIA_CHROMIUM` to
  a Chrome binary.
- **Audio silent in the browser** → browsers block sound until the first click or key → start
  the `AudioContext` on the first input event. For placed sound use `audio-to-engine`'s
  `sound-scene.js`; do not write effects with oscillators unless the look is chip.
- **Edits to `src/forjia/` lost** → that folder belongs to forjia → put game code in
  `src/scripts/` and `src/main.js`.

## Resources

- [contract](references/contract.md): read before editing a scene JSON or a script by hand,
  writing a test, or when a forjia command fails.
- [project and setup](references/project-and-setup.md): read when installing Bun and Chromium,
  creating a project, setting up Git, or publishing the build.
- [packaging](references/packaging.md): read before a desktop or phone build.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `threejs-tsl`: TSL node materials, compute and post-processing on `WebGPURenderer`.
- `verify`: the full check loop; `blender-to-engine`: `.glb` exports; `build-and-ship`:
  uploads to web portals; `game-code-quality`: code structure rules.
