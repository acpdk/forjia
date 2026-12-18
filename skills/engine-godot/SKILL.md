---
name: engine-godot
description: >
  Operates Godot 4 projects through the ForjIA engine contract: create, import, scenes, scripts,
  input, headless run, capture, logs, GUT or gdUnit4 tests and exports, plus safe edits of text
  .tscn and .tres files, @tool and post-import scripts, import suffixes and version-control
  setup. Use when game.yaml names Godot, or the user says "open it in Godot", "export the game",
  "import this model" or "the scene broke". Not for GDScript or engine API code (use
  godot-gdscript and the other godot-* skills) or choosing an engine (use gamedev-start).
---

# Engine: Godot 4

Drive a Godot 4 project from the command line through `forjia engine <op>`, so every change is
made the same way, checked headless and backed by a log, a capture or a test result. Godot is the
default engine for jam and indie scope: free, small, text-based scenes, and a full CLI.

## When to use

- `game.yaml` has `engine.name: godot`, or the folder holds a `project.godot`.
- The user wants to create a project, import art or audio, build a scene, map input, run, capture,
  test or export a Godot game.
- A scene or resource will not load after a file moved, an import looks wrong, or an export fails.

**Not this skill:** writing gameplay code and engine APIs (`godot-gdscript`, `godot-nodes-scenes`,
`godot-physics` and the rest listed in Related skills), moving files from Blender
(`blender-to-engine`), store uploads (`build-and-ship`).

## Inputs

- `game.yaml`: `engine.version` (keep the project's pinned version), `engine.language`
  (`gdscript` or `csharp`), `engine.access`, `game.targets`, `game.dims`.
- `project.godot`: `config/features` holds the real version (`PackedStringArray("4.8", ...)`);
  it wins over memory. Read it with `forjia engine project.info`.
- `export_presets.cfg` before any build; `addons/` to know which plugins exist.
- `.forjia/decisions.json`: choices already taken (2D or 3D and target platforms usually come
  from `gamedev-start`). Ask nothing technical; ask only the cards in Decision points.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Install Godot's export templates now (needed to make a playable build)? | Yes, for your exact Godot version (recommended: builds work right away) / later, when we make the first build | *Always*, at step 8 when the build reports no export template |
| Best look on desktop, or run everywhere including the web and weak computers? | Match the main target: richer lighting for desktop 3D, simpler for web and low-end 2D (recommended) / richer lighting everywhere, no web build / simpler lighting everywhere, runs on more devices | At step 2 when `targets` mixes desktop with web or low-end devices |
| Let the AI see your open Godot editor (godot-ai plugin)? | No: files and commands only (recommended: reproducible, nothing extra installed) / yes, add the plugin so the AI can inspect the running scene live | Before step 1 when the person works in the open editor and no access choice is recorded |

## Workflow

Map the user's request to contract operations; every command prints one JSON envelope.

| User says | Operation | Command |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --path game --name my-game --template 3d --version 4.8` |
| "What's in the project?" | project.info | `forjia engine project.info` |
| "Use this model/texture/sound" | asset.import | `forjia engine asset.import --file hero.glb` (copies to `res://assets/models/`, runs `--headless --import`) |
| "Make a level" | scene.create | `forjia engine scene.create --name level-01 --kind 3d` |
| "Put X in the level" | scene.add | `forjia engine scene.add --scene res://scenes/level-01.tscn --asset res://assets/models/hero.glb --position 0,0,0` |
| "Make it move / add logic" | script.add | `forjia engine script.add --path res://scripts/player.gd --code-file player.gd --scene res://scenes/player.tscn` |
| "Jump with space or A" | input.map | `forjia engine input.map --actions '{"jump": ["space", "joy:a"]}'` |
| "Does it run?" | run | `forjia engine run --scene res://scenes/level-01.tscn --seconds 5` |
| "Show me" | capture | `forjia engine capture --scene res://scenes/level-01.tscn --resolution 1280x720` |
| "Any errors?" | logs | `forjia engine logs --since 30m` |
| "Test it" | test | `forjia engine test --suite res://test` |
| "Make a build" | build | `forjia engine build --preset "Windows Desktop"` or `--platform linux` |

1. **Read state.** `forjia engine project.info`. If `version` differs from `game.yaml`, stop and
   report it; never upgrade silently.
2. **Create** only when no `project.godot` exists. Ask the look-or-reach card when it applies. Always pass `--version` from `game.yaml`
   (the toolkit default is older than the 4.8 baseline). Then copy `.gitattributes` and
   `.gitignore` from `env/` (see [project structure](references/project-structure.md)).
3. **Import** each file with `asset.import`; name 3D nodes with import suffixes in Blender
   (`-col`, `-colonly`, `-navmesh`, `-loop`) so collisions and loops come in without scripts.
4. **Build scenes** with `scene.create` and `scene.add`. For anything the CLI does not cover
   (signals, groups, sub-resources), edit the `.tscn` text by the rules in
   [contract](references/contract.md) or write an `@tool` / `--script` helper; never re-type
   uids by hand.
5. **Code.** Hand the code itself to `godot-gdscript` (or `godot-csharp`); apply it with
   `script.add`, which fails if the script does not compile.
6. **Input.** `input.map` writes `project.godot [input]`; then `godot-gdscript` reads it with
   `Input.is_action_pressed`.
7. **Verify** every change: `run` → `capture` (open the PNG) → `logs` → `test`. Hand off to
   `verify` for the full loop.
8. **Build** with an export preset; on "No export template" ask the export-templates card,
   then install templates (see [setup](references/setup.md)) and rerun.

Ask the editor-link card before adding the godot-ai plugin. With `mcp` in `engine.access` and
the godot-ai plugin connected, use its tools for live editor
inspection (selected node, running scene); keep using `forjia engine` for anything that must
be reproducible or run in CI.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version for new projects | Godot 4.8 stable; existing projects keep `config/features` | VERSION-SUPPORT baseline 2026-12-16 |
| Language | GDScript, static typing on; C# only when the user or team asks (needs the .NET build) | common practice |
| Renderer | Forward+ desktop 3D; Mobile for mobile/VR; Compatibility for web and low-end 2D | Godot docs, renderers |
| 3D exchange format | glTF 2.0 binary (`.glb`), 1 unit = 1 m, +Y up | Godot docs, importing 3D scenes |
| Physics tick | 60 Hz (`--fixed-fps 60` in headless runs) | Godot default physics ticks per second |
| Test framework | GUT in `addons/gut`, tests in `res://test` | `forjia engine test` detection order |
| Folders | `res://scenes`, `res://scripts`, `res://assets/{models,textures,audio}`, `res://test`, `res://addons` | common practice; see project structure |
| Line endings | LF for `.tscn .tres .gd .godot .cfg .import` | env/gitattributes/godot.gitattributes |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | GDScript only, one main scene plus a few sub-scenes, run + capture per change, export one desktop preset. |
| indie | Typed GDScript, scenes per entity, GUT tests on logic, export presets per target, LFS for art and audio. |
| aa | CI job per push (`--headless --import`, tests, export), custom Resources for data, post-import scripts for pipelines, profiler pass per milestone. |
| aaa | Everything above plus GDExtension/C++ modules where profiling demands, custom export templates, soak runs, platform-holder ports through partners (consoles are not in the public export templates). |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project opens headless | `godot --headless --path PROJECT --import` (run by `asset.import` and `project.create`) | exit 0, no `ERROR:` or `SCRIPT ERROR:` lines in `data.log` |
| Scene runs | `forjia engine run --seconds 5` | `ok: true`, exit 0 |
| Capture non-blank | `forjia engine capture` | PNG exists, `data.blank` is false, the image shows the change |
| Logs clean | `forjia engine logs --since 30m` | `errors` empty; warnings explained |
| Tests pass | `forjia engine test` | `failed` = 0 and `passed` > 0 for logic changes |
| Build exists | `forjia engine build --preset NAME` | `data.artifact` exists and size is plausible |

## Gotchas

- **Exit 0 although scripts failed** → Godot's exit code reflects only `quit()` → judge by the
  error lines in `data.log` and by test counts, never the exit code alone.
- **"No export template found"** → templates are not installed or do not match the editor
  version exactly → install the matching templates, rerun `build`.
- **Relative export path lands in the wrong place** → paths given to `--export-release` are
  relative to the folder with `project.godot`, and the target folder must exist → pass an
  absolute `--out` or let forjia create it.
- **Scene broken after moving files** → `.tscn` references by `uid://` and `res://`; moving
  outside the editor leaves stale paths → move inside the editor, or fix both the `uid` and
  `path` of the `ext_resource`, then `--import`; route deeper fixes to `godot-nodes-scenes`.
- **Hand-edited `.tscn` will not load** → duplicate ids, a node whose `parent` path does not
  exist, or `load_steps` wrong → use `scene.add`, or follow the edit rules in the contract
  reference; drop `load_steps` rather than guessing it.
- **Committed `.godot/`** → it is a regenerated import cache → keep it in `.gitignore`.
- **3.x code or snippets** → `KinematicBody`, `yield`, `export var` do not exist in 4.x →
  `godot-gdscript` has the porting table; never mix major versions.
- **Capture is black** → no `Camera3D` current, no light, or headless renderer → the capture uses
  `opengl3` with a display (xvfb-run on Linux CI); add a camera and a light with `scene.add`.
- **MCP plugin left listening** → community editor bridges usually open a local port without
  authentication → keep it bound to 127.0.0.1, never forward it, and disable the plugin when not
  in use.

## Explain to the user

"I set up the game in Godot, a free engine that saves scenes as readable text, so every change is
easy to review and undo. After each change I start the game without a window, take a screenshot
and read the error log, so you only see work that actually runs."

## Resources

- [contract](references/contract.md): read before running any operation by hand, editing `.tscn`
  or `.tres`, writing `@tool` or post-import scripts, or when a forjia command fails.
- [setup](references/setup.md): read when installing Godot, export templates, GUT, gdUnit4 or
  the godot-ai MCP plugin, or setting project settings for AI work.
- [project structure](references/project-structure.md): read when creating a project, adding
  folders, naming files or setting up Git and LFS.

## Related skills

- `godot-gdscript`: GDScript language, typing, await, 3.x porting.
- `godot-csharp`: C# and .NET projects.
- `godot-nodes-scenes`: scene tree structure, instancing, autoloads, broken paths and uids.
- `godot-signals-groups`: signals, event buses, groups.
- `godot-resources`: custom Resources and `.tres` data.
- `godot-2d-movement`, `godot-physics`, `godot-3d-essentials`: movement, bodies, 3D setup.
- `godot-tilemap`, `godot-ui-control`, `godot-animation`, `godot-audio`, `godot-shaders`:
  their APIs.
- `godot-multiplayer`: networking.
- `godot-export`: presets, web headers, Android signing in depth.
- `godot-gdscript-headless-testing`: a test runner without addons, CI jobs.
- `verify`: the full check loop; `blender-to-engine`: exports into this project;
  `build-and-ship`: release builds and stores; `game-code-quality`: code structure rules.
- `decision-cards`: how every question here is asked.

## Sources

- Godot command line reference (`--headless`, `--import`, `--export-release`, `-s`, `--check-only`,
  `--quit-after`, `--fixed-fps`, `--write-movie`): https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Import configuration and `EditorScenePostImport`: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/import_configuration.html
- Node type customization with name suffixes: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html
- TSCN file format: https://docs.godotengine.org/en/stable/engine_details/file_formats/tscn.html
- Version baseline: awesome-gamedev-agent-skills `docs/VERSION-SUPPORT.md` (Apache-2.0).
- GUT: https://github.com/bitwes/Gut · gdUnit4: https://github.com/MikeSchulze/gdUnit4 ·
  godot-ai: https://github.com/hi-godot/godot-ai
- Last verified 2026-12-17.
