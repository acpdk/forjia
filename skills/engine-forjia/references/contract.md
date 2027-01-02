# ForjIA Engine: the twelve contract operations

Contents: access · operation table · measure, profile and record · files · project.create · asset.import · scene.create and
scene.add · script.add · input.map · run and capture · build · changing the engine's version

## Access

Every operation is CLI. There is no editor, so no operation needs manual steps, except the
packages for phones, which the engine's own scripts make.

## Operation table

`GAME` is the program that Cargo compiles, `target/debug/<name>`. It can be called by hand from the
project folder; `GAME --help` lists its commands.

| Operation | What forjia does | Verified by |
|---|---|---|
| project.create | copies the engine's `games/starter`, writes `Cargo.toml` with the commit of the engine, `cargo build` | `GAME check scenes/main.json` |
| project.info | reads the files; compiles nothing | — |
| asset.import | copies the file, or converts sound with FFmpeg | the engine loads it |
| scene.create | writes `scenes/NAME.json` | `GAME check` |
| scene.add | adds an entity, and its model or picture | `GAME check`; put back when it is wrong |
| script.add | writes `src/scripts/NAME.rs` and `src/scripts.rs`, `cargo clippy` | it compiles; put back when it does not |
| input.map | writes `bindings.json` and `src/controls.rs`, `cargo build` | `GAME check --bindings`; put back when it is wrong |
| run | `GAME run SCENE --inputs LOG`, with `--physics`, and `--promises promises.json` when the game has it, then `GAME verify` | no mistake or broken promise, and both plays are identical |
| capture | `GAME capture SCENE --inputs LOG --tick N --out PNG` | the PNG is not one flat colour |
| logs | reads `.forjia/logs/forjia-*.log` | — |
| test | `cargo test` | no failure, and at least one test |
| build | `cargo build --release`, then a folder with the program and its files | `GAME check` inside that folder |
| build --platform web | the engine's own packer for browsers, without what the game does not read | `GAME check` in a browser, when there is Chrome or Chromium on Linux or macOS |

## Measure, profile and record

`measure` compiles a final build and asks `GAME measure` twice: with `--tick`, for one picture and each
of its parts, and without it, for every picture of the input log. `data.speed` joins both: `low_1_fps`
comes from the slowest 1 % of the log and `work_ms` adds the rules of its ticks. `data.play.worst` is the
tick of the slowest picture: `capture` it. `milliseconds_without` says what the picture saves without
each part. On a computer without a graphics card it measures the processor, and says so.

The engine decides how sharp and how steady a picture is, so `steady` and `many lamps` in that list are not
switches of the scene: for `many lamps`, use fewer lamps.

`GAME motion scenes/NAME.json --inputs inputs/NAME.json --tick N --out MOTION.png` finds what flickers, jumps
or leaves a trail while things move, which no single picture shows: `data.faults` has the entity, the place and
the ticks of the worst ones. Move the camera with `--aside`, `--ahead` or `--turn`. `docs/motion.md` of the engine
says how to read it.

`profile` repeats it from 1280x720 up and stops at the first resolution that fits no target. Without a
real card it gives no answer. When a target fits nowhere, `data.dearest_parts` says what to leave out
first.

`record` draws every picture of the log one by one, so the video is smooth on any computer, and adds the
sound of `sounds.json`. It needs FFmpeg. Each picture plays the log from its start, so keep a video under
a minute: `--seconds` cuts it, `--fps` (30) and `--resolution` (1280x720) make it lighter.

## Files

| Path | What | Who writes it |
|---|---|---|
| `scenes/*.json` | Levels, all in one folder | `scene.*`, or by hand |
| `scenes/**/*.wgsl` | Materials that the game writes, named in `materials` of a scene with the images that they read (`.png` or `.jpg`, all of one size) | by hand; `GAME check` says the line of a mistake |
| `scenes/models`, `scenes/art`, `scenes/fonts` | `.glb`, `.png`, `.ttf` and `.otf` | `asset.import` |
| `scenes/**/*.light` | The light of a finished level, when its `look` has `prepared_light`; packed with the game | `GAME prepare-light`, with `--opens NAME...` for the doors that open in the logs and let light through; again when `GAME check` warns that it is old |
| `sounds/`, `sounds.json` | FLAC files, and which event plays each | `asset.import`; the list by hand |
| `bindings.json`, `src/controls.rs` | What each action and axis is bound to, and their names in Rust | `input.map` |
| `src/scripts/*.rs`, `src/scripts.rs` | The rules, and the order they run | `script.add` |
| `src/lib.rs` | `State`, `check_scene`, sounds that last, music that changes, forces and how the game ends | by hand |
| `inputs/*.json` | Input logs | by hand |
| `promises.json` | What must be true in every tick; optional | by hand; `GAME schema promises` explains it |
| `tests/*.rs` | Every scene loads and repeats; add the game's own | by hand |

## project.create

- `--version`: nothing or `0.1.0` for the commit that forjia was tested with; 40 letters for another
  commit; a folder with a copy of the engine, to develop the engine itself.
- It copies `Cargo.lock`, `rust-toolchain.toml` and `clippy.toml` from the engine, so the game uses the
  library versions that the engine is tested with. Commit `Cargo.lock`.
- It needs `cargo` ([rustup](https://rustup.rs)), CMake and a C compiler.

## asset.import

- `.glb`: `data.model` says its size, triangles, animations, shapes and what the engine leaves out.
- The engine checks the file with the first scene of the game. If that scene has mistakes, the file is
  imported with a warning: correct the scene and import it again.
- A sound is heard only when `sounds.json` names it, for an event, a loop or music. Music other than the usual
  one also needs `Game::music` in `src/lib.rs`.
- `GAME listen SCENE --inputs LOG --sounds sounds.json --out OUT.wav` checks the sound without speakers: what
  was never heard, how loud the mix is, which events others cover (`masked_events`) and which recordings are
  damaged (`file_issues`). It does not say whether a sound suits the game.

## scene.create and scene.add

- `--kind 3d` has a floor, a sun and gravity; `2d` a flat camera, a floor and gravity; `ui` only the
  camera.
- `--primitive`: `box`, `sphere`, `capsule`, `plane` (a thin box) and `light` (a lamp) add an entity;
  `camera` moves the only one of the scene. There is no cylinder: import a model.
- They are drawn but do not collide until they have `physics`.
- A `.png` becomes a sheet with one cell, shown as pixel art. For animations write its `cell` and `animations`
  by hand, and for a drawing with soft edges `"smooth": true`.
- After an edit by hand, `run` or `GAME check scenes/NAME.json` says each mistake with its place and its fix.

## script.add

- A script with `pub fn step(world: &mut World<State>, input: &Input<Rules>)` runs once in each tick, in
  the order the scripts were added. Without it, the file only helps the others (`use super::name`).
- Scripts run in every scene. They choose what to move by id or tag.
- To take a script away, delete its file and its two lines in `src/scripts.rs`.

## input.map

- An action takes a list of controls: `space`, `w`, `left`, `joy:a`, or the engine's own names, such as
  `mouse:left`, `gamepad:-leftx`, `wheel:button_0` and `touch:jump`. `GAME schema bindings` lists them.
- An axis takes `{"axis": [...]}`, with names such as `gamepad:leftx` or objects such as
  `{"negative": "key:a", "positive": "key:d"}` and `{"source": "gamepad:leftx", "deadzone": 0.15}`.
- `null` takes an action or an axis away. What is not named stays as it was.
- `jump` becomes `Action::Jump` and `move_x` becomes `Axis::MoveX`.

## run and capture

- `--inputs FILE` plays an input log whole. Without it nobody touches anything for `--seconds`.
- `capture --seconds N` shows that moment; with a log and no `--seconds`, its end.
- A broken promise makes `run` fail, although the game ends well. `data.promises` has the first tick that
  broke it, for `GAME capture --tick`. A promise that found no value gives a warning: its name is misspelt.
- `data.physics` of `run` has the first tick of each fault: what appears or stays inside another thing, falls
  out of the level or trembles. It only warns, because a game may want one. A game with an older engine has
  no `data.physics`.
- `data.light` of `capture` measures the picture: `white` and `black` are the shares of pixels that lost their
  shape. The engine's manual says when to change `exposure`.
- Exit code 3 means that there is no graphics driver: on Linux install `mesa-vulkan-drivers`.

## build

- It makes a package for the computer it runs on, in `dist/<platform>/`. `arguments.txt` in it says which
  scene opens (`--scene`, `main` by default).
- The player chooses `--quality-mode performance`, `balanced` or `quality`, an option of `play` that also goes in
  `arguments.txt`. It is fixed when the program starts: a menu of the game cannot change it, and a browser
  ignores it. Do not write a menu entry that promises it.
- Players get a program with only `play` and `check`, which does not tell the folders of this computer, and
  materials without comments. An online game is served by a build with `--configuration debug` or by
  `cargo run --release -- serve`, because that program has no `serve`. Look into the game with `forjia engine capture`, `test` and `run`, or a build with
  `--configuration debug`, not with the package. An older engine gives a warning instead.
- Nothing hides the scenes, models and sounds of a package. Never put a key or a password in a game; what must not
  be cheated in an online game is decided by its server.
- It has no icon, signature or installer yet, and on Windows a console opens beside the game.
- `--platform web` makes `dist/web/`, a folder for any web server with `https`, on any computer. The first
  time it needs a Rust target and `wasm-bindgen`: `data.install` has the exact commands.
- The browser needs WebGPU, and loads every file of `scenes/` and `sounds/` before the game starts: take
  away what no scene uses. Sound starts with the first key, click or touch.
- The engine was only tried in Chrome, without a real graphics card. Before you promise a frame rate or
  another browser, open the package on the person's device.
- `forjia play run` plays the program of this computer, not the web package. The rules give the same result
  in both.
- Android, iPhone and iPad: by hand; `forjia engine build --platform android` or `ios` gives the steps. The
  packages are for tests, without the signature that a store asks for. Consoles: not yet.

## Changing the engine's version

Write the new commit in the three `forja-*` lines of `Cargo.toml`, run `cargo update -p forja-cli`, then
`forjia engine test`. Keep it when the tests pass; the engine's roadmap and pull requests say what changed.
A game that names `forja-net` or `forja-connect` has a line more for each, with the same commit.

Engines from 2026-12-31 (`d33feb65`) copy the state of the game: `State`, and each type inside it, needs
`#[derive(Clone)]`. The `State` that `project.create` writes has it already.

Engines from 2026-12-30 (`5bf62904`) read scenes of `"format": 2` and refuse those of format 1. `GAME check` of
each scene says what to change:

- Write `"format": 2` in every file of `scenes/`. `bindings.json`, `sounds.json`, `promises.json` and input logs
  stay in format 1.
- Delete `resolution`, `steady`, `many_lamps` and `skip_hidden` from `look` and `other_looks`: the engine decides them.
- `look.drawn`, `shine`, `fuzz` and `thinness` of a cloth, and `cover` of hair are gone. A material (`.wgsl`) or
  the rules do the same; the engine's `examples/` show the technique.
- Saved games of the older engine do not open.
- Capture every scene before and after the change, and compare both: the engine draws some things in another way.
