# Tests with real editors and a full game run

CI has no Unity or Unreal licence, no GPU and no model time. The maintainer has used both engines and
they work on a par with Godot; these runs add a report, operation by operation, that anyone can
repeat on their own computer. They are for the debt rows D2 (engine operations against real editors),
D31 (the Unity and Unreal bot bridges compile) and D13 (a one-shot run end to end). Each run
writes a report; send the report (not the projects) back in an issue or pull request.

## 1. Prepare the computer once

1. Install ForjIA from a checkout of this repository: `uv sync --all-extras`, then
   `uv run forjia install`.
2. Install the engines to test and open each editor once by hand, so the licence is active:
   - Godot 4.8 or later.
   - Unity 6 with a personal licence signed in through Unity Hub, and the build support module
     for this computer's platform.
   - Unreal Engine 5.9 (the version for new projects in `engine-unreal`) from the Epic Games
     Launcher. For the bot bridge, also a C++ project (any template with C++) and the
     compiler Unreal asks for on this platform.
3. Tell forjia where each editor is when it is not on PATH: `FORJIA_GODOT`, `FORJIA_UNITY` and
   `FORJIA_UNREAL` set to the editor binary. `uv run forjia env detect` must list each engine
   with its version before you go on.

## 2. Engine contract against real editors (D2, D31)

From the repository root, naming only the engines that are installed:

```sh
uv run python scripts/real_engines.py --engines godot,unity,unreal --out ~/forjia-real-run
# Unreal bot bridge as well, in an existing C++ project:
uv run python scripts/real_engines.py --engines unreal --out ~/forjia-real-run-cpp \
    --unreal-project ~/Projects/<UnrealProject>
```

The script first checks that `forjia env detect` finds each engine. It then makes a new project
per engine inside `--out` and runs, through `forjia engine OP --access cli`: `project.create`,
`project.info`, `asset.import` of a PNG and a glTF it writes itself, then the steps that engine
has on the command line, and `logs`:

- Godot: a scene, a node, a script, an input map, a 5-second run and a capture (Godot's tests
  and export already run in CI).
- Unity: the bot bridge, a script compile (which compiles the bridge), EditMode tests and a
  build for this computer.
- Unreal: a 20-second run, automation tests and a Development build; with `--unreal-project`,
  the bot bridge is copied in first so the build compiles it.

A first Unity or Unreal run can take an hour or more (shader and engine compilation). A step
still running after three hours is stopped, together with the editor it started.

Results are in `--out/report.md` and `--out/report.json`:

| Status | Meaning |
|---|---|
| `pass` | The command worked and its check passed |
| `manual` | That engine has no command line for the step (see the support matrix in ENGINE-CONTRACT.md); expected |
| `no-tests` | The test runner started but found no tests (the new project has none); it proves the runner works, nothing more |
| `skipped` | A required tool was not found: the engine itself (fix step 1.3), or something a step needs, such as Godot export templates or `xvfb-run`; the summary names it |
| `fail` | A bug to report: attach `report.json` and the log named in the step's envelope |

The script exits 0 only when no step failed or was skipped.

## 3. A whole game from a brief (D13)

1. Make an empty folder and copy one brief into it as `.forjia/brief.json`. Start with
   `evals/one-shot/jam-2d-web.json` (browser only) or `indie-2d-godot.json` (Godot).
2. Write `game.yaml` in that folder with the brief's engine and `collaboration.mode: oneshot`
   (`evals/one-shot/README.md` has the details).
3. Open the agent in that folder and say: `Continue the run.` To let it go on alone, run
   `forjia supervise --host claude-code` (or `codex`, `gemini-cli`, `opencode`) from the folder
   instead. Note the date you started: that is the kickoff date.
4. When the agent says the game is finished, run from the repository root:

   ```sh
   uv run python scripts/check_e2e_run.py PATH/TO/GAME --since YYYY-MM-DD
   ```

   It passes when the plan is complete, no decision after the kickoff asked you anything, the
   bot finished every level and the whole game, and the final review and the one-shot report
   exist.
5. Send back the checker's JSON, `docs/one-shot-report.md`, `forjia tokens report` and how many
   hours the run took. Judge the game yourself too: the checks prove it is finished, not that
   it is fun (D14).
