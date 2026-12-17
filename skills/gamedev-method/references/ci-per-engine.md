# CI per engine

Contents: principles, common steps, Godot, Unity, Unreal, O3DE, what CI cannot check.

## Principles

- **One local command reproduces each level** (`scripts/ci.sh fast`, `scripts/ci.sh full`, or a
  `Makefile`); the CI workflow only calls it. Checks live in the command, not in the YAML.
- **fast**: every PR, minutes. **full**: nightly, on demand, and on PRs that touch saves,
  settings, netcode, build or CI files.
- Workflows: minimal permissions (`contents: read`), actions pinned by commit SHA, a timeout and
  a concurrency group on every job, no secrets exposed to PRs from forks.
- Engine version pinned in CI exactly as in `game.yaml`.
- A check that only warns never fails the build; a check that fails is never skipped silently.

## Common steps (every engine)

| Step | Command | Level |
|---|---|---|
| `game.yaml` valid | `forjia project validate` | fast |
| Asset names | `python <skills>/asset-conventions/scripts/check_names.py ASSET_DIRS --engine ENGINE` | fast |
| Asset content | `forjia asset check ASSET_DIRS --strict` | fast |
| Code size limits | `python <skills>/game-code-quality/scripts/check_code_size.py SRC --baseline .forjia/code-size-baseline.json` | fast |
| Debt list | `python <skills>/gamedev-method/scripts/check_debt.py docs/debt.md` | fast |
| Budgets | `forjia budget` (add `--build PATH` after a build) | full |
| Build for each target | `forjia engine build --platform P --configuration release` | full |
| Secrets scan | a secret scanner such as gitleaks | full |

`<skills>` is where the ForjIA skills are installed (or copy the scripts into `tools/`).

## Godot

- Import once on a clean checkout: `godot --headless --import` (or open the editor once), so
  scripts referencing imported resources load.
- Unit tests with GUT: `forjia engine test`, or directly
  `godot --headless -s addons/gut/gut_cmdln.gd -gdir=res://tests -gexit`.
- Lint and format GDScript with gdtoolkit: `gdlint` and `gdformat --check`.
- Export: `forjia engine build --platform linux --preset "Linux"` (export templates installed
  for the pinned version; presets in `export_presets.cfg`).

## Unity

- Tests: `forjia engine test`, or
  `Unity -batchmode -projectPath . -runTests -testPlatform EditMode -testResults results.xml -logFile -`
  (do not add `-quit` with `-runTests`). Run `PlayMode` in the full level.
- CI runners need a Unity licence activation; GameCI documents the GitHub Actions setup.
- Enable Roslyn analyzers in the project; treat compiler warnings in your assemblies as errors.
- Build: `forjia engine build --platform windows --configuration release` (a static build method
  called with `-executeMethod`).

## Unreal

- Automation tests: `forjia engine test`, or
  `UnrealEditor-Cmd PROJECT.uproject -ExecCmds="Automation RunTests PROJECT; Quit" -unattended -nullrhi -nosplash -log -testexit="Automation Test Queue Empty"`.
- C++ compiles in CI for every PR that changes `Source/`; warnings as errors in game modules.
- Packaging (full level): `RunUAT BuildCookRun -project=PROJECT.uproject -platform=Win64 -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory=OUT`
  (`forjia engine build` wraps it).
- Large content: cache derived data between runs; never commit `DerivedDataCache/`.

## O3DE

- Assets: `AssetProcessorBatch` must finish without errors (`forjia engine asset.import`).
- Tests: the project's CTest / pytest suites through `forjia engine test`.

## What CI cannot check

CI machines usually have no GPU and no audio device. Rendering correctness, frame times, shader
compilation stutter, audio glitches and controller feel are validated on the reference hardware
from the game sheet, by the agent on the person's machine (when connected) or by the person
following numbered steps. The PR says which of these was done and where.
