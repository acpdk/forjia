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
| D12 | Pull requests run `ci-full` tests on Linux and Windows only; macOS runs nightly, on `main` and by hand | Hosted macOS runners were repeatedly not acquired ("not acquired by Runner of type hosted", capacity notice), blocking every PR; a macOS break is caught within a day and reverted | low | when hosted macOS capacity is reliable |
