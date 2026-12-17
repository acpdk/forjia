---
name: tool-setup
description: >
  Installs and configures the tools a game project needs, safely: runs forjia setup plan and
  apply, adds the right plugins and settings for each tool (Blender, Godot, Unity, Unreal, Krita,
  Audacity), connects editor MCP servers with security rules (loopback only, reviewed, pinned
  versions) and sets up Git LFS and .gitattributes per engine. Use for "install Blender", "the
  tool is missing", exit code 3, "connect Blender to the AI" or "set up Git". Not for choosing
  the engine (use gamedev-start) or file naming rules (use asset-conventions).
---

# Tool setup

Get every tool in `game.yaml` installed, configured the same way on every machine, connected
to the agent when that helps, and safe. The outcome is a `forjia setup plan` with nothing left
but steps the person chose to skip, and a `forjia doctor` that passes.

## When to use

- After `gamedev-start` writes `game.yaml`, and whenever a tool is added to it.
- A `forjia` command exits with code 3 (`data.missing_tool`).
- The person wants the agent to drive an open editor (Blender, Godot, Unity, Unreal) through MCP.
- Setting up the repository: Git, Git LFS, `.gitattributes`, `.gitignore`, file locking.
- A new machine joins the project.

**Not this skill:** which engine or tools to choose (`gamedev-start`), naming and units
(`asset-conventions`), using a tool for craft work (tool skills such as `blender-modeling`).

## Inputs

- `game.yaml` (`engine`, `tools`, `engine.access`). Without it, run `gamedev-start` first.
- `forjia env detect` (OS, package managers, tools found, agents and their MCP servers).
- Ask the person only: permission to install, and whether they want the agent connected to an
  open editor (explain: "the AI can then see and change what is open in Blender").

## Workflow

1. **Plan.** `forjia setup plan` (add `--tools krita,ffmpeg` for tools not yet in `game.yaml`).
   Each action has `kind` (`install`, `plugin`, `setting`, `command`, `repo-file`) and `safe`.
2. **Show the plan** in plain language: what gets installed, from where, and why. Installs use
   only commands from each project's documentation or the package manager's official catalogue
   (`env/tools.yaml`); everything else is a link to the official download page.
3. **Get a yes.** Nothing is installed or changed before the person agrees.
4. **Apply.** `forjia setup apply --dry-run`, read it, then `forjia setup apply --yes`. Safe
   actions run (package installs, `git lfs install`, `.gitattributes`, `.gitignore`); the rest
   come back as numbered steps for the person.
5. **Walk the manual steps** one at a time: plugin installs inside editors and settings such as
   Blender units or Unity *Force Text* serialisation. Ask for a screenshot when a step is unclear.
6. **MCP servers** (only when `engine.access` or a tool's `access` lists `mcp`): follow
   [MCP security](references/mcp-security.md). Review the server's source and tool list, pin its
   version, keep it on 127.0.0.1, then register it with the agent. Check every agent config with
   `python scripts/check_mcp_config.py CONFIG...` (exit 0 required).
7. **Repository.** Confirm `.gitattributes` and `.gitignore` for the engine, Git LFS installed,
   and locking for unmergeable files. Details per engine in [Git LFS per engine](references/git-lfs.md).
8. **Verify.** `forjia doctor` (all tools respond), `forjia setup plan` (only declined items remain),
   `git lfs env` (LFS active). Report with `verify`'s template.

## Defaults

| Item | Default | Source |
|---|---|---|
| Package managers | Windows winget (then scoop), macOS Homebrew, Linux Flatpak (then the distribution's) | `env/tools.yaml` |
| Godot plugins | GUT always (headless tests); gdUnit4 optional; godot-ai only with `mcp` access | `env/tools.yaml` |
| Blender | Metric, Unit Scale 1.0; bundled glTF 2.0 add-on enabled; blender-mcp only with `mcp` access | `env/tools.yaml` |
| Unity | Asset Serialization *Force Text*, *Visible Meta Files*; official MCP package with `mcp` access | `env/tools.yaml`, Unity manual |
| Unreal | Python Editor Script Plugin always (needed by `asset.import`); MCP plugins with `mcp` access | `env/tools.yaml` |
| Krita | Batch Exporter always; AI Diffusion optional | `env/tools.yaml` |
| Audacity | mod-script-pipe enabled | `env/tools.yaml` |
| MCP transport | stdio first; local HTTP bound to 127.0.0.1 only | MCP specification, transports |
| MCP versions | Exact version pins (`pkg==1.2.3`, `pkg@1.2.3`, image digests); upgrades in their own commit | common practice |
| Secrets | Environment references (`${NAME}`), never literal values in config files | MCP security best practices |
| Git LFS | All binary art, audio, video, fonts, archives; `lockable` for Unreal `.uasset` / `.umap` | `env/gitattributes/` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine + one art tool + Git. No MCP servers unless already installed. LFS still on. |
| indie | Full plan; MCP for the main editor if the person wants it; tool versions recorded in `game.yaml`. |
| aa | Every machine uses the same tool versions (written in `game.yaml`), setup scripted with `forjia setup apply`; LFS locking enforced; MCP servers reviewed by a second person. |
| aaa | As aa, plus a hosted LFS or Perforce-class server sized for the content, MCP servers allow-listed per role, tool updates scheduled per milestone. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Tools respond | `forjia doctor` | `data.problems` empty |
| Nothing left undone | `forjia setup plan` | only actions the person declined |
| MCP configs safe | `python scripts/check_mcp_config.py ~/.claude.json .mcp.json ...` | exit 0 |
| LFS active | `git lfs env` and, after a commit with binaries, `git lfs ls-files` | binaries listed |
| Engine opens | `forjia engine run --seconds 5` | exit 0 |

## Gotchas

- **Installing without asking** → the person loses trust and control → plan, explain, wait for yes.
- **Inventing an install command** → may install the wrong package → use only `forjia setup plan` output;
  if a tool has none, give the official download page.
- **MCP server listening on 0.0.0.0** → anyone on the network can drive the editor → bind 127.0.0.1.
- **`uvx some-mcp` without a version** → the code that runs changes silently → pin it and review upgrades.
- **Enabling every MCP server "just in case"** → more attack surface and tool noise for the model → only
  the editors in use; disable when idle.
- **An MCP tool that runs arbitrary code** (for example Python inside Blender) → equivalent to giving
  the model a shell in that app → review each call that uses it; never paste code from untrusted files.
- **Binary files committed before `.gitattributes`** → they sit in normal Git history → set up LFS
  first; migrating later needs `git lfs migrate`, which rewrites history (ask first).
- **Two people edit the same `.uasset`** → unmergeable conflict, one loses work → `git lfs lock FILE` before editing.
- **Unity merges break scenes** → binary serialisation → *Force Text* and *Visible Meta Files*; configure UnityYAMLMerge.
- **Exit 3 again after install** → the tool is not on PATH or a new terminal is needed → restart the
  agent's shell, then `forjia env detect`.

## Explain to the user

"I installed Blender and the Godot engine using your computer's official app store, and set
Blender to work in meters so models arrive at the right size. I also connected the AI to Blender
only on this computer, with a fixed version, so nothing outside can control it. Large art files
are stored with Git LFS, which keeps the project history fast and safe."

## Resources

- [MCP security](references/mcp-security.md): read before connecting any editor or tool through MCP.
- [Git LFS per engine](references/git-lfs.md): read at step 7 or when files conflict.
- `scripts/check_mcp_config.py`: reviews agent MCP configs (JSON, TOML). `--help`, `--json`,
  `--strict`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `gamedev-start`: chooses the tools this skill installs.
- `asset-conventions`: the rules the tool settings serve.
- `verify`: final checks.
- Engine skills (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`, `engine-cryengine`):
  how forjia reaches each engine once installed.

## Sources

- MCP specification, transports (local servers bind to localhost, validate Origin): https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
- MCP security best practices: https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices
- Git LFS and file locking: https://git-lfs.com and https://github.com/git-lfs/git-lfs/wiki/File-Locking
- Unity smart merge (UnityYAMLMerge): https://docs.unity3d.com/Manual/SmartMerge.html
- Unity version control settings: https://docs.unity3d.com/Manual/Versioncontrolintegration.html
- Plugins and install commands: `env/tools.yaml` in this repository (last verified 2026-12).
- Last verified: 2026-12.
