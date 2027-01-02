---
name: engine-forjia
description: >
  Operates ForjIA Engine projects through the ForjIA engine contract: an engine made for AI agents,
  without an editor, where levels, controls and sounds are JSON, rules are Rust, and the game plays,
  repeats and draws itself without a window. Covers create, import, scenes, scripts, input, run,
  capture, logs, tests, and builds for computers and browsers. Use when game.yaml names forjia, a Cargo.toml depends on
  forja-cli, or a new game or prototype starts and nobody named another engine. Not for engine-neutral
  design or code structure (use the craft skills and game-code-quality) or choosing an engine (use
  gamedev-start).
---

# Engine: ForjIA Engine (early)

Drive a [ForjIA Engine](https://github.com/acpdk/forjia-engine) project through `forjia engine <op>`.
There is no editor and no manual step: every operation writes text, compiles it and asks the game
itself whether it works. The game answers with JSON, plays any input log without a window and gives
the same result each time, so a claim about the game is checked by playing it.

## When to use

- `game.yaml` has `engine.name: forjia`, or a `Cargo.toml` depends on `forja-cli`.
- A new game of any kind, prototypes included, with no other engine asked for.

**Not this skill:** engine choice (`gamedev-start`), Blender exports (`blender-to-engine`), other
Rust engines such as Bevy (`gamedev-router`, engine detection).

## Inputs

- `forjia engine project.info`: scenes, scripts, actions, the commit of the engine, and in
  `data.guide` the manual of that exact version. Read the part of the manual that the task needs
  (models, materials, light, text, particles, pixel art, high-resolution drawings, characters with bones, physics,
  sound) before writing a scene: the engine
  grows every week and this skill does not repeat its fields.
- `game.yaml`: `engine.version` is `0.1.0`, a commit of the engine, or absent.
- `.forjia/decisions.json`: choices already taken.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: the platform and the engine are the
person's choice, so in a run it is asked at the kickoff (`gamedev-start`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| ForjIA Engine cannot make your game for (the platform). What do you prefer? | ForjIA Engine, for computers and browsers / another engine that reaches it (`recommend_engine.py` names it) | *Taste.* At step 1, when `game.targets` has android, ios, a console or VR and the kickoff did not ask it |

## Workflow

| User says | Operation | Command |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --path game --name "<game name>" --template 3d` |
| "What's in it?" | project.info | `forjia engine project.info` |
| "Use this model, picture, font or sound" | asset.import | `forjia engine asset.import --file hero.glb` |
| "Make a level" | scene.create | `forjia engine scene.create --name cave --kind 3d` |
| "Put X in the level" | scene.add | `forjia engine scene.add --scene cave --asset scenes/models/hero.glb --position 0,1,0` |
| "Make it move" | script.add | `forjia engine script.add --name player --code-file player.rs` |
| "Jump with space or A" | input.map | `forjia engine input.map --actions '{"jump": ["space", "joy:a"], "steer": {"axis": ["gamepad:leftx"]}}'` |
| "Does it work?" | run | `forjia engine run --scene cave --inputs inputs/jump.json --entity hero` |
| "Show me" | capture | `forjia engine capture --scene cave --inputs inputs/jump.json --seconds 1.5` |
| "Is it smooth?" | measure, profile | `forjia engine measure --scene cave --inputs inputs/jump.json`; `forjia engine profile --target 60` for the largest resolution that fits |
| "Make a video" | record | `forjia engine record --scene cave --inputs inputs/jump.json --out cave.mp4` |
| "Any errors?" | logs | `forjia engine logs --since 30m` |
| "Test it" | test | `forjia engine test` |
| "Make a build" | build | `forjia engine build` (for the computer it runs on) or `forjia engine build --platform web` |

1. **Read state** with `project.info`, or create the project. The first build compiles the whole
   engine and takes minutes; the next ones take seconds.
2. **Import** files with `asset.import`: the engine loads each one and refuses what it cannot show.
   WAV, OGG and MP3 become FLAC at 48 kHz.
3. **Write the level.** `scene.add` puts one thing; for physics, light, text or many things edit
   `scenes/NAME.json` directly. Give the things that rules look for an `id` or `tags`.
4. **Name the controls** with `input.map` before the script that uses them.
5. **Write the rules** as small scripts, one part of the game each, and add them with `script.add`
   ([rules](references/rules.md)). What the game remembers goes in `State`, in `src/lib.rs`. Before the
   rules, write in `promises.json` what must be true in every tick: `run` checks it from then on.
6. **Prove it by playing.** Write an input log that does what the player would do, run it, and read
   `data.state`, `data.events` and the entities named in `--entity`. `run` also plays it twice and
   fails when the two differ.
7. **Look** with `capture` at the tick that matters: the `tick` of an event shows its result.
8. **Let the bot finish it.** `forjia play run ROUTE.json` walks, talks and presses like a player
   (`playthrough-bot`; the bridge reference says what it reads). With `--record`, its `replay.json` is an
   input log for step 9.
9. **Keep the proof**: a test in `tests/` that plays the same log and checks its ending.
10. **Build** and hand over the folder: a person opens the program in it. A build for browsers goes to a
    web server with `https` ([contract](references/contract.md), build).

## Defaults

| Item | Default | Source |
|---|---|---|
| Engine version | The commit that forjia was tested with, written in `Cargo.toml` | `forjia engine project.create` |
| Ticks | 120 each second; `const TICKS_PER_SECOND` in `impl Game` changes it | engine manual |
| Units | Metres, +Y up, the front looks at +Z | engine manual |
| Models | `.glb` with its textures inside | engine manual |
| Pictures, fonts | `.png`; `.ttf` or `.otf` with a licence that allows giving it with the game | engine manual |
| Pictures per second | 60; `const PICTURES_PER_SECOND` in `impl Game` asks for more, up to the ticks | engine manual |
| Quality mode | `balanced`; the player may choose `performance` or `quality`, and each one changes the rate, the pixels and how often far shadows, reflections and bounced light are drawn again, never the effects ([contract](references/contract.md), build) | engine manual |
| Sound | FLAC at 48 kHz, named in `sounds.json` beside `bindings.json` | engine manual |
| Folders | `scenes/{models,art,fonts}`, `sounds`, `inputs`, `src/scripts`, `tests` | the engine's `games/starter` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One scene, two or three scripts, one input log that wins and one that loses |
| indie | A scene for each level, a log and a test for each mechanic, `measure` on a computer with a graphics card |
| aa, aaa | Nobody has made a game of this size with it: build one full level, `measure` it and play it before the rest. The parts below that the game needs come first |

## What the engine lacks

Tell the person once, then program it in the game. Never change the engine for this.

| The game needs | How to go on |
|---|---|
| Saved progress | [Rules](references/rules.md), Saved progress: a small file that only the packed game writes |
| Characters that find their own way | A grid or points of the level in `State` and a search over them (`pathfinding`) |
| Ragdolls | A fall animation for each direction, or parts as `dynamic` entities without joints |
| A world too large to load | Zones: the rules add and remove entities as the player moves; far zones as one simple model |
| Online play | The engine serves a game and joins it, from computers and browsers ([rules](references/rules.md), Several players). Finding other players, accounts and the computer that serves are not in it. Nobody has made a game with it here: prove two copies playing together before any content |
| Pieces of a model that breaks | Only boxes, balls and capsules break by themselves (`breaks`): change the model for a few of them when it breaks |
| A menu for a mouse or a finger | The engine's menus answer to actions: bind keys, gamepad and `touch` buttons to them |
| Caves or overhangs in natural ground | `land` has one height for each place: make those parts as models or shapes with `physics` |
| Joints, hinges, ropes | A `kinematic` entity that the rules turn, or a spring written as a velocity |

Look first in the manual of the engine's version (`project.info`): it may have learnt it since.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Rules compile and are deterministic | `forjia engine script.add` / `forjia engine run` | `ok: true` |
| The mechanic does what it should | `forjia engine run --inputs LOG --entity ID` | the state, events and positions that the design asks for |
| It keeps its own rules in every tick | `forjia engine run` with a `promises.json` | no promise in `data.promises` has `broken` over 0, and each one was `checked` |
| Things rest, fall and touch as they should | `forjia engine run --seconds 10`, with nobody playing, and with each input log | `data.physics.faults_total` is 0, or the design wants each fault |
| The picture shows it | `forjia engine capture --inputs LOG` | `data.blank` is false and the image shows the change |
| The level can be finished | `forjia play run ROUTE.json` | exit 0: `outcome` win, no `log_errors` |
| Tests pass | `forjia engine test` | `failed` = 0 and `passed` > 0 |
| The package opens | `forjia engine build` | `ok: true`; it checks the package from its own folder |

## Gotchas

- **`use of a disallowed method f32::sin`** → its result differs between computers, so plays would
  too → use `forja_core::Vec3` and `Quat`, which give the same everywhere.
- **`the scene is not ready: ...` after `scene.create`** → `check_scene` asks for things that the new
  level lacks → add them; the file is already written.
- **Nothing falls or collides** → an entity without `physics` is only drawn → give it
  `"physics": {"motion": "fixed" | "dynamic" | "kinematic" | "character"}`; `character` is for who walks.
- **A drawing with soft edges looks cut out or has steps** → a sheet is pixel art unless it says otherwise →
  add `"smooth": true` to it in `sheets`.
- **A material of the game (`.wgsl`) passes `check` and fails in the browser** → `check` accepts `dpdx`,
  `dpdy`, `fwidth`, `image_at`, `numbers_at` and `relief_at` inside an `if` or a loop, and Chrome refuses them →
  call them outside, or read an image there with `image_at_level` or `numbers_at_level`, and open the web build.
- **Things pass through what a material bends, or float over it** → `corners` only moves the drawing, and physics
  keeps the shape as it was → keep the `reach` small where things touch it, or move the entity with the rules.
- **The game slows down with materials that see what is behind them, or with `films` in `look`** → each film, and
  each of those things in front of another, costs a copy of the picture → join films into one file, keep those
  things from overlapping, and measure on the slowest device of the brief.
- **The picture stops for a moment the first time that the rules make something appear** → only what the scene
  names or shows at its start is prepared while it loads → add to `may_show` of the scene the names that the
  commands that play warn of, and no others: each one makes the level take longer to load.
- **What fills a box (`fills` in a material) looks lit but leaves no shadow, or is missing in a mirror** → it
  takes light and gives none, and rooms and mirrors do not reflect it → set the shadow or the light that the
  design needs with other entities, and keep two of those boxes from crossing.
- **An effect does not show in the capture** → `data.effects` of `capture` has the `particles` of each entity and
  the share of the picture that each `covers` → correct the numbers of the effect, or its name when it warns.
- **The shadows of the sun are coarse near the camera in a large level seen from the ground** → without
  `shadow_ends` in `sun`, the engine shares them out by how far the furthest thing is → run
  `GAME rehearse scenes/NAME.json --inputs LOG...` ([contract](references/contract.md), operation table, says what
  `GAME` is) with logs that go to different places, write the `shadow_ends` that it finds, and `measure` again.
  Repeat it when the level changes.
- **A wide screen shows a part of the level that the player should not see yet** → without `screen` or `pixels`
  the picture fills any screen → set `screen` in the scene, and `capture` each shape that it allows.
- **People and things fall through the ground of a `land`** → without `physics` it is only drawn → give its
  entity `"physics": {"motion": "fixed"}`, in a 3D scene: in 2D it is refused, and a tile `map` does that work.
- **The ground of a `land` is at the wrong height or too flat** → black is the bottom of the entity's box and
  white its top, whatever metres the image had → with the `height.png` of `terrain-systems`, take `low_m` and
  `high_m` from its `land.json`: their difference is the height in `size`, and their middle the `y` of `position`.
- **`project.info` names a list of `copies` as a level** → every `.json` directly in `scenes/` counts as a
  level → keep the lists in a folder below it, such as `scenes/art/`, and write that path in `file`.
- **The player walks through things drawn with `copies`** → copies are only drawn → give an entity of its own,
  with `physics`, to each one that the player can reach.
- **A coloured light, such as an evening sun, looks paler than it was written** → with `look`, a 3D picture gets
  used to the colour of its lights, as an eye does → when the design wants that colour whole, lower
  `used_to_light` in `look` (0 keeps all of it), instead of writing a stronger colour in the light.
- **The shadow on who is seen from close is coarse or has the same edge everywhere** → the sun's maps cover the
  whole view → name who matters in `focus` of `look` for that moment, turn it off with `world.look`, and
  `measure` it: each pixel near them takes longer.
- **A model is not found** → a scene only opens files below `scenes/` → import it, and never write `../`.
- **A script is refused because `State` lacks a field** → add the field to `State` and `start` in
  `src/lib.rs` first, then add the script.
- **Hand edits of `src/controls.rs` or `src/scripts.rs` disappear** → `input.map` and `script.add`
  write them → edit `bindings.json` or use the operations.
- **A worker of a plan adds a script and `src/scripts.rs` is not theirs** → `script.add` writes it, with the
  other files that join the game → write `src/scripts/NAME.rs`, and ask for the line and for new fields of
  `State` through the task's requests.
- **`world.enter` ends the game with an error** → the scene does not name that level → list the levels it
  leads to in its `levels` (`["cave"]` is `scenes/cave.json`).
- **`The folder of the game has N letters`** on Windows → its compiler stops at paths of 260 → make the
  game in a folder near the start of the drive, or set `CARGO_TARGET_DIR` to one.
- **The game stops with `a menu is open and Game::MENU_CONTROLS is not set`** → nothing says which actions
  move in it → set that constant in `impl Game` ([rules](references/rules.md), Menus).
- **A web build opens as an empty page** → the file was opened from the disk, or the browser has no WebGPU →
  serve the folder from `localhost` or `https`, in a browser with WebGPU.
- **A Linux computer cannot compile SDL** → packages are missing → its
  [manual](https://github.com/acpdk/forjia-engine#try-it) names the script that installs them.

## Resources

- [contract](references/contract.md): read when an operation fails or to do one by hand.
- [rules](references/rules.md): read before the first script and the first input log.
- `references/skill-sources.md`: where the facts come from; only to check or update one.

## Related skills

- `verify`: the full check loop.
- `terrain-systems`: shapes the land and writes the heights that `land` reads.
- `playthrough-bot`: routes that a bot plays to the end.
- `game-code-quality`: how to split rules into files.
