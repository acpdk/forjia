# Known debt

Shortcuts, missing tests and incomplete guarantees, each with the phase that removes it.
Severity: critical (breaks a guarantee or pillar), high, medium, low.

| ID | What | Why | Severity | Phase |
|---|---|---|---|---|
| D1 | `forjia uninstall` removes copied skill folders even if the user edited them | Copies are refreshed on every install; telling edits apart needs a content hash per file | medium | 0.2 |
| D2 | Unity, Unreal and O3DE engine operations have never run against a real editor | No editor licences or GPUs in CI; commands follow official docs but are untested | high | 0.2 |
| D3 | `scene.create`, `scene.add`, `input.map` and `capture` are manual steps for Unity, Unreal and O3DE | Needs editor scripts (`-executeMethod`, Editor Python) run through the CLI | medium | 0.3 |
| D4 | Agent skill and MCP config paths for Antigravity, Cursor and VS Code Copilot are unverified | Vendor documentation is incomplete; `forjia install` warns when it uses them | medium | 0.2 |
| D5 | No mutation testing, fuzzing or chaos runs | The toolkit parses project files, glTF, PNG, WAV and TOML from the user's disk | medium | 0.3 |
| D6 | Skills hold facts marked "(unverified)" or "common practice" | Some vendor pages could not be loaded while writing; each is labelled where it appears | low | continuous |
| D7 | CRYENGINE support is manual only and Windows only | No public SDK update since 5.7.1 LTS (2022); kept for completeness | low | none |
| D8 | Vendored upstream code is excluded from ruff and keeps upstream style | Keeps upstream diffs small; see UPSTREAM-REVIEW.md | low | none |
| D9 | `perf_summary.py` (gamedev-method) and `frame_stats.py` (performance-budgets) overlap | Written in parallel; one should call the other | low | 0.2 |
| D10 | No merge queue on `main` | Merge queues need an organization-owned repository | low | when moved to an organization |
| D11 | Vendored upstream skills have no `## Decision points` and keep their own question rules (`game-docs`: "ask at most one short round") | Upstream text is kept as is; `gamedev-router` tells agents to ask their questions as cards | low | next upstream sync |
| D13 | One-shot runs are tested on the plan, the state machine, the gates and the reports, not end to end with a model building a real game | An end-to-end run takes hours of model time per brief; CI checks every deterministic piece instead | high | 0.2 |
| D14 | The bot fun gate measures learnability, readability, variety, skill gap, degenerate strategies and choice balance, not fun itself | Nobody plays during a one-shot run; the checker warns and the report asks the person to watch players | medium | continuous |
| D15 | `forjia install` writes the role agents for Claude Code and OpenCode only; Codex, Gemini CLI, Cursor, Copilot and Antigravity run the roles as general subagents with the role briefs | Each host has its own agent file format and model ids; OpenCode was checked with `opencode agent list` (1.19.6) but no run with a model starts them from CI | low | 0.3 |
| D16 | three.js `project.create`, `run`, `capture`, `test` and `build` run in CI only up to their refusals; the browser path was run by hand (Node 22, Vite 8, Playwright with Chromium) | The full path needs `npm install` from the network and a Chromium download in CI; the fast suite stays offline | medium | 0.2 |
| D12 | Pull requests run `ci-full` tests on Linux and Windows only; macOS runs nightly, on `main` and by hand | Hosted macOS runners were repeatedly not acquired ("not acquired by Runner of type hosted", capacity notice), blocking every PR; a macOS break is caught within a day and reverted | low | when hosted macOS capacity is reliable |
| D18 | Download URLs for butler, steamcmd, Material Maker, astcenc and the free-asset APIs (Poly Haven, ambientCG, Freesound) have not been fetched from CI; entries are marked `verified: false` | CI is offline; tests use fake openers with the documented response shapes | medium | 0.2 |
| D19 | `texture-painting/scripts/paint_wear.py` and `music-production/scripts/midi_song.py --render` need Blender and FluidSynth, which CI does not install | The fast suite stays offline; the MIDI writer and the plan are tested without them | medium | 0.2 |
| D20 | Unity and Unreal keep an MCP route for guided mode with the editor open; one-shot runs always use `["cli"]` | Removing the route from the engine code is a larger change; nothing in a one-shot run selects it | low | 0.3 |
| D17 | The cliché list and the screenshot test catch known patterns and look-alikes judged by an agent, not what people feel is generic | Nobody plays during a one-shot run; the guardian's verdicts are recorded and the report opens with the seed so the person can judge | medium | continuous |
| D21 | Music and cohesion are proved present and consistent (audio map, bot audio events, instrument list, cohesion verdicts), not good; the built-in synthesiser in `midi_song.py` has simple timbres | Nobody listens during a one-shot run; the guardian judges against the bible and the report says no person has listened yet; FluidSynth with a SoundFont stays the first choice | medium | continuous |
| D22 | `palette_atlas.py`, the new `mesh_report.py` fields (GPU vertices, zero-area faces, loose vertices, texture size, LOD levels) and the glTF Transform step of `forjia export --engine threejs` need Blender or Node, which the fast suite does not install | Run by hand with the bpy 5.0.1 module and glTF Transform 4.5.1; the gate rules are tested on reports | medium | 0.2 |
| D23 | `forjia review palette` measures colour distance to the bible palette, not shape language or taste | A stock look shows first in its colours; shapes are judged by `review silhouettes` and the guardian | medium | continuous |
| D24 | Device profiles cover PC and mobile only (no console or TV profile), and the UI dumps and per-resolution captures that `check_platform.py` reads are written by an engine script each game makes; no real phone runs in CI | Consoles need platform-holder kits; the dump format is engine-neutral and the checks are tested on fixtures; a soak on a real phone is a step of the `performance` task | medium | 0.3 |

