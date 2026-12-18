---
name: engine-o3de
description: >
  Operates Open 3D Engine (O3DE) 26.05 projects through the ForjIA engine contract: the o3de
  project CLI, AssetProcessorBatch, Editor Python bindings (azlmbr), JSON prefabs and levels,
  CMake builds and CTest, with maturity marked experimental. Use when game.yaml names O3DE, or
  the user asks for an open-source Apache-licensed 3D engine, "register the project" or "process
  assets". Not for engine-neutral design or code structure (use the craft skills and
  game-code-quality) or choosing an engine (use gamedev-start).
---

# Engine: O3DE (experimental)

Drive an O3DE project through `forjia engine <op>`: the `o3de` script for projects and gems,
`AssetProcessorBatch` for assets, CMake for builds, CTest for tests, and Editor Python bindings
for scene work. Maturity in ForjIA: **experimental**. The community is small, there are no
vendored O3DE coding skills and no official MCP server, so every step is checked against the
docs of the installed version and verified by a log.

## When to use

- `game.yaml` has `engine.name: o3de`, or the folder holds a `project.json` with `"engine"` and a
  `Gem/` folder.
- The user wants a fully open-source (Apache-2.0) AAA-capable 3D engine, robotics or simulation
  work, or already has an O3DE project.

**Not this skill:** engine choice (`gamedev-start` explains the trade-offs and warns that O3DE has
fewer tutorials and plugins), game design (craft skills), Blender exports (`blender-to-engine`).

## Inputs

- `game.yaml`: `engine.version` (keep it), `engine.language` (`cpp`, `lua` or `scriptcanvas`),
  `engine.access`.
- `project.json`: project name, `gem_names`, engine name. The engine version is in the engine's
  own `engine.json`; `forjia engine project.info` may report the engine name instead of a version,
  so confirm with `o3de.sh` / the Project Manager.
- `host`: O3DE needs a strong machine and a C++ toolchain for any project with code (VS 2026 or
  Clang 17–20 in 26.05, CMake, Ninja).
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points;
  installs that need admin rights always get a card first.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| O3DE needs a C++ compiler for game code: install it or stay script-only? | Install the compiler and build tools (recommended: every feature works; large install with admin rights) / script-only project: Lua or Script Canvas, nothing to install | *Always*, at step 2 when no C++ toolchain is found |
| Do you want to read and tweak the game logic yourself? | Script Canvas: visual blocks you can open in the Editor (recommended if you want to tweak) / Lua: short text files the AI writes / C++ components: fastest, needs the compiler and a build | At step 2 for jam or indie when `engine.language` is not set |

## Workflow

| User says | Operation | Command |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --path Game --template DefaultProject` (or `ScriptOnlyProject` for no C++) |
| "What's in it?" | project.info | `forjia engine project.info` |
| "Use this model/texture" | asset.import | `forjia engine asset.import --file hero.fbx` (copy into `Assets/`, run AssetProcessorBatch) |
| "Make a level" | scene.create | Editor Python script (contract reference); levels are `.prefab` JSON under `Levels/` |
| "Put X in the level" | scene.add | Editor Python script (`azlmbr.editor` buses) |
| "Add logic" | script.add | Lua or Script Canvas component, or C++ component (Editor File > New Component in 26.05) + build |
| "Jump with space or A" | input.map | manual: `.inputbindings` asset in the Asset Editor (contract reference) |
| "Does it run?" | run | `forjia engine run --seconds 10` (needs a built GameLauncher) |
| "Show me" | capture | manual: the user saves a viewport screenshot; the agent checks the PNG |
| "Any errors?" | logs | `forjia engine logs` (newest `user/log/*.log`) |
| "Test it" | test | `forjia engine test --suite NAME` (CTest) |
| "Make a build" | build | `forjia engine build --configuration profile` (GameLauncher) |

1. **Read state.** `forjia engine project.info`; confirm the engine version (Project Manager or
   `engine.json`). Mismatch → stop.
2. **Create and register** the project (ask the compiler card and, for jam or indie, the
   logic card first); enable gems with `o3de.sh enable-gem` (contract
   reference). Keep `EditorPythonBindings` enabled (it is in `DefaultProject`).
3. **Configure and build once** (`cmake -B build/<os> -S . -G "Ninja Multi-Config"` then
   `forjia engine build`); the Editor and AssetProcessorBatch come from that build or the SDK.
4. **Assets**: copy into `Assets/`, run `asset.import`; read the Asset Processor log for every
   failed job.
5. **Scenes**: Editor Python scripts or the Editor; prefabs are JSON, but edit them through the
   Editor or Python, not by hand, because entity ids and component type ids must stay consistent.
6. **Verify**: AssetProcessorBatch exit 0 → build → run → logs → CTest; hand off to `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version | O3DE 26.05.0; existing projects keep their engine | O3DE 26.05 release notes |
| Template | `DefaultProject` (C++), `ScriptOnlyProject` when no compiler is available, `MinimalProject` for tests | O3DE Templates folder |
| Build configuration | `profile` for daily work, `release` for shipping | O3DE build docs |
| Generator | `Ninja Multi-Config`; bundled CMake 4.2.3 preferred from the Project Manager | O3DE 26.05 release notes |
| Physics | PhysX 5 (PhysX 4 deprecated in 26.05) | O3DE 26.05 release notes |
| Scripting | Script Canvas or Lua for jam/indie; C++ components for systems | common practice |
| Import | FBX or glTF in `Assets/`, processed by Asset Processor; `.assetinfo` sidecar holds settings | O3DE docs, Scene Settings |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Not recommended: setup and build time eat the jam. Suggest Godot. |
| indie | ScriptOnlyProject or DefaultProject, Script Canvas/Lua gameplay, AssetProcessorBatch in every change, one desktop target. |
| aa | C++ gems per system, CTest in CI, Asset Bundler for release, custom asset builders when pipelines need them. |
| aaa | Engine fork or pinned engine source, dedicated build farm, platform ports by the team (console support is not public); budget for engine engineers. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Assets process | `AssetProcessorBatch --project-path=P` (via `asset.import`) | exit 0, no failed jobs |
| Project builds | `forjia engine build` | exit 0; `<Name>.GameLauncher` exists |
| Game runs | `forjia engine run --seconds 10` | no error lines |
| Capture non-blank | manual screenshot | PNG exists, not a flat colour, shows the change |
| Logs clean | `forjia engine logs` | no errors; warnings explained |
| Tests pass | `forjia engine test` | CTest exit 0 |

## Gotchas

- **AssetProcessorBatch not found** → the project has not been built and no SDK binaries match →
  build `profile` once or install the SDK; forjia exits 3 with the hint.
- **Gem enabled but nothing changes** → gems need a CMake reconfigure and rebuild → rerun the
  configure step and `forjia engine build`.
- **Hand-edited `.prefab` JSON fails to load** → entity and component ids or type UUIDs broken →
  edit through the Editor or Python bindings; keep JSON edits to plain values and reload to check.
- **`run` returns manual steps** → no GameLauncher built yet → `forjia engine build` first.
- **Old tutorials** → many pages target Lumberyard or early O3DE (`azlmbr.legacy` APIs, PhysX 4)
  → prefer the docs for the installed version; mark anything not verified.
- **Python call does nothing** → no level loaded; most bindings need an open level → open or create
  a level first in the script.
- **MCP** → O3DE has no official MCP server; do not install unknown bridges with editor-wide
  access; work through the CLI and Python, and keep any experimental bridge on loopback only.

## Explain to the user

"O3DE is a free, fully open-source 3D engine. It is powerful but younger and less documented than
Unreal or Unity, so I check every step with its own tools: the asset processor, a build and a
test run. If you want the smoothest path for a small team, Godot or Unreal are safer choices."

## Resources

- [contract](references/contract.md): read before any operation by hand, writing Editor Python
  scripts, editing prefabs, building or testing, or when a forjia command fails.
- [setup](references/setup.md): read when installing O3DE, registering the engine, enabling gems
  or preparing a CI machine.
- [project structure](references/project-structure.md): read when creating a project, naming
  files or configuring Git and LFS.

## Related skills

- `gamedev-start`: engine choice and the experimental warning.
- `game-code-quality`: C++ and Lua structure rules (no O3DE-specific coding skills are vendored).
- `verify`, `blender-to-engine`, `build-and-ship`, `performance-budgets`.
- `decision-cards`: how every question here is asked.

## Sources

- O3DE 26.05.0 release notes: https://docs.o3de.org/docs/release-notes/2605-0-release-notes/
- o3de CLI reference: https://docs.o3de.org/docs/user-guide/project-config/cli-reference/
- Asset Processor Batch: https://docs.o3de.org/docs/user-guide/assets/asset-processor/asset-processor-batch/
- Editor automation with the Python Editor Bindings gem: https://docs.o3de.org/docs/user-guide/editor/editor-automation/
- Editor command-line options (`--runpython`, `--runpythonargs`, `--project-path`): O3DE source
  `Code/Editor/CryEdit.cpp` (development branch), https://github.com/o3de/o3de
- Last verified 2026-12-17.
