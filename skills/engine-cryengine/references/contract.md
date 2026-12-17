# CRYENGINE 5.7 LTS: the twelve contract operations

Contents: access levels · how to run a manual step · operation table · step lists per operation ·
checks the agent can run

Menu names below come from CRYENGINE 5.x practice and forjia's backend; they could not be checked
against the official documentation pages (which did not load during verification). Items marked
(unverified) must be confirmed on the user's screen; if a name differs, ask the user what they see
and adapt.

## Access levels

| Level | Operations |
|---|---|
| MCP | none |
| CLI | project.info (reads `.cryproject`), logs (reads `Game.log`) |
| Manual | every other operation: steps for the user, then a check |

## How to run a manual step

1. Run `forjia engine <op> ...`; it returns `ok: false`, `access: manual`, `data.steps`,
   `data.verify`.
2. Give the user one step at a time in plain words, with what they should see after it.
3. Wait for the user to confirm.
4. Run `data.verify` (usually `forjia engine logs`) and the file checks below.
5. Report what passed. A step is done only when the check passes.

## Operation table

| Operation | Level | Check after |
|---|---|---|
| project.create | manual | `.cryproject` exists; `forjia engine project.info` returns the version |
| project.info | CLI | — |
| asset.import | manual | the imported asset file exists next to the source in `Assets/`; `logs` clean |
| scene.create | manual | level folder exists under `Assets/Levels/<Name>/` (unverified path) |
| scene.add | manual | user screenshot shows the object; `logs` clean |
| script.add | agent writes the file; user reloads or builds | build output 0 errors, or `logs` clean after reload |
| input.map | manual | action map file saved; the action fires in game mode |
| run | manual | `logs` clean after the session |
| capture | manual | PNG exists, not a flat colour |
| logs | CLI | — |
| test | manual | user completes the play checklist; C++ tests only if the project has them |
| build | manual | executable present in the package output folder |

## Step lists

**project.create** (from forjia):
1. Open the CRYENGINE Launcher.
2. Projects > New > choose a template (C++ or Schematyc templates).
3. Save it inside the game folder and set `engine.path` in `game.yaml`.

**asset.import** (from forjia):
1. Copy the file into the project's `Assets` folder.
2. In the Sandbox Editor, open the Asset Browser and use Import.
3. Fix any warnings shown in the Console.

**scene.create**: Sandbox > File > New Level (unverified) > name it > save. **scene.add**: drag the
asset from the Asset Browser into the viewport, set position in the Properties panel, save
(Ctrl+S).

**script.add**:
- Lua: the agent writes `Assets/Scripts/Entities/<Name>.lua` (unverified path); the user reloads
  scripts in Sandbox or restarts the editor.
- C++: the agent writes the component source; the user right-clicks the `.cryproject` > Generate
  Solution (unverified), opens it in Visual Studio and builds; the agent reads the build output.
- Schematyc: manual graph editing in Sandbox.

**input.map**: action maps are XML files in the project (location and format: unverified for
5.7); the agent may draft the XML, the user confirms it loads and the action fires in game mode.

**run**: Sandbox > Game > Switch to Game (the usual shortcut is Ctrl+G, unverified), play for the
agreed time, Esc to leave; then `forjia engine logs`.

**capture**: the user takes a screenshot of the viewport (any screenshot tool) and saves it as PNG
into `.forjia/captures/`; the agent checks the file and describes it.

**build** (from forjia):
1. Sandbox Editor > File > Export to Engine (for each level).
2. Use the Launcher's Package Build for the target platform (unverified menu name).

## Checks the agent can run

- `forjia engine project.info`: reads the `.cryproject` (JSON) and reports the required engine
  version.
- `forjia engine logs`: scans `Game.log` in the project folder for `Error`/`Warning` lines;
  `Editor.log` is next to it in Sandbox sessions (unverified name).
- File checks: `ls` the expected output (level folder, built `.exe`, package folder) and compare
  timestamps with the time the user finished the step.
- PNG check: size, not a single flat colour (open it and describe it).
