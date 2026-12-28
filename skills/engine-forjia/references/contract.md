# ForjIA Engine: the twelve contract operations

Contents: access · operation table · files · project.create · asset.import · scene.create and
scene.add · script.add · input.map · run and capture · build · changing the engine's version

## Access

Every operation is CLI. There is no editor, so no operation needs manual steps, except the
package for Android, which the engine's own script makes.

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
| run | `GAME run SCENE --inputs LOG`, then `GAME verify` | no mistakes, and both plays are identical |
| capture | `GAME capture SCENE --inputs LOG --tick N --out PNG` | the PNG is not one flat colour |
| logs | reads `.forjia/logs/forjia-*.log` | — |
| test | `cargo test` | no failure, and at least one test |
| build | `cargo build --release`, then a folder with the program and its files | `GAME check` inside that folder |

`measure` compiles a final build and times one picture. On a computer without a graphics card it
measures the processor, and says so.

## Files

| Path | What | Who writes it |
|---|---|---|
| `scenes/*.json` | Levels, all in one folder | `scene.*`, or by hand |
| `scenes/models`, `scenes/art`, `scenes/fonts` | `.glb`, `.png`, `.ttf` and `.otf` | `asset.import` |
| `sounds/`, `sounds.json` | FLAC files, and which event plays each | `asset.import`; the list by hand |
| `bindings.json`, `src/controls.rs` | What each action and axis is bound to, and their names in Rust | `input.map` |
| `src/scripts/*.rs`, `src/scripts.rs` | The rules, and the order they run | `script.add` |
| `src/lib.rs` | `State`, `check_scene`, sounds that last, forces and how the game ends | by hand |
| `inputs/*.json` | Input logs | by hand |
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
- A sound is heard only when `sounds.json` names it for an event or as music.

## scene.create and scene.add

- `--kind 3d` has a floor, a sun and gravity; `2d` a flat camera, a floor and gravity; `ui` only the
  camera.
- `--primitive`: `box`, `sphere`, `capsule`, `plane` (a thin box) and `light` (a lamp) add an entity;
  `camera` moves the only one of the scene. There is no cylinder: import a model.
- They are drawn but do not collide until they have `physics`.
- A `.png` becomes a sheet with one cell. For animations write its `cell` and `animations` by hand.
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
- Exit code 3 means that there is no graphics driver: on Linux install `mesa-vulkan-drivers`.

## build

- It makes a package for the computer it runs on, in `dist/<platform>/`. `arguments.txt` in it says which
  scene opens (`--scene`, `main` by default).
- It has no icon, signature or installer yet, and on Windows a console opens beside the game.
- Android: by hand; `forjia engine build --platform android` gives the steps. Web, iOS and consoles: not yet.

## Changing the engine's version

Write the new commit in the three `forja-*` lines of `Cargo.toml`, run `cargo update -p forja-cli`, then
`forjia engine test`. Keep it when the tests pass; the engine's roadmap and pull requests say what changed.
