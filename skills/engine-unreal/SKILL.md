---
name: engine-unreal
description: >
  Operates Unreal Engine 5 projects through the ForjIA engine contract without an editor window:
  Python editor scripts and UnrealEditor-Cmd commandlets (actors, Blueprints, materials, levels),
  the built-in Unreal MCP only in guided mode with the editor open, automation tests and RunUAT
  BuildCookRun, plus Interchange import and Git LFS locking for binary .uasset files. Use when
  game.yaml names Unreal, or the user says "open it in Unreal", "package the game" or "connect the
  agent to Unreal". Not for Blueprint or C++ gameplay logic (use unreal-blueprints,
  unreal-cpp-gameplay) or choosing an engine (use gamedev-start).
---

# Engine: Unreal Engine 5

Drive an Unreal project through `forjia engine <op>`: Python scripts and commandlets run by
`UnrealEditor-Cmd` for every change, without a window, and RunUAT for builds. The editor's own MCP
server is for guided mode only, when a person keeps the editor open. Unreal assets are binary, so
they change only through the engine (Python or MCP), never as files. Installing Unreal and signing
in to the Epic account are one-time preparation before the run (`forjia setup plan` lists them).

## When to use

- `game.yaml` has `engine.name: unreal`, or the folder holds a `.uproject`.
- The user wants to create a project, import content, build levels, script, test or package an
  Unreal game, or connect an agent to the Unreal editor.
- Binary asset conflicts, a packaged build that fails, or MCP connection problems.

**Not this skill:** Blueprint graphs (`unreal-blueprints`), C++ gameplay (`unreal-cpp-gameplay`),
Enhanced Input assets (`unreal-enhanced-input`), AI (`unreal-behavior-trees`), Niagara effects
(`unreal-niagara`), packaging in depth (`unreal-packaging`), Blender exports (`blender-to-engine`).

## Inputs

- `game.yaml`: `engine.version` (keep it; content saved by a newer engine does not open in an
  older one), `engine.language` (`blueprint` or `cpp`), `engine.access`, `game.targets`.
- `<Project>.uproject`: `EngineAssociation`, `Modules` (C++ or Blueprint-only), `Plugins`.
  Read with `forjia engine project.info`.
- `host` in `game.yaml`: Unreal needs a strong machine (common practice: 32 GB RAM, 8 GB VRAM
  and an SSD for comfortable 5.x editing); warn when the host is below it.
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points.
  Account steps (Epic account, Fab, console SDKs) go to the person as numbered steps.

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
| Let the AI work inside your open Unreal editor (built-in MCP, experimental)? | No: Python scripts through UnrealEditor-Cmd with the editor closed (recommended: no window, runs alone and in CI) / yes, enable the All Toolsets plugin so levels and Blueprints change live while you watch | At step 3 in guided mode; one-shot runs never ask and use the headless route |
| Your computer is below what Unreal needs for comfortable editing: what now? | Keep Unreal and accept a slower editor (recommended when the project already exists) / switch engine with `gamedev-start` / move the project to a stronger computer | At step 1 when the host is below 32 GB RAM or 8 GB VRAM |

## Workflow

| User says | Operation | Command (MCP first when `engine.access` starts with `mcp`) |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --path Game --name MyGame --version 5.9` (Blueprint-only), then open once in the editor |
| "What's in it?" | project.info | `forjia engine project.info` |
| "Use this model/texture/sound" | asset.import | MCP route, or `forjia engine asset.import --file hero.fbx --dest /Game/Characters/Hero` (Python commandlet) |
| "Make a level" | scene.create | MCP route, or a Python script (contract reference) |
| "Put X in the level" | scene.add | MCP route, or a Python script |
| "Add logic" | script.add | MCP Blueprint tools, or C++ via `unreal-cpp-gameplay` and a build |
| "Jump with space or A" | input.map | Enhanced Input assets via MCP or Python (`unreal-enhanced-input`) |
| "Does it run?" | run | `forjia engine run --scene /Game/Maps/Level01 --seconds 20` |
| "Show me" | capture | MCP screenshot/scene-capture tools, or `HighResShot` in a rendered run |
| "Any errors?" | logs | `forjia engine logs` or the MCP console/log tools |
| "Test it" | test | `forjia engine test --suite Project` |
| "Package it" | build | `forjia engine build --platform windows --configuration Shipping` |

1. **Read state.** `forjia engine project.info`. Version mismatch with `game.yaml` → stop.
   If the host is below the machine in Inputs, ask the weak-computer card.
2. **Set up version control first** (see [project structure](references/project-structure.md)):
   LFS, `lockable` `.uasset`/`.umap`, One File Per Actor for shared levels.
3. **Connect MCP** only in guided mode, when the editor is open and the editor-link card said yes (see
   [setup](references/setup.md)): enable the All
   Toolsets plugin; the server listens on `http://127.0.0.1:8000/mcp`.
4. **Lock before editing** a shared asset: `git lfs lock Content/Maps/Level01.umap`.
5. **Import** through Interchange (MCP or the Python commandlet); never copy `.uasset` files
   between projects by hand (use Migrate in the editor).
6. **Build levels and Blueprints** with a Python script using the `unreal` module (contract
   reference), run by `UnrealEditor-Cmd -run=pythonscript`; MCP tools in guided mode.
7. **C++**: hand code to `unreal-cpp-gameplay`; compile with the editor closed or Live Coding.
8. **Verify**: run → capture → logs → tests; hand off to `verify`. Then unlock and commit.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version for new projects | Unreal Engine 5.9; existing projects keep `EngineAssociation` | VERSION-SUPPORT baseline 2026-12-16 |
| Project type | Blueprint-only for jam/indie; add C++ modules when profiling or systems need it | common practice |
| MCP | built-in Unreal MCP (experimental), loopback `127.0.0.1:8000/mcp`, Streamable HTTP or SSE | Epic, Unreal MCP in Unreal Editor (5.9) |
| Python | Python Editor Script Plugin (embedded Python 3.11.8) + Editor Scripting Utilities | Epic, scripting the editor using Python |
| Import | Interchange (FBX, glTF), 1 unit = 1 cm, +Z up | Unreal units convention |
| Asset names | `SM_`, `SK_`, `T_`, `M_`, `MI_`, `BP_`, `NS_`, `IA_`, `IMC_` prefixes | Epic recommended asset naming |
| Shared levels | World Partition + One File Per Actor | Epic, World Partition |
| Builds | `Development` for tests, `Shipping` for release | RunUAT configurations |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Blueprint-only, template project, one map, MCP for edits, package one desktop build. |
| indie | Prefix naming, folders per feature, automation tests for core rules, LFS with locking, Python scripts for repeated imports. |
| aa | C++ core with Blueprint content, World Partition + One File Per Actor, CI with commandlet tests and BuildCookRun, Data Assets/Tables for tuning. |
| aaa | Source-built engine, Perforce or large-scale Git with locking, Horde/CI farms, Gauntlet tests, console SDKs through platform-holder access, performance budgets per platform. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project opens headless | `UnrealEditor-Cmd <uproject> -run=pythonscript -script=<smoke.py> -unattended -nullrhi -stdout` | exit 0; no `Error:` lines in the log |
| Game runs | `forjia engine run --seconds 20` | `ok: true`; no `Error:` / `Fatal` lines |
| Capture non-blank | MCP screenshot or `HighResShot` | PNG exists, not a flat colour, shows the change |
| Logs clean | `forjia engine logs` | no errors; warnings explained |
| Tests pass | `forjia engine test --suite Project` | `failed` = 0 in the report |
| Package exists | `forjia engine build --platform P` | `BUILD SUCCESSFUL`; archive folder holds the executable |

## Gotchas

- **Binary asset edited by two people** → `.uasset`/`.umap` cannot be merged → `git lfs lock`
  before editing; one owner per level file; One File Per Actor for shared levels.
- **Python commandlet sees no level** → the commandlet does not load levels automatically →
  load the map at the top of the script.
- **Unreal MCP not reachable** → editor closed, plugin All Toolsets disabled, server stopped,
  or another app on port 8000 → open the editor, enable the plugin, run
  `ModelContextProtocol.StartServer 8001` and update the client URL.
- **Exposing the MCP server** → it has no authentication layer and any local process or allowed
  browser origin can call it → never set the bind address to `any`, never add wide allowed
  origins, never forward the port; stop it with `ModelContextProtocol.StopServer` when idle.
- **`-nullrhi` capture is black** → no renderer → capture with MCP in the open editor or a
  rendered run (`-RenderOffscreen` on a GPU machine).
- **Content saved in a newer engine** → older editors refuse it → never open the project with a
  newer version without the user's agreement; keep `EngineAssociation` pinned.
- **Moved assets break references** → leftover redirectors → move in the Content Browser, then
  Fix Up Redirectors before committing.
- **C++ will not compile with the editor open** → Live Coding owns the binaries → close the
  editor for a full build, or use Live Coding for body-only changes.
- **Packaged game black screen or missing map** → map not in the cook list → `unreal-packaging`.

## Explain to the user

"Unreal saves its content as binary files that only the engine can safely change, so I work
through Unreal's own assistant connection inside the editor and through scripts Unreal runs
itself. Before editing a shared level I lock it so nobody else's work is overwritten, and every
change is checked with a run, a screenshot and the log."

## Resources

- [contract](references/contract.md): read before any operation by hand, writing Python editor
  scripts, running commandlets, tests or BuildCookRun, or when a forjia command fails.
- [setup](references/setup.md): read when installing Unreal, enabling plugins, connecting MCP
  clients or setting project settings.
- [project structure](references/project-structure.md): read when creating a project, naming
  assets, configuring Git LFS and locking, or splitting levels.

## Related skills

- `unreal-blueprints`: Blueprint classes, graphs, casting, interfaces, dispatchers.
- `unreal-cpp-gameplay`: C++ reflection, Gameplay Framework, Build.cs, command-line compiles.
- `unreal-enhanced-input`: Input Actions and Mapping Contexts.
- `unreal-behavior-trees`: NPC AI with Behavior Trees, EQS, StateTree.
- `unreal-niagara`: VFX systems.
- `unreal-materials`: master materials, instances and material budgets.
- `unreal-packaging`: cooking, pak/IoStore, BuildCookRun failures.
- `verify`, `blender-to-engine`, `build-and-ship`, `game-code-quality`.
- `decision-cards`: how every question here is asked.

## Sources

- Unreal MCP in Unreal Editor (5.9, experimental): https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor
- Scripting the Unreal Editor using Python: https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python
- Run automation tests: https://dev.epicgames.com/documentation/en-us/unreal-engine/run-automation-tests-in-unreal-engine
- Recommended asset naming conventions: https://dev.epicgames.com/documentation/en-us/unreal-engine/recommended-asset-naming-conventions-in-unreal-engine-projects
- Version baseline: awesome-gamedev-agent-skills `docs/VERSION-SUPPORT.md` (Apache-2.0).
- Last verified 2026-12-17.
