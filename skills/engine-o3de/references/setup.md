# O3DE: install, gems and settings for AI work

Contents: install · register · build toolchain · gems · editor settings · CI machine · checks

## Install

All platforms are manual in `env/tools.yaml`: download the installer or package from
https://o3de.org/download/.

- Windows: installer for 26.05.0.
- Linux: `.deb` package or the source tree from GitHub (`o3de/o3de`, tag for 26.05.0).
- macOS: ARM64 support is preliminary in 26.05; do not promise a macOS workflow.

Then run the Project Manager once; it registers the engine and installs Python dependencies.

## Register

```bash
<engine>/scripts/o3de.sh register --this-engine
```

(`o3de.bat` on Windows.) `forjia env detect` must then find `o3de`.

## Build toolchain

Needed for every project with C++ (`DefaultProject`) and to obtain `AssetProcessorBatch`/`Editor`
from a source engine.

| OS | Toolchain (26.05) |
|---|---|
| Windows | Visual Studio 2026 (C++ desktop workload) |
| Linux | Clang 17–20 (minimum 14 in 26.05, rising to 18 next release), Ninja |
| All | CMake: the bundled 4.2.3 is the default from the Project Manager |

`ScriptOnlyProject` avoids compiling C++ when the installer ships prebuilt binaries; gameplay then
uses Lua or Script Canvas.

## Gems

Enable with `o3de.sh enable-gem --gem-name NAME --project-path P`, then reconfigure and rebuild.

| Gem | When |
|---|---|
| EditorPythonBindings | always (agent scene work); in `DefaultProject` |
| ScriptCanvas | visual-script gameplay (Lua scripts use the Lua Script component from the default gem set) |
| PhysX 5 | physics (PhysX 4 is deprecated; `upgrade-physx-gem` converts old projects) |
| SkyAtmosphere | moved to its own gem in 26.05; enable if levels use it |
| Open Particle System | preview in 26.05, not for production |

## Editor settings

- Keep the Python Console available (Tools > Other > Python Console) for checking binding names.
- Put project scripts in `<project>/Editor/Scripts` so they appear in Tools > Other > Python Scripts.
- Set the Asset Processor to process in the background; read failed jobs after each import.

## MCP

No official MCP server exists. Do not install unknown editor bridges; if one is used for an
experiment, keep it on loopback and disable it afterwards.

## CI machine

- Linux runner with Clang, Ninja, CMake, and the engine (SDK or source).
- `cmake -B build/linux -S P -G "Ninja Multi-Config"`, `cmake --build build/linux --target <Name>.GameLauncher --config profile`,
  `AssetProcessorBatch --platforms=pc --project-path=P`, `ctest --test-dir build/linux -C profile`.
- Cache `build/` and `Cache/` between runs.

## Checks

- `forjia env detect` lists `o3de`.
- `forjia engine project.info` reads `project.json`.
- `forjia engine asset.import` returns exit 3 with a hint if `AssetProcessorBatch` is missing.
