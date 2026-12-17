# O3DE: the twelve contract operations

Contents: access levels · o3de script · operation table · Editor Python bindings · prefabs and
levels · asset.import · script.add · input.map · run · capture · logs · test · build

Maturity: experimental. Commands below come from the O3DE documentation and source for 26.05;
the forjia backend could not run them in its own test suite. Verify each on the user's machine
and report the log.

## Access levels

| Level | Used for |
|---|---|
| MCP | none: O3DE has no official MCP server |
| CLI | project.create, project.info, asset.import, run, logs, test, build; scene work through `Editor --runpython` |
| Manual | input bindings, captures, first Project Manager setup, anything the Python bindings do not reach |

## o3de script

`<engine>/scripts/o3de.sh` (Linux) or `<engine>\scripts\o3de.bat` (Windows); forjia finds it as
`o3de`.

```bash
o3de.sh register --this-engine                               # once per engine install
o3de.sh create-project --project-path ~/games/MyGame --template-name DefaultProject
o3de.sh register --project-path ~/games/MyGame               # create-project registers by default
o3de.sh enable-gem --gem-name ScriptCanvas --project-path ~/games/MyGame
o3de.sh disable-gem --gem-name Twitch --project-path ~/games/MyGame
```

`enable-gem` adds the gem to `Code/enabled_gems.cmake` (per the CLI reference; project templates
also list gems in `project.json` `gem_names`). Reconfigure and rebuild afterwards.

## Operation table

| Operation | forjia | Raw | Verified by |
|---|---|---|---|
| project.create | `project.create --path P [--template DefaultProject]` | `o3de create-project --project-path P --template-name T` | exit 0, `project.json` exists |
| project.info | `project.info` | reads `project.json`, lists `Levels/**/*.prefab` | — |
| asset.import | `asset.import --file F` | copy to `P/Assets/`, `AssetProcessorBatch --project-path=P` | exit 0 (no failed jobs) |
| scene.create | manual in forjia | `Editor --runpython create_level.py --project-path=P` | `Levels/<Name>/<Name>.prefab` exists |
| scene.add | manual in forjia | `Editor --runpython add_entities.py --project-path=P` | entity in the saved prefab JSON |
| script.add | manual in forjia | Lua file + Lua Script component, Script Canvas graph, or C++ component + build | asset processes / build compiles |
| input.map | manual | `.inputbindings` asset (Asset Editor) + Input component | asset processes |
| run | `run --seconds 10` | `build/<os>/bin/profile/<Name>.GameLauncher -rhi=null`, stopped after N s | no error lines |
| capture | manual | viewport screenshot from the Editor | PNG non-blank |
| logs | `logs` | newest `P/user/log/*.log` | — |
| test | `test [--suite REGEX]` | `ctest --test-dir build/<os> -C profile [-R REGEX]` | exit 0 |
| build | `build [--configuration profile]` | `cmake --build build/<os> --target <Name>.GameLauncher --config profile` | exit 0 |

`build/<os>` is `build/windows`, `build/linux` or `build/mac`. First configure:
`cmake -B build/linux -S P -G "Ninja Multi-Config"` (forjia prints this step when the folder is
missing).

## Editor Python bindings

The `EditorPythonBindings` gem (enabled in `DefaultProject`) exposes the `azlmbr` module inside
the Editor. Interactive: Tools > Other > Python Console. From the command line (flags from the
Editor source, 26.05 development branch):

```bash
Editor --project-path=/abs/MyGame --runpython /abs/MyGame/Editor/Scripts/create_level.py \
       --runpythonargs "Level02" --skipWelcomeScreenDialog
```

- `--runpython` runs the `.py` given as the positional file argument (several files separated by
  `;`); `--runpythonargs` passes a space-separated argument string (`sys.argv`).
- `--autotest_mode` (or `-BatchMode`) suppresses interactive behaviour for automation; the Editor
  is a GUI app and still needs a display unless the renderer is set to null (`--rhi=null`; effect
  on Editor startup not verified).
- End scripts with `azlmbr.legacy.general.exit_no_prompt()` so the Editor quits (used by O3DE's
  own Python test tools).

Example (API names from the O3DE editor automation page; confirm in the Python Console's `?`
reference for the installed version):

```python
import sys
import azlmbr.bus as bus
import azlmbr.editor as editor
import azlmbr.legacy.general as general
from azlmbr.entity import EntityId

level = sys.argv[1] if len(sys.argv) > 1 else "Level01"
general.idle_enable(True)
general.create_level_no_prompt(level, 1024, 1, False)   # name, resolution, unit size, terrain
general.idle_wait(1.0)

root = editor.ToolsApplicationRequestBus(bus.Broadcast, "CreateNewEntity", EntityId())
editor.EditorEntityAPIBus(bus.Event, "SetName", root, "Spawn")
type_ids = editor.EditorComponentAPIBus(bus.Broadcast, "FindComponentTypeIds", ["Mesh"])
outcome = editor.EditorComponentAPIBus(bus.Broadcast, "AddComponentsOfType", root, type_ids)
if not outcome.IsSuccess():
    print("FORJIA_RESULT {\"ok\": false, \"message\": \"AddComponentsOfType failed\"}")

general.save_level()
print("FORJIA_RESULT {\"ok\": true, \"level\": \"%s\"}" % level)
general.exit_no_prompt()
```

`create_level_no_prompt` signatures changed across releases (a newer `create_level_at_path`
exists in the development branch); if the call fails, read the Python Console reference and adapt.

## Prefabs and levels

- Levels and prefabs are JSON `.prefab` files (`Levels/<Name>/<Name>.prefab`).
- Safe to change by hand: plain property values (numbers, strings, transforms) on existing
  components, after which you reload the level and read the log.
- Not safe by hand: adding entities or components, ids, type UUIDs, patches and instance links.
  Use the Editor or Python bindings for those.
- Procedural prefabs (generated from scene files by Asset Processor) are rebuilt on import; do not
  edit their output.

## asset.import

- Source files go into `Assets/` (or a gem's `Assets/`); Asset Processor writes products into
  `Cache/<platform>/`.
- Scene import settings live in a `.assetinfo` sidecar next to the source (edit in the Scene
  Settings window). 26.05 adds an option to auto-generate missing LODs on FBX import.
- `AssetProcessorBatch --platforms=pc --project-path=P` processes everything and exits 0 on
  success; failed jobs are listed in its log.

## script.add

- Lua: write `Scripts/<name>.lua`, add a Lua Script component to the entity (Python or Editor).
- Script Canvas: graphs are assets edited in the Script Canvas editor; manual for agents.
- C++: in 26.05 File > New Component scaffolds header and source and registers them with the
  build; then `forjia engine build`. Code style from `game-code-quality`.

## input.map

Input bindings are `.inputbindings` assets (StartingPointInput gem) mapping event names to keys and
gamepad inputs, used by an Input component on an entity. Create them in the Asset Editor; verify
that AssetProcessorBatch processes them without errors.

## run, capture, logs

- `run` needs `<Name>.GameLauncher` built; forjia uses `-rhi=null` so no GPU is needed and nothing
  is drawn.
- `capture` is manual: ask the user for a viewport screenshot, then check the PNG is not blank.
- Logs: `user/log/` in the project (Editor.log, Game.log, AP logs). Asset Processor job logs are
  also visible in the Asset Processor window.

## test and build

- Unit tests are C++ (AzTest/GoogleTest) registered with CTest; Editor Python tests run through
  O3DE's LyTestTools with `--runpythontest`. forjia runs CTest only.
- `build` targets `<Name>.GameLauncher` in `profile` by default; Editor target: `Editor`.
- Release packaging uses the Asset Bundler and a `release` build; follow the O3DE "packaging a
  project" docs for the installed version.
