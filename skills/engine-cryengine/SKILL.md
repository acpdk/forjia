---
name: engine-cryengine
description: >
  Guides CRYENGINE 5.7 LTS projects through the ForjIA engine contract where almost every
  operation is manual: Windows-only Sandbox Editor, Launcher projects, Lua and C++ code, log
  checks the agent can run, and the warning that public engine updates have stalled. Marked
  experimental. Use when game.yaml names CRYENGINE or the user insists on it or has an existing
  .cryproject. Not for picking an engine (use gamedev-start, which recommends Unreal or O3DE
  instead) or engine-neutral code structure (use game-code-quality).
---

# Engine: CRYENGINE (experimental)

Support an existing or explicitly requested CRYENGINE 5.7 LTS project with numbered manual steps
for the user and checks the agent can run (project file, logs, files on disk). Maturity in
ForjIA: **experimental**. CRYENGINE has no MCP server and no supported headless command line in
ForjIA, and the last public SDK, 5.7.1 LTS, dates from May 2022. Recommend Unreal Engine (closest
feature set) or O3DE (open source, CryEngine heritage) unless the user insists.

## When to use

- `game.yaml` has `engine.name: cryengine`, or the folder holds a `.cryproject`.
- The user insists on CRYENGINE after hearing the recommendation, or maintains an existing
  CRYENGINE game.

**Not this skill:** choosing an engine (`gamedev-start`), porting a CRYENGINE project to another
engine (plan it with `scope-and-milestones` and the target engine skill), generic C++ or Lua style
(`game-code-quality`).

## Inputs

- `game.yaml`: `engine.version` (keep it; 5.7 LTS unless the project is older), `engine.language`
  (`cpp`, `lua` or `schematyc`).
- `<Project>.cryproject` (JSON): engine version and plugins. Read with
  `forjia engine project.info`.
- `host.os` must be Windows: the Sandbox Editor and Launcher run only on Windows.
- `.forjia/decisions.json`: choices already taken. Ask the keep-CRYENGINE card (Decision
  points) before starting unless it is recorded there.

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
| CRYENGINE has had no public update since 2022 and needs many manual steps: keep it? | Switch to Unreal Engine (recommended: high-end 3D with automation) / switch to O3DE (free and open source) / keep CRYENGINE and do the manual steps | *Always*, at step 1 |
| How do you want the steps you do by hand in CRYENGINE? | One at a time: I wait and check each (recommended) / the full list for the task at once | At step 3 |

## Workflow

1. **Confirm the choice.** Explain once: public updates stalled after 5.7.1 LTS (May 2022); no MCP
   or headless automation; Windows only. Ask the keep-CRYENGINE card. Record the decision in the
   game sheet if the user keeps CRYENGINE.
2. **Check the host.** `forjia env detect`: Windows, a DirectX 11/12 GPU, the CRYENGINE Launcher
   installed. Stop on Linux or macOS.
3. **Run each operation** with `forjia engine <op>`. Most return `access: manual` with
   `data.steps` and `data.verify`: give the steps in the way the manual-steps card chose, wait,
   then run the verify command. Steps for every operation are in [contract](references/contract.md).

| User says | Operation | What happens |
|---|---|---|
| "Start a new game" | project.create | manual: Launcher > new project from a template |
| "What's in it?" | project.info | CLI: `forjia engine project.info` reads the `.cryproject` |
| "Use this model/texture" | asset.import | manual: copy into `Assets/`, Sandbox Asset Browser > Import |
| "Make a level" / "Put X in it" | scene.create / scene.add | manual in Sandbox |
| "Add logic" | script.add | the agent writes the Lua or C++ file; the user reloads or builds |
| "Jump with space" | input.map | manual: action maps (contract reference) |
| "Does it run?" | run | manual: Sandbox game mode, then logs |
| "Show me" | capture | manual: the user saves a screenshot; the agent checks the PNG |
| "Any errors?" | logs | CLI: `forjia engine logs` reads `Game.log` / `Editor.log` |
| "Test it" | test | manual play checklist; C++ unit tests only if the project set them up |
| "Make a build" | build | manual: export levels to engine, package from the Launcher |

4. **Write code yourself** (Lua scripts, C++ components) where it is plain text; let the user run
   the build or reload, then read the logs.
5. **Verify** after every manual step with `forjia engine logs` and the file checks in the contract
   reference; hand off to `verify` for the report.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version | CRYENGINE 5.7 LTS (5.7.1 is the latest public SDK) | AUTOMATON, 2026-08-04 |
| OS | Windows only (Sandbox Editor and Launcher) | CRYENGINE download page; AUTOMATON 2026-08-04 |
| Code | C++ components (Visual Studio) for systems; Lua or Schematyc for level logic | CRYENGINE 5 docs (not re-checked) |
| Version control | Git LFS for everything binary, `lockable` levels | common practice |
| Recommendation | Unreal Engine or O3DE for new projects | this skill |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Do not use: manual setup eats the jam. Recommend Godot. |
| indie | Only with an experienced CRYENGINE user on the team; template project, Lua/Schematyc logic, manual builds. |
| aa | Possible for teams with CRYENGINE engineers and an existing codebase; plan a migration path. |
| aaa | Only with a direct Crytek licence and support; the public SDK is not enough. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project file valid | `forjia engine project.info` | `ok: true`, engine version matches `game.yaml` |
| Logs clean after the user's run | `forjia engine logs` | no `Error` lines; warnings explained |
| Capture non-blank | the user's screenshot, checked by the agent | PNG exists, not a flat colour, shows the change |
| Code compiles | user builds the solution; the agent reads the build output | 0 errors |
| Build exists | file check on the package folder | executable present |

## Gotchas

- **Agent claims a result it could not see** → every operation is manual → never say "done" until
  the user confirms the step and the log check passes.
- **Linux or macOS host** → the editor does not run there → stop and recommend another engine.
- **Tutorials for 5.8+ or Hunt's engine** → newer versions are internal and not public → use 5.7 LTS
  docs only.
- **Binary level files conflict** → levels and many assets are binary → lock them with Git LFS
  before editing; one person per level.
- **Editor crash loses work** → save often; keep level backups out of the repository.
- **Community "MCP" bridges** → none are official → do not install editor bridges; if ever used,
  loopback only.

## Explain to the user

"CRYENGINE can look stunning, but its public version has not been updated since 2022 and it only
runs on Windows, so I cannot drive it automatically: I give you short steps, you click them, and I
check the logs and files after each one. For a new game, Unreal or O3DE would let me do much more
of the work for you."

## Resources

- [contract](references/contract.md): read before giving the user steps for any operation, and
  for the checks after each one.
- [setup](references/setup.md): read when installing the Launcher and engine, or checking the
  Windows toolchain.
- [project structure](references/project-structure.md): read when creating a project or
  configuring Git and LFS.

## Related skills

- `gamedev-start`: engine choice; offer `engine-unreal` or `engine-o3de` instead.
- `game-code-quality`: C++ and Lua structure.
- `verify`, `blender-to-engine`, `build-and-ship`.
- `decision-cards`: how every question here is asked.

## Sources

- AUTOMATON (2026-08-04), public CRYENGINE updates stalled, 5.7.1 LTS latest public SDK: https://automaton-media.com/articles/newsjp/20260804-458171/
- CRYENGINE 5 documentation: https://www.cryengine.com/docs/static/engines/cryengine-5
- CRYENGINE download: https://www.cryengine.com/
- Menu names and file locations in the contract reference could not be checked against the
  official docs (pages did not load); they are marked there.
- Last verified 2026-12-17.
