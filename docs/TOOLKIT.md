# The forjia toolkit

`forjia` is the command that skills run to do deterministic work in one call. It is a Python 3.11+
package (`forjia`) installed with `uv tool install`. The same commands are exposed as MCP tools
by `forjia mcp`.

## Rules every command follows

- **Output**: one JSON object on stdout, the *envelope* (`watch` prints it when its page is ready
  and keeps running until Ctrl+C). Human-readable progress goes to
  stderr only when `--verbose` is set. Long logs go to a file whose path is in `data.log`.
- **Envelope**: `{"ok": bool, "summary": str, "data": object, "warnings": [str], "next": str|null}`.
  `summary` is one sentence a model can repeat to the user. `next` suggests the next command.
- **Exit codes**: 0 ok, 1 the check found problems or the operation failed, 2 bad input
  (missing file, wrong project kind), 3 a required external tool is missing (the envelope says
  which and how to install it).
- **Safe**: never interactive; `--dry-run` on every command that writes; idempotent; no network
  unless the command says so (`install`, `setup apply`, `services connect`, `status`, `options` and `make`); never deletes user files.
- **`--json`** is accepted and changes nothing: the skills' own scripts need it, forjia's output is
  always the envelope.
- **Cheap**: results are cached by content hash in `.forjia/cache/` when the input has not changed.
- **Dependencies**: standard library first. Optional extras: `forjia[images]` (Pillow) for texture
  work, `forjia[land]` (numpy) for shaping land and placing plants, `forjia[mcp]` (the MCP Python
  SDK) for the server.

## Commands

| Command | What it does |
|---|---|
| `forjia env detect` | OS, architecture, CPU, RAM, GPU with its memory and driver, installed tools and versions, package managers, agents and configured MCP servers |
| `forjia doctor` | Checks that forjia, skills, MCP registration and the tools in `game.yaml` all respond |
| `forjia install [--agents auto\|LIST] [--scope user\|project] [--engines LIST] [--copy] [--no-hooks] [--dry-run]` | Links (or copies) the skills, those of engines other than three.js only with `--engines`, into each detected agent's skill folder, registers the MCP server and adds the flow hooks (Claude Code, Codex, Gemini CLI, Cursor) |
| `forjia uninstall [--agents ...] [--scope ...]` | Removes what `install` added, nothing else; a copied skill the user edited since (content hash in the manifest) is kept and listed in `data.kept_edited` |
| `forjia project init [--answers FILE]` | Writes `game.yaml` from answers (JSON/YAML) after validating them |
| `forjia project validate [PATH]` | Validates `game.yaml` against `schemas/game.schema.json` |
| `forjia setup plan` / `forjia setup apply [--yes]` | Tools and plugins for `game.yaml` (see `tool-setup`); `plan` lists actions and one-time prerequisites, `apply` performs the safe ones (downloads, Godot addons and export templates, Unreal plugins) and prints the rest as steps |
| `forjia asset check PATH... [--budget KEY]` | Validates meshes (glTF/GLB: triangles, materials, textures, scale hints, UVs), textures (PNG: size, power of two, channels, bit depth; Radiance HDR skies: size, RGBE or XYZE, 2:1 panorama, all without ffprobe) and audio (WAV: rate, channels, peak, duration; others through ffprobe) |
| `forjia asset search QUERY --type T [--source S] [--style realistic\|low-poly] [--max-triangles N] [--min-res PX] [--limit N]` | Searches the free asset banks of `free-assets`, all at once or one: licence, author, and whether each result needs a credit. Only licences that allow selling the game are offered. Uses the network |
| `forjia asset download SOURCE ID [--out DIR] [--res 2k] [--format F] [--dry-run]` | Puts one result in the game and its row in `docs/assets.csv`. Checks that each file is what its name says, unpacks archives without letting a file out, and keeps a copy in `~/.forjia/cache/assets` (5 GB at most). Uses the network |
| `forjia asset licences [--non-commercial]` | Licence, author and URL of every external asset of the game, who has to be named, and what forbids selling it |
| `forjia network test` | Which asset banks answer from here, and why one does not: denied by the person, proxy, name, certificate. Uses the network |
| `forjia graphics test [--no-browser] [--window]` | Which of Vulkan, Direct3D 12, Metal, WebGPU and WebGL 2 run on a real card and which in software. The driver lists its cards; the browser draws a picture and computes numbers, and both are checked. It has no window unless `--window` is given; some browsers use the card only with one. With no real card, it says the likely cause and the fix |
| `forjia graphics monitor [--seconds N]` | Average and highest use, memory, temperature and power of the card, and use of the processor and RAM. What a system does not give is `null` |
| `forjia access show` / `forjia access deny WHAT [--project DIR]` / `forjia access allow WHAT` | What ForjIA may do: `network`, `graphics`, `run`, `blender` or `domain:<site>`, on the whole computer or in one game. See [Permissions](#permissions) |
| `forjia texture pack --r A --g B --b C [--a D] --out OUT` | Packs grayscale maps into one RGBA texture (ORM, mask maps) |
| `forjia texture compress IN --format ktx2\|bc7\|astc` | Compresses with `toktx`/`basisu`/`astcenc` when installed |
| `forjia audio report PATH...` | Integrated loudness (LUFS), true peak, loudness range per file via `ffmpeg ebur128` |
| `forjia audio normalize IN --target -16 [--peak -1] --out OUT` / `--to-peak -3 --out OUT.ogg --out OUT.mp3` | Two-pass `loudnorm` to a loudness, or one gain to a true peak for sounds too short to have a loudness; trims silence, writes one or several formats |
| `forjia blender run SCRIPT [--blend FILE] [-- ARGS]` | Runs a Python script in Blender without a UI and returns the script's JSON result. With forjia come `render` (Cycles on the graphics card when it can, or EEVEE), `optimize` (fits a model to a number of triangles and a texture size), `mesh_report`, `silhouettes` and `export_for_engine` |
| `forjia bob build SCRIPT --out FILE.glb\|.fbx [--set NAME=VALUE] [--last-only] [--allow-open]` | Builds every part of a Bob script; fails on open solids and on pictures that are not in the file, and warns about patterns an engine cannot show |
| `forjia export ASSET.blend --engine godot\|unity\|unreal\|o3de\|threejs\|forjia [--out DIR]` | Exports with the engine's preset and naming conventions |
| `forjia engine OP [ARGS]` | The [engine contract](ENGINE-CONTRACT.md) for the engine in `game.yaml`. `measure` (three.js, ForjIA Engine) times the game on the real graphics card, `profile` finds the largest resolution that fits 30, 60 and 120 frames a second, `record` (ForjIA Engine) makes a video, and `play` (ForjIA Engine) tells another program how to open the game for a person and keep what they play. `--inputs FILE` (ForjIA Engine) plays what a player would do |
| `forjia budget [PATH]` | Triangles, texture memory and build size against `game.yaml` budgets |
| `forjia review GATE PATH` | Runs a craft review gate: `loudness`, `mesh` (budget, LODs, draw calls, clean geometry, texel density, web compression), `texture`, `narrative-graph`, `silhouettes` (`--top SHARE` for half-length figures), `palette` (colours against the style bible), `visual` (captures beside their concept art, with exposure, contrast, colour temperature and palette measured, and an empty verdict per rubric item; `--target FAMILY` (any style family of `art-style-profiles`) or `--target aaa` adds the measures the target caps (detail, value spread, saturation, colours, pixel grid) and an empty 0 to 4 score per pillar of that target; `--references DIR` measures the person's reference captures and uses their band as the caps) and `visual-verdict` (the reviewer's verdicts are complete, pass and are not signed by the art's `author`; with a target, every pillar scored with its gap, no score above the measured caps, and the percent of the target reached) |
| `forjia play validate ROUTE...` | Checks bot routes: only the game's controls and state reads, never a step that sets state or teleports |
| `forjia play run ROUTE... [--out DIR] [--pending] [--seeds N] [--jobs N] [--render] [--record] [--build PATH]` | Starts the game (Godot, web, Unity, Unreal or ForjIA Engine) with its bot bridge; the bot learns the move controls at the first step that walks, walks, talks and plays the route in lockstep, counts the frames a control takes to answer (`response` step), and writes events, captures, the engine log and `result.json`. `--record` adds the video and the sound the player hears (browser and Godot), or what the bot pressed as an input log (ForjIA Engine). Several routes play side by side and every failure is reported at once, grouped by cause; `--pending` replays only what has not passed; `--seeds` plays the players of the fun gate many times. A browser game plays faster than real time unless the route measures sound, on the screen of its first `game.yaml` profile or the route's `profile` and `resolution`; `touch:<target id>` controls tap, hold and drag |
| `forjia play cases [PLAN] [--menus FILE] [--input FILE] [--profile pc\|mobile] [--out DIR] [--dry-run]` | Writes the bot route of every screen, item and cancel case of the test plan, worked out from `docs/menu-flow.json` and `docs/qa/menu-input.json` (the menu controls and how play causes each event). A route somebody edited is never written over; the cases it cannot work out are listed with what is missing |
| `forjia play screens [--platform FILE] [--screens A,B] [--profile pc\|mobile] [--out DIR] [--jobs N] [--dry-run]` | Captures every screen of `docs/platform.json` at every resolution of its profiles: the bot walks the menus to each one. In browser games and Godot it also measures the UI and writes the dumps that `check_platform.py ui` reads. Exits 1 when a screen was not reached, a picture has another size or is one flat colour |
| `forjia play check RESULTS... --levels PROGRESSION [--first N] [--full-game]` | Every level finished by a scripted or explore run from its start, without cheats or engine errors |
| `forjia play bridge --engine E` | Copies the bot bridge (Unity, Unreal) or the hooks template (Godot, web) into the project; never overwrites. ForjIA Engine needs none |
| `forjia digest log PATH... [--top N] [--full]` | The distinct errors and warnings of logs, each with its count, first and last line and the source line under it (Godot `at:`, stacks); a 5,000-line log becomes a few groups |
| `forjia digest tests PATH... [--full]` | Counts, the first failures with file and line, and the slowest tests from JUnit XML, NUnit 3 XML (Unity) or Unreal's automation `index.json`; zero tests fails |
| `forjia shot reduce PATH... --out DIR [--max-side 768] [--baseline DIR] [--pixel-art] [--full]` | Small copies of captures, skipping those that look the same as last time (difference hash) and flagging flat single-colour frames |
| `forjia map [PATH] [--find TEXT] [--full]` | `.forjia/map.json`: every scene, script (classes, functions, signals) and asset, refreshed only where files changed; `--find` answers where something is |
| `forjia cache run TAG --input PATH... [--force] -- COMMAND...` / `forjia cache status` | Runs a check only when its inputs or command changed since it last passed; failures are never cached |
| `forjia supervise [--host claude-code\|codex\|gemini-cli\|opencode] [-- COMMAND {prompt}]` | Keeps a one-shot run going without a person: runs the agent's non-interactive command with the resume prompt, and starts a fresh session from `.forjia/plan.json` whenever one ends before the plan is complete; stops on completion, after sessions that finish nothing, or at `--max-sessions` |
| `forjia tokens add --task ID ...` / `forjia tokens report [--budget B] [--full] [--dry-run]` | What each task spent, dearest first, and each phase against the allowance of the run's budget. In Claude Code `report` reads it from the transcripts on this computer (only counts, models and plan commands are kept, never text); `add` records it for other programs |
| `forjia flow status [--all]` / `forjia flow next` | The game's stages (kickoff, plan, design, fun gate, played, depth, ending, delivery, finished; a tech demo or a prototype has fewer), each checked from its files with the skills' own check scripts; the first that fails is the current one, and `next` says what to do in plain words. `data.levels` of `status` says for each level of the progression, those that a trial leaves for later too, if the bot proves it can be finished (`passed`, `failed` or `unplayed`), why not, and the file of that run from the game's folder; `null` while a file cannot be read. ForjIA Editor shows it: the newest run alone may be a random bot that lost |
| `forjia flow hook --agent A --event E` | The agent hooks: reads the event JSON on stdin and answers in the agent's format; refuses game code before the design and hand-written evidence, holds a one-shot run until every stage passes, adds the current stage to the context; outside a game it allows everything, and it fails open |
| `forjia flow on` / `forjia flow off` | Enforce the flow in a folder before `game.yaml` exists / stop enforcing it (the person only; the hooks refuse it to the agent) |
| `forjia watch [FOLDER] [--port N] [--no-open]` | For the person: opens a fixed local page that shows the game being made, live: the tasks of each phase, what is being made now, the newest captures and art, what has to be fixed and the game when it can be played. It reads the files ForjIA already writes, so it costs the agent nothing; it writes nothing and listens on 127.0.0.1 only |
| `forjia services list [--kind K]` / `forjia services guide NAME` | The recommended services that need the person's own account (`env/services.yaml`): use, price, terms, the day they were read, the route without an account, and the steps to start. `state` says if forjia can use it (`connected`) or only explains it (`guide-only`) |
| `forjia services connect NAME [--region ov\|cn] [--wait SECONDS]` / `forjia services disconnect NAME` | Tripo: returns a page and a code for the person, and finishes when run again after they approve. ElevenLabs and Retro Diffusion: opens a page of this computer, waits up to 5 minutes for the key, checks it and keeps it in the system's password store (on Linux without one, in a file only the user can read) / deletes that key |
| `forjia services status NAME` / `forjia services options NAME [--search T]` | Whether it is connected, and its balance or plan / the voices of ElevenLabs or the styles of Retro Diffusion with their limits. Both use the network |
| `forjia services budget [--set USD --said WORDS]` | Shows or sets what this game may spend in all services together, with the person's words; kept with every cost in `.forjia/services.json` |
| `forjia services make tripo --prompt T\|--image FILE --out DIR [--model M] [--faces N] [--no-texture] [--rig] [--dry-run]` | Makes a 3D model and **spends money**: refused without a cap or above what is left. `--dry-run` gives the price. Writes a `.service.json` beside each file that says where it came from |
| `forjia services make elevenlabs --kind voice\|sound-effects\|music --prompt T --out FILE [--voice ID] [--language L] [--seconds N] [--loop] [--vocals] [--format F] [--dry-run]` | The same for sound. The price comes from the length of the text or of the sound |
| `forjia services make retro-diffusion --style S --size WxH --prompt T --out FILE [--count N] [--reference PNG] [--input PNG] [--palette PNG] [--transparent] [--tile x\|y\|xy] [--frames N] [--sheet] [--dry-run]` | The same for pixel art. The service itself gives the price, for free |
| `forjia services scan [PATH...]` | Fails when a service key is inside the game or a build; never prints the key. `forjia engine build` looks first too, in files of up to 8 MB |
| `forjia skills read NAME... [--full] [--page N]` | Several skills, or files of a skill (`game-soul/references/ideas.md`), in one call. A SKILL.md comes without the sections for choosing it and the depth rows of bigger games; `left_out` names them and `--full` gives them |
| `forjia project context [--task ID] [--skill NAME] [--full] [--person] [--page N]` | What a worker must know, in one read: `game.yaml`, the brief and every decision in force; `--full` adds the replaced ones, `--person` gives only what the person decided. Those of the person and of the named skills come with their reasons, the others as question and choice |
| `forjia run SKILL/SCRIPT.py [ARGS]` | Runs a skill's own script from the game's folder with forjia's Python, so nobody needs to know where the skills are or whether the computer says `python` or `python3`. The script keeps its own output and exit code |
| `forjia skills list [--engines LIST]\|path NAME\|validate\|catalog` | Lists skills (other engines' only when asked or in `game.yaml`), says where one is on disk, validates them against the authoring standard, regenerates `catalog.yaml` |
| `forjia mcp` | Starts the MCP server on stdio |

## Spending fewer tokens

A model pays for everything it reads, again on every later turn of the same session. The
`digest`, `shot`, `map`, `cache` and `tokens` commands do the reading in a script and hand the
model only the result, the same way `blender run` hides Blender's console:

- Each one returns a short envelope with `data.tokens` (estimated tokens of the raw input and of
  the result) so savings are measured, not assumed.
- Nothing is lost: `--full` returns every group, case, entry or line number, and the raw file is
  never changed. A summary that hides something is a bug.
- An answer longer than an agent's shell shows (Claude Code cuts at 30,000 characters) comes in
  pages, and `next` is the command for the following one, so its end is never lost in silence.
- Every envelope is one line of JSON for a program and indented on a terminal.
- Errors are never folded away: every error group is counted, and a digest with an error fails
  (exit 1) like the check it summarises.
- Text is estimated at four characters per token (common practice) and images with Claude's
  28x28-pixel patch formula; other vendors count differently, so the numbers compare sizes.

## Headless tools

`env/tools.yaml` lists only tools that run without a window: each entry has a `headless` line
with the command an agent runs. Tools installed by `archive` or `github` are unpacked into
`~/.forjia/tools/<tool>/`; archives that try to write outside that folder are refused. A `binary`
is one program pinned by URL and SHA-256 per processor; another sum installs nothing. Engines
that need an account (Unity, Unreal) carry `prerequisites`, the one-time steps a person does
before a run. Entries marked `verified: false` have a download pattern that has not been fetched
from CI (D18). Tools with a window (Krita, GIMP, Audacity, ArmorPaint) and editor bridges that
need an open editor are not in the list.

## Blender scripts

Scripts run by `forjia blender run` print their result as one line starting with `FORJIA_RESULT ` followed
by JSON. `forjia` extracts that line and wraps it in the envelope, so Blender's own console noise
never reaches the model.

## Permissions

Every operation of forjia is a fixed one: none runs a command that an agent wrote, opens an address
outside the known asset banks or asks for administrator rights. So all of them are allowed until the
person denies some with `forjia access deny`, on the whole computer or, with `--project DIR`, in one
game. The denials are in `~/.forjia/access.json`, never in the game, so a game that somebody downloads
cannot give itself a permission; a file that cannot be read denies instead of allowing. The commands and
the MCP tools obey the same file. Only the person allows again: the hooks refuse
`forjia access allow` to the agent.

## MCP server

`forjia mcp` exposes thirty tools, each returning the same envelope as the CLI: `env_detect`,
`forjia_doctor`, `skills_list`, `skill_read`, `project_init`, `project_validate`, `setup_plan`,
`graphics_test`, `system_monitor`, `network_test`, `asset_search`, `asset_download`,
`asset_licences`, `asset_check`, `audio_report`, `texture_pack`, `blender_run`, `export_asset`,
`engine_op`, `budget`, `review`, `log_digest`, `test_digest`, `shot_reduce`, `project_map`,
`tokens_report`, `play_run`, `play_check`, `flow_next` and `flow_status`. Each skill is also a resource at `skill://<name>`. Commands that change
the computer (`install`, `setup apply`), `services`, which can spend money, `cache run`, which runs a command, and `supervise`,
which runs an agent, are CLI only, so an agent asks before running them, `watch`, which is a page for
the person, is CLI only too, and
`blender_run` over MCP runs only bundled scripts and scripts inside a skill's `scripts/` folder;
any other Blender script goes through `forjia blender run` in a terminal.

An agent's program starts this server beside itself. When the terminal of the agent is in a sandbox with
no network or graphics card, the server is often outside it, so its tools reach what a command there
cannot ([Claude Code](https://code.claude.com/docs/en/sandboxing) works that way). It is no way out for
an agent that runs whole in a container or in the cloud: there the server is in the same container, and
`graphics_test` and `network_test` say so.

One tool does each thing. Where to find what other servers split into more:

| Wanted | Tool |
|---|---|
| Find the card, its memory and its driver | `env_detect` |
| Prove that it draws, or say why not | `graphics_test` |
| Use, temperature, memory | `system_monitor`; `engine_op` `measure` also reads them while the game runs |
| Search, download, credit assets | `asset_search`, `asset_download`, `asset_licences` |
| Import an asset | `engine_op` `asset.import` |
| Make a model lighter | `blender_run` `optimize` |
| Run, capture, record, measure, find a graphics profile, open it for a person | `engine_op` `run`, `capture`, `record`, `measure`, `profile`, `play` |
| Play the game and record it | `play_run` with `record` |
| Render, bake | `blender_run` `render`, or `bake_maps.py` of `blender-uv-bake` |

It does not mirror the engines' own MCP servers: `engine_op` routes to them, or to the CLI,
according to `game.yaml`. An operation forjia cannot perform returns `ok: false` with numbered
manual steps in `data.steps` and the command that checks the result (see
[ENGINE-CONTRACT.md](ENGINE-CONTRACT.md)).
