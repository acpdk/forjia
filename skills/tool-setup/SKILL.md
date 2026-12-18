---
name: tool-setup
description: >
  Installs and configures the tools a game project needs so agents can use every one of them
  with no window and no clicks: runs forjia setup plan and apply, unpacks command-line tools,
  adds Godot add-ons and export templates, enables Unreal plugins in the project file, lists the
  one-time account steps (Epic, Unity) before any run, keeps MCP configs safe and sets up Git
  LFS per engine. Use for "install Blender", "the tool is missing", exit code 3 or "set up Git". Not for choosing
  the engine (use gamedev-start) or file naming rules (use asset-conventions).
---

# Tool setup

Get every tool in `game.yaml` installed and configured the same way on every machine, usable by
agents from the command line, and safe. The outcome is a `forjia setup plan` with nothing left
but the one-time account prerequisites the person has done, and a `forjia doctor` that passes.
Every tool in `env/tools.yaml` runs without a window; a tool that needs a person at its window
is not offered.

## When to use

- After `gamedev-start` writes `game.yaml`, and whenever a tool is added to it.
- A `forjia` command exits with code 3 (`data.missing_tool`).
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

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Install the missing tools now? | Install all now (recommended: everything works from the start) / only the essentials now / show me each one first | *Always*, at step 3, before any install |
| Add the optional extras (like gdUnit4 for Godot)? | Skip them for now (recommended: the essentials cover the workflow) / add the optional ones for your tools | At step 3 when the plan lists optional plugins |

## Workflow

1. **Plan.** `forjia setup plan` (add `--tools imagemagick,fluidsynth` for tools not yet in
   `game.yaml`). Each action has `kind` (`install`, `plugin`, `prerequisite`, `command`,
   `repo-file`) and `safe`.
2. **Show the plan** in plain language: what gets installed, from where, and why. Installs use
   only commands from each project's documentation or the package manager's official catalogue
   (`env/tools.yaml`), or an official archive that forjia unpacks into `~/.forjia/tools/`.
3. **Get a yes.** In a one-shot run the kickoff already answered it: install only when
   `.forjia/brief.json` has `allowed.install_tools: true`, and never paid tools unless
   `allowed.paid_tools` is true; otherwise use what is installed and record the choice.
   Guided: ask the install card, and the optional-extras card when the plan lists
   optional plugins. Nothing is installed or changed before the person agrees.
4. **Apply.** `forjia setup apply --dry-run`, read it, then `forjia setup apply --yes`. It runs
   package installs, unpacks archives (butler, steamcmd, astcenc), copies Godot add-ons (GUT)
   into `addons/` and enables them in `project.godot`, downloads Godot's export templates for the
   installed version, enables the Python plugin in the `.uproject`, and writes `.gitattributes`
   and `.gitignore`. No editor opens.
5. **Prerequisites** that need the person's own account or licence (Epic Games for Unreal, a
   Unity licence) come back as `prerequisite` actions. They belong before the run: in a one-shot
   run `gamedev-start` lists them at kickoff; if one is missing mid-run, switch to an engine that
   needs none (`recommend_engine.py`) and record the switch, never wait.
6. **MCP configs.** Agents use forjia's own MCP server and command-line tools; servers that
   drive an open editor are not set up, because they need the editor's window. Check every agent
   config with `python scripts/check_mcp_config.py CONFIG...` (exit 0 required) and follow
   [MCP security](references/mcp-security.md) for any server already there.
7. **Repository.** Confirm `.gitattributes` and `.gitignore` for the engine, Git LFS installed,
   and locking for unmergeable files. Details per engine in [Git LFS per engine](references/git-lfs.md).
8. **Verify.** `forjia doctor` (all tools respond), `forjia setup plan` (only declined items remain),
   `git lfs env` (LFS active). Report with `verify`'s template.

## Defaults

| Item | Default | Source |
|---|---|---|
| Package managers | Windows winget (then scoop), macOS Homebrew, Linux Flatpak (then the distribution's) | `env/tools.yaml` |
| Godot | GUT always (headless tests), export templates always, gdUnit4 optional; all by `setup apply` | `env/tools.yaml` |
| Blender | Run headless (`blender -b`); forjia's scripts set metric units and use the bundled glTF add-on | `env/tools.yaml` |
| Unity | Batch mode (`-batchmode -nographics`) after a one-time licence activation | `env/tools.yaml`, Unity manual |
| Unreal | `UnrealEditor-Cmd`; Python Editor Script Plugin enabled in the `.uproject` | `env/tools.yaml` |
| 2D and texture work | ImageMagick, Inkscape command line | `env/tools.yaml` |
| Audio and music | ffmpeg, sox, FluidSynth with a General MIDI SoundFont, Piper for voices | `env/tools.yaml` |
| Captures on a server | Xvfb with Mesa software rendering on Linux | `env/tools.yaml` |
| Store uploads | butler and steamcmd installed; the upload itself is the person's handoff | `env/tools.yaml` |
| MCP transport | stdio first; local HTTP bound to 127.0.0.1 only | MCP specification, transports |
| MCP versions | Exact version pins (`pkg==1.2.3`, `pkg@1.2.3`, image digests); upgrades in their own commit | common practice |
| Secrets | Environment references (`${NAME}`), never literal values in config files | MCP security best practices |
| Git LFS | All binary art, audio, video, fonts, archives; `lockable` for Unreal `.uasset` / `.umap` | `env/gitattributes/` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine, ImageMagick, sox and Git. LFS still on. |
| indie | Full plan; tool versions recorded in `game.yaml`. |
| aa | Every machine uses the same tool versions (written in `game.yaml`), setup scripted with `forjia setup apply`; LFS locking enforced; Xvfb on build servers. |
| aaa | As aa, plus a hosted LFS or Perforce-class server sized for the content, tool updates scheduled per milestone. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Tools respond | `forjia doctor` | `data.problems` empty |
| Nothing left undone | `forjia setup plan` | only prerequisites the person has done |
| MCP configs safe | `python scripts/check_mcp_config.py ~/.claude.json .mcp.json ...` | exit 0 |
| LFS active | `git lfs env` and, after a commit with binaries, `git lfs ls-files` | binaries listed |
| Engine opens | `forjia engine run --seconds 5` | exit 0 |

## Gotchas

- **Installing without asking** → the person loses trust and control → plan, explain, wait for yes.
- **Inventing an install command** → may install the wrong package → use only `forjia setup plan` output;
  if a tool has none, give the official download page.
- **A tool that only works through its window is installed** → the run stalls waiting for a
  person → only tools in `env/tools.yaml`; each says how agents run it (`headless`).
- **Capture fails with "no display" on a server** → no X server → install `xvfb`; forjia wraps
  captures in `xvfb-run` when there is no display.
- **MCP server listening on 0.0.0.0** → anyone on the network can drive it → bind 127.0.0.1.
- **`uvx some-mcp` without a version** → the code that runs changes silently → pin it and review upgrades.
- **Binary files committed before `.gitattributes`** → they sit in normal Git history → set up LFS
  first; migrating later needs `git lfs migrate`, which rewrites history (ask first).
- **Two people edit the same `.uasset`** → unmergeable conflict, one loses work → `git lfs lock FILE` before editing.
- **Unity merges break scenes** → binary serialisation → check `ProjectSettings/EditorSettings.asset`
  has `m_SerializationMode: 2` (Force Text) and visible meta files; configure UnityYAMLMerge.
- **Exit 3 again after install** → the tool is not on PATH or a new terminal is needed → restart the
  agent's shell, then `forjia env detect`.
- **Installing an optional plugin because it was in the list** → the person did not choose it
  → ask the optional-extras card; skipped extras stay out of `game.yaml`.

## Explain to the user

"I installed Blender, the Godot engine and the command-line tools for images and sound using
your computer's official app store, so the AI can use all of them on its own without opening
any window. Large art files are stored with Git LFS, which keeps the project history fast and
safe."

## Resources

- [MCP security](references/mcp-security.md): read before adding any MCP server to an agent.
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
