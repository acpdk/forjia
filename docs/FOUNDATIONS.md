# Foundations

ForjIA lets a person who knows no game tools make a game with any AI agent. This page says what
no change may trade away, how the toolkit stays safe on that person's computer, and which check
covers what.

## Pillars

In priority order. When two collide, the earlier one wins and the pull request says so.

1. **Safe on the user's computer.** ForjIA never deletes or overwrites a file it did not create,
   never touches the network unless the command says so, and never lets an agent run arbitrary
   code without the user's own terminal or approval.
2. **True knowledge.** What a skill tells the agent is correct for the versions it names. Every
   number cites a published source or says "common practice"; facts that could not be checked
   say "(unverified)". "Done" is decided by an artifact (a render, a report, a log), never by
   the model's opinion.
3. **Any agent, any computer.** Skills are plain Agent Skills folders and the toolkit is a
   standard CLI and stdio MCP server, so no agent, model or vendor is required. Linux, macOS and
   Windows are equal targets.
4. **Simple for non-experts.** One command installs everything. Agents ask the person only about
   the game (vision, scope, style, platforms, money), as decision cards with a recommended option
   and a free answer, and decide technical matters themselves.

The binding promises behind these pillars are in [guarantees.md](guarantees.md).

## Security model

| Surface | Threat | Defence |
|---|---|---|
| `forjia install` / `uninstall` | Overwriting the user's skills or agent config; removing what the user made | A manifest records only what forjia created; existing folders, links and MCP entries are left untouched; config files are backed up before editing |
| MCP server (`forjia mcp`) | A client that auto-approves tool calls runs code the user never saw | stdio only, no network port; no tool installs software; `blender_run` only runs bundled and skill scripts; child processes never read the MCP stream |
| Asset downloads | A request to an address an agent chose; an archive that writes outside its folder; a page saved as a model | Fixed list of sites, HTTPS, checked again on every redirect; size limits; every file is checked by its content; `asset_download` writes only inside the game |
| Graphics card, network, games, Blender | An operation the person does not want on this computer | `forjia access deny`, kept outside the game and obeyed by the CLI and the MCP server; no operation takes a command to run |
| Engine operations | Writing into the wrong folder; launching editors in a dry run | `project.create` never writes into the current folder by default and keeps existing files; `--dry-run` stops before launching |
| Skill files read over MCP | Path traversal | `skill_read` resolves paths and refuses anything outside the skill folder |
| Engine and tool MCP servers | Third-party servers that can run code in an editor | `tool-setup` pins versions, binds to `127.0.0.1` and checks agent configs with `check_mcp_config.py` |
| Dependencies | Known vulnerabilities | Lockfile with hashes, `pip-audit` in `ci-full`, Dependabot |

There has been no external security audit. Reports go through [SECURITY.md](../SECURITY.md).

## What checks what

| Check | Where | Covers |
|---|---|---|
| `ruff` | `ci-fast` | Lint, imports, Python 3.11 idioms (vendored upstream code excluded) |
| `scripts/check_size.py` | `ci-fast` | No code file over 500 lines, as in the games; older ones, listed in `size-baseline.json`, may only shrink |
| `scripts/check_guarantees.py` | `ci-fast` | Every guarantee names tests that exist, or a debt row |
| `forjia skills validate --strict` | `ci-fast` | Every skill follows [AUTHORING.md](AUTHORING.md) |
| `scripts/check_catalog.py` | `ci-fast` | `catalog.yaml` matches the skill folders, no unknown layer |
| `pytest` | `ci-fast`, `ci-full` | Toolkit, skill scripts and vendored upstream tests |
| `pytest` on Linux and Windows (every PR), macOS on Intel (nightly and on `main`, D12) | `ci-full` | Portability (pillar 3) |
| `pytest` with Godot 4.8 | `ci-full` (Linux) | Engine operations and GDScript examples against a real engine |
| `pip-audit` | `ci-full` | Known vulnerabilities in locked dependencies |
| Audit by a fresh agent | Every pull request | Bugs, security, design, legibility ([CONTRIBUTING.md](../CONTRIBUTING.md)) |

`uv run python scripts/ci.py fast` (or `full`) runs the same checks locally.

## Code size

Functions stay short and do one thing; files hold one responsibility (aim under 300 lines,
split above 500). CI refuses a code file over 500 lines, the limit a game has too
(`game-code-quality`). The files that were longer when the rule arrived are listed in
`scripts/size-baseline.json`: they may only shrink. Split a new file instead of adding it to the list.

## Repository

`main` takes changes only through pull requests, squash-merged with linear history, after the
required checks `ci-fast` and `ci-full` pass on a branch that is up to date. Nobody can bypass
the ruleset. Dependabot, secret scanning with push protection, private vulnerability reports and
CodeQL are on. Workflows from outside contributors wait for approval, and commits made on
GitHub's website are signed off. Secret scanning, private reports, CodeQL and the approval rule
need the repository to stay public. `scripts/github-settings.sh` applies all of this; an admin
runs it once, and again after changing it.
