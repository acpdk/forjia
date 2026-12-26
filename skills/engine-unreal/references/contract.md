# Unreal Engine 5: the twelve contract operations

Contents: access levels · headless command · operation table · Python editor scripts ·
asset.import (Interchange) · scene work · script.add · input.map · run · capture · logs · test ·
build · MCP routing

`UnrealEditor-Cmd` is the console editor: `<Engine>/Engine/Binaries/Win64/UnrealEditor-Cmd.exe`,
`<Engine>/Engine/Binaries/Linux/UnrealEditor-Cmd`, or on macOS the `UnrealEditor` binary inside
`UnrealEditor.app/Contents/MacOS/`. Always pass the absolute `.uproject` path first.

## Access levels

| Level | Used for | Notes |
|---|---|---|
| MCP | asset.import, scene.create, scene.add, script.add, capture, logs (plus Blueprints, materials, Niagara, PCG, MetaSounds, Sequencer, automation tests) | needs the editor open with the All Toolsets plugin (5.9) or EngineWire (5.0 to 5.8); forjia returns `route: mcp` and an `intent` |
| CLI | project.create, project.info, asset.import, run, test, build, logs; anything else through Python | `UnrealEditor-Cmd` with the Python commandlet; RunUAT for builds |
| Manual | first open of a new project, Epic account, Fab, platform SDKs | numbered steps, then a CLI check |

## Headless command

forjia adds these flags to every editor-side command:

```text
-unattended -nullrhi -nosplash -nosound -stdout -FullStdOutLogOutput
```

`-unattended` suppresses dialogs, `-nullrhi` starts no renderer (no GPU needed, nothing can be
captured), `-stdout -FullStdOutLogOutput` prints the log so forjia can scan it.

## Operation table

| Operation | forjia | Raw / API | Verified by |
|---|---|---|---|
| project.create | `project.create --path Game --name MyGame --version 5.9` | writes a Blueprint-only `.uproject` (`EngineAssociation`) + `Content/`, `Config/` | open once in the editor; `project.info` reads it |
| project.info | `project.info` | reads the `.uproject` and lists `Content/**/*.umap` | — |
| asset.import | `asset.import --file F --dest /Game/Path` | `UnrealEditor-Cmd P.uproject -run=pythonscript -script=import.py <headless flags>` (`AssetImportTask`, `automated`, `save`) | `FORJIA_RESULT` lists the asset paths; no `Error:` lines |
| scene.create | MCP, or Python | `unreal.LevelEditorSubsystem.new_level("/Game/Maps/Level01")` + save | `.umap` exists |
| scene.add | MCP, or Python | `unreal.EditorActorSubsystem.spawn_actor_from_object(asset, location)` + save level | actor listed by `get_all_level_actors()` |
| script.add | MCP Blueprint tools; C++ files + build | Blueprint: MCP; C++: write `Source/<Module>/...`, then `Build.bat`/`Build.sh` (`unreal-cpp-gameplay`) | compile succeeds |
| input.map | MCP or Python creating `InputAction`/`InputMappingContext` assets | Enhanced Input (`unreal-enhanced-input`) | assets exist and load |
| run | `run [--scene /Game/Maps/L] --seconds 20` | `UnrealEditor-Cmd P.uproject /Game/Maps/L -game <headless flags> -log` stopped after N s | no `Error:`/`Fatal` lines |
| capture | MCP screenshot / scene capture | rendered run: `UnrealEditor P.uproject /Game/Maps/L -game -RenderOffscreen -ExecCmds="HighResShot 1920x1080"` (writes under `Saved/Screenshots/`) | PNG exists, non-blank |
| logs | `logs` | reads `Saved/Logs/<Project>.log` | — |
| test | `test --suite Project` | `UnrealEditor-Cmd P.uproject -ExecCmds="Automation RunTests Project;Quit" -TestExit="Automation Test Queue Empty" -ReportExportPath=<dir> <headless flags>` | report JSON: failed = 0 |
| build | `build --platform windows --configuration Shipping [--out DIR]` | `RunUAT BuildCookRun -project=P.uproject -noP4 -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory=DIR -unattended -utf8output` | `BUILD SUCCESSFUL`, executable in DIR |

Notes on this table:

- forjia's test command uses `Automation RunTests <suite>;Quit` plus
  `-TestExit="Automation Test Queue Empty"`. Epic's page documents `Automation RunTest` (singular)
  with filters such as `MySet.MySubSet` or `Group:MyGroup`, and `-ReportExportPath`. Both console
  commands exist; the plural form with `-TestExit` is the one used across Epic's forums for
  command-line runs (common practice). If a run finds no tests, check the filter against the
  Session Frontend test names first, then retry with the singular form.
- `HighResShot` and `-RenderOffscreen` are common practice for rendered captures; check the output
  folder for the project's version.

## Python editor scripts

Requirements: Python Editor Script Plugin (and Editor Scripting Utilities) enabled. Two ways to run:

```bash
# headless commandlet, fast, no UI; the editor quits when the script ends
UnrealEditor-Cmd "/abs/Game/MyGame.uproject" -run=pythonscript -script="/abs/tools/build_level.py" -unattended -nullrhi -stdout
# full editor (opens UI), runs then quits
UnrealEditor "/abs/Game/MyGame.uproject" -ExecutePythonScript="/abs/tools/build_level.py"
```

Rules:

1. The commandlet does not load a level: load one first.
2. Print one `FORJIA_RESULT {json}` line at the end; forjia and the agent read only that.
3. Save explicitly (`unreal.EditorAssetLibrary.save_asset`, `LevelEditorSubsystem.save_current_level`).
4. Scripts in `Content/Python/init_unreal.py` run at every editor start; keep that file tiny.

Example (subsystem names exist in UE 5.x; check `help(unreal.LevelEditorSubsystem)` in the
editor's Python console for the installed version):

```python
import json
import unreal

level_path = "/Game/Maps/Level01"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if not unreal.EditorAssetLibrary.does_asset_exist(level_path):
    les.new_level(level_path)
les.load_level(level_path)

mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Cube")
actor = eas.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 50))
actor.set_actor_label("Crate_01")
saved = les.save_current_level()

print("FORJIA_RESULT " + json.dumps({"ok": bool(saved), "actor": actor.get_actor_label()}))
```

## asset.import (Interchange)

- forjia's script uses `unreal.AssetImportTask` with `automated=True`, `save=True`,
  `replace_existing=True`; in UE 5.x FBX and glTF go through the Interchange framework.
- Destination folders follow the project layout: `/Game/Characters/Hero`, `/Game/Props`,
  `/Game/Audio/SFX`.
- Units: Unreal uses centimetres and +Z up; export from Blender with `forjia export --engine unreal`.
- Re-import overwrites the asset; lock it first in a shared repository.
- Never copy `.uasset` files between projects in the file manager: use Asset Actions > Migrate.

## Scene work

- Prefer MCP actor tools in the open editor; use Python for batch edits (place 200 props, rename
  by rule).
- Levels: World Partition for open worlds; enable One File Per Actor so each actor is its own
  file under `__ExternalActors__` and two people can work in one level.
- After moving or renaming assets: right-click the folder > Fix Up Redirectors, then commit.

## script.add

- Blueprint-only projects: MCP Blueprint tools create classes, variables and graph nodes; verify by
  compiling the Blueprint (the tool's result or `Compile` in the editor) and reading the log.
- C++: code from `unreal-cpp-gameplay`; build with the editor closed:
  `<Engine>/Engine/Build/BatchFiles/Build.bat MyGameEditor Win64 Development -Project="/abs/MyGame.uproject" -WaitMutex`
  (Linux/macOS: `Build.sh`). A Blueprint-only project gains a module when the first C++ class is
  added from the editor (Tools > New C++ Class).

## input.map

Enhanced Input: Input Action assets (`IA_Jump`) and an Input Mapping Context (`IMC_Default`)
added to the local player subsystem at begin play. Create them through MCP or Python; the logic
side belongs to `unreal-enhanced-input`. Verify that the assets exist and load.

## run

`-game` runs the map as a game without the editor UI; forjia stops it after `--seconds` and
treats that as success when the log has no errors. For gameplay checks, prefer an automation or
functional test that ends by itself.

## capture

With `-nullrhi` nothing is drawn. Use the MCP scene-capture or screenshot tools in the open
editor, or a rendered run on a machine with a GPU. Open the PNG and describe it.

## logs

`Saved/Logs/<Project>.log` (older runs `<Project>-backup-<date>.log`). Lines look like
`LogCategory: Error: ...`; forjia picks up `Error`/`Warning` lines.

## test

Automation tests live in C++ (`IMPLEMENT_SIMPLE_AUTOMATION_TEST`), as functional test actors in
test maps, or as automation specs. Filters: test path prefix (`Project.`), `Group:Name`.
`-ReportExportPath` writes JSON plus HTML; forjia reads `index.json` (`succeeded`, `failed`).
`-ResumeRunTest` continues an interrupted run from the report.

## build

`RunUAT` is `<Engine>/Engine/Build/BatchFiles/RunUAT.bat` (Windows) or `RunUAT.sh`. Platform names:
`Win64`, `Linux`, `Mac`, `Android`, `IOS`. Configurations: `Development`, `Shipping`, `Test`,
`DebugGame`. Read `unreal-packaging` for cook errors, pak/IoStore and map lists.

## MCP routing

With `engine.access: [mcp, cli]` forjia answers the six MCP operations with `route: mcp`:

1. Make sure the editor is open and the server is running (`ModelContextProtocol.StartServer`;
   before 5.9, EngineWire: see the setup reference).
2. List the server's tools; pick the toolset matching `data.intent` (actor, level, asset import,
   Blueprint, material, screenshot, console/log).
3. Call it with `data.params`; verify with a read tool (list actors, read log).
4. Without a connected server: `forjia engine OP --access cli` or a Python script.

Cooked builds expose only tools marked `AIRuntimeCallable`; editor tools are not in packaged games.
