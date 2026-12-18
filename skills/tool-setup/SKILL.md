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
- `.forjia/decisions.json`: choices already taken (an install answer from `gamedev-start`
  counts). Ask the cards in Decision points that are not recorded there.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Install the missing tools now? | Install all now (recommended: everything works from the start) / only the essentials now / show me each one first | *Always*, at step 3, before any install |
| Add the optional extras (like gdUnit4 for Godot or AI Diffusion for Krita)? | Skip them for now (recommended: the essentials cover the workflow) / add the optional ones for your tools / show me each one | At step 3 when the plan lists optional plugins |
| Let the AI see and change what is open in your editor (for example Blender)? | No: the AI works through files and commands (recommended: fewer programs running, nothing listening) / yes, connect it to the editor through a reviewed, pinned MCP server | *Always*, before step 6 when the engine or a tool can use `mcp` access |
| How do you want to do the steps I cannot do for you? | One at a time, with a screenshot check when unclear (recommended) / all as one numbered list | At step 5 when manual steps remain |

## Workflow

1. **Plan.** `forjia setup plan` (add `--tools krita,ffmpeg` for tools not yet in `game.yaml`).
   Each action has `kind` (`install`, `plugin`, `setting`, `command`, `repo-file`) and `safe`.
2. **Show the plan** in plain language: what gets installed, from where, and why. Installs use
   only commands from each project's documentation or the package manager's official catalogue
   (`env/tools.yaml`); everything else is a link to the official download page.
3. **Get a yes.** In a one-shot run the kickoff already answered it: install only when
   `.forjia/brief.json` has `allowed.install_tools: true`, and never paid tools unless
   `allowed.paid_tools` is true; otherwise use what is installed and record the choice.
   Guided: ask the install card, and the optional-extras card when the plan lists
   optional plugins. Nothing is installed or changed before the person agrees.
4. **Apply.** `forjia setup apply --dry-run`, read it, then `forjia setup apply --yes`. Safe
   actions run (package installs, `git lfs install`, `.gitattributes`, `.gitignore`); the rest
   come back as numbered steps for the person.
5. **Walk the manual steps** in the way the manual-steps card chose: plugin installs inside editors and settings such as
   Blender units or Unity *Force Text* serialisation. Ask for a screenshot when a step is unclear.
6. **MCP servers** (only when the editor-link card said yes, so `engine.access` or a tool's
   `access` lists `mcp`): follow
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
- **Installing an optional plugin because it was in the list** → the person did not choose it
  → ask the optional-extras card; skipped extras stay out of `game.yaml`.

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
- Engine skills (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`,
  `engine-cryengine`, `engine-threejs`): how forjia reaches each engine once installed.
- `decision-cards`: how every question here is asked.

## Sources

- MCP specification, transports (local servers bind to localhost, validate Origin): https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
- MCP security best practices: https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices
- Git LFS and file locking: https://git-lfs.com and https://github.com/git-lfs/git-lfs/wiki/File-Locking
- Unity smart merge (UnityYAMLMerge): https://docs.unity3d.com/Manual/SmartMerge.html
- Unity version control settings: https://docs.unity3d.com/Manual/Versioncontrolintegration.html
- Plugins and install commands: `env/tools.yaml` in this repository (last verified 2026-12).
- Last verified: 2026-12.
