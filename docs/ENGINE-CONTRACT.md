# Engine contract

Every `engine-*` skill implements these operations with the same inputs and outputs. Craft,
tool and bridge skills call them through `forjia engine <op>` (CLI) or the `engine_<op>` MCP tool,
never through engine-specific steps.

Each operation is reached at the best available access level, in this order:

1. **MCP**: the engine's official MCP server (Unreal MCP, Unity MCP), or the community one its
   skill describes for the projects the official one leaves out.
2. **CLI**: the engine's headless command line (`godot --headless`, `Unity -batchmode`,
   `UnrealEditor-Cmd`, O3DE `AssetProcessorBatch`; for three.js, Bun with Vite, Vitest and
   headless Chromium through Playwright; for ForjIA Engine, Cargo and the game's own program).
3. **Computer use** (optional): when `engine.access` in `game.yaml` lists `computer-use` and the
   agent's host can see and control the screen, the agent performs the manual steps itself in
   the open editor, under the rules of the autonomy contract, then runs the same check.
4. **Manual**: numbered steps for the user, followed by a check the agent can run.

An engine skill documents, in its `references/contract.md`, how it implements each operation at
each level. If an engine cannot perform an operation at any level, the skill says so and
`gamedev-start` warns before that engine is chosen.

| Operation | Input | Output | Verified by |
|---|---|---|---|
| `project.create` | name, template (2d/3d), version | project path | Project opens headless without errors |
| `project.info` | path | engine, version, scenes, key settings | — |
| `asset.import` | file (glTF/FBX/PNG/WAV/OGG), settings | engine asset path | Import log has no errors or warnings |
| `scene.create` | name, kind | scene path | Scene file exists and loads |
| `scene.add` | scene, asset or primitive, transform | node/actor id | Node/actor is in the hierarchy |
| `script.add` | target, language, code | script path | Script compiles |
| `input.map` | actions and bindings | input map path | Map saved and loads |
| `run` | scene, seconds | exit code, log path | Process exits without exceptions |
| `capture` | scene, camera, resolution | PNG path | PNG exists, non-blank |
| `logs` | since | errors and warnings as JSON | — |
| `test` | suite | passed, failed, log path | Engine test runner exit code |
| `build` | platform, configuration | artifact path, size | Artifact exists |

Four extra operations are outside the twelve. An engine that lacks one answers with manual steps.

| Operation | Output | Has it as a command |
|---|---|---|
| `measure` | Frame, CPU and GPU times of a scene on the real graphics card, with `--save` and `--baseline` to compare two of them | three.js, ForjIA Engine |
| `profile` | The largest resolution that fits each target (`--target`, or 30, 60 and 120), from several measures | three.js, ForjIA Engine |
| `record` | A video with sound | ForjIA Engine; the others record a route of the bot with `forjia play run --record` |
| `play` | How another program, such as ForjIA Editor, opens the compiled game for a person: `folder`, `program`, the arguments to `play` it and the ones to `repeat` what the person did, which the game saves in `inputs`, in `.forjia/plays/`. The engine's manual says the orders that the game takes meanwhile. Nothing is opened | ForjIA Engine |

An engine that measures gives the same `data.speed`, which is all that `profile` reads, so an engine
that adds `measure` has `profile` too:

| In `speed` | Meaning |
|---|---|
| `card`, `hardware` | What drew, and whether it is a real card |
| `fps`, `low_1_fps` | From the median frame time, and from the time that 99 of 100 frames do not pass (the 1 % low) |
| `work_ms` | What one of those slow frames costs without waiting for the screen. A target fits when this, plus 15 %, fits in its frame |
| `cpu_ms`, `gpu_ms`, `bottleneck` | Time of the processor and of the card, and which one the other waits for: `cpu`, `gpu`, `both`, or `unknown` when the card gives no time |

`data.resources` adds the use, memory and temperature of the computer during the measure.

## Output

Every operation prints the `forjia` JSON envelope described in [`TOOLKIT.md`](TOOLKIT.md):

```json
{"ok": true, "summary": "Imported hero.glb with 0 warnings", "data": {"asset": "res://art/hero.glb"},
 "warnings": [], "next": "forjia engine scene.add --asset res://art/hero.glb"}
```

## Support matrix

| Operation | Godot | Unity | Unreal | O3DE | CryEngine | three.js | ForjIA Engine |
|---|---|---|---|---|---|---|---|
| project.create | CLI | CLI | CLI | CLI | Manual | CLI | CLI |
| project.info | CLI | CLI | CLI | CLI | CLI | CLI | CLI |
| asset.import | CLI | MCP, CLI | MCP, CLI | CLI | Manual | CLI | CLI |
| scene.create | CLI | MCP, Manual | MCP, Manual | Manual | Manual | CLI | CLI |
| scene.add | CLI | MCP, Manual | MCP, Manual | Manual | Manual | CLI | CLI |
| script.add | CLI | MCP, CLI | MCP, Manual | Manual | Manual | CLI | CLI |
| input.map | CLI | Manual | Manual | Manual | Manual | CLI | CLI |
| run | CLI | CLI | CLI | CLI | Manual | CLI | CLI |
| capture | CLI | MCP, Manual | MCP, Manual | Manual | Manual | CLI | CLI |
| logs | CLI | MCP, CLI | MCP, CLI | CLI | CLI | CLI | CLI |
| test | CLI | CLI | CLI | CLI | Manual | CLI | CLI |
| build | CLI | CLI | CLI | CLI | Manual | CLI (web, desktop); Manual to compile for phones | CLI (the computer it runs on, web); Manual for Android and iOS |

"Manual" means `forjia engine OP` returns numbered steps and the check to run afterwards
(`ok: false`, exit 1), so the agent does the step in the editor or with an engine script. With
`computer-use` in `engine.access` the envelope says `data.access: "computer-use"`: the agent does
the same steps on screen and the check decides, exactly as after a person's steps. The
engine skills give those scripts: Unity editor methods run with `-executeMethod`, Unreal and O3DE
Editor Python. They are candidates for CLI support in later versions.

`forjia` ships a working CLI implementation for Godot, three.js and ForjIA Engine and command builders for
Unity, Unreal and O3DE. Operations marked MCP are routed to that server when `game.yaml` lists `mcp` in
`engine.access`.
