# Forjia

Make games with AI, from a one-screen jam game to a large 3D project, without knowing the tools
first. Forjia gives any AI agent (Claude, ChatGPT/Codex, Antigravity, OpenCode, Gemini CLI,
Cursor, Copilot) the professional knowledge of each game discipline and the commands to operate
the engines and content tools.

- **134 skills** in the open [Agent Skills](https://agentskills.io) format: design, levels, combat,
  economy, story, endings, dialogue, characters, modeling, animation, lighting, effects, sound,
  music, UI, accessibility, localization, performance, playtesting and release.
- **Five engines** behind one contract: Godot, Unity, Unreal Engine, Open 3D Engine (O3DE) and
  CRYENGINE. The agent asks which engine to use when a project starts and recommends one from
  your computer and your idea.
- **Open-source content tools**: Blender, Material Maker, ArmorPaint, Krita, Inkscape, GIMP,
  LibreSprite, Tiled, LDtk, Audacity, LMMS, ffmpeg and sox.
- **The `forjia` toolkit**: a command line and an MCP server that detect your computer, validate
  assets, export from Blender with the right settings for each engine, measure loudness, run
  engine operations and check the results. Every command answers in JSON for the agent.
- **Review gates**: every skill ends with a check that produces an artifact (a render, a report,
  a log), so "done" means verified, not "the model thinks so".

## Install

macOS or Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 | iex
```

The installer gets [uv](https://docs.astral.sh/uv/) if needed, installs `forjia`, links the skills
into every AI agent it finds and registers the MCP server. While the repository is private, clone
it and run `./install.sh --local` (or `.\install.ps1 -Local`). Details, other agents and
uninstalling: [docs/INSTALL.md](docs/INSTALL.md).

## Use

Open your AI agent in an empty folder and say what you want:

> I want to make a small 3D game about a lighthouse keeper.

The `gamedev-start` skill checks your computer, asks a few plain questions (2D or 3D, style,
size, platforms), recommends an engine and the tools to install, and creates the project. From
then on, ask for what you want to see ("add a boss", "the jump feels floaty", "make the music
change in combat") and `gamedev-router` picks the skills that own it.

## How it is organised

| Layer | What it holds | Examples |
|---|---|---|
| core | Entry, routing, conventions, verification, tool setup | `gamedev-start`, `gamedev-router`, `verify` |
| method | How changes are made, reviewed and kept maintainable | `gamedev-method`, `game-code-quality` |
| production | Scope, milestones, asset plans, release | `scope-and-milestones`, `release-checklist` |
| craft | Professional knowledge per discipline | `level-design`, `endings`, `character-design`, `audio-mix` |
| tools | Getting the most from each content tool | `blender-modeling`, `materials-procedural`, `tilemaps` |
| bridges | Moving content from a tool into an engine | `blender-to-engine`, `textures-to-engine`, `build-and-ship` |
| engines | Each engine through the common contract, plus coding skills | `engine-godot`, `engine-unreal`, `godot-physics` |
| genres | Whole-game structure for known genres | `platformer`, `rpg`, `visual-novel` |

Every skill and its layer is listed in [catalog.yaml](catalog.yaml). Design:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Engine operations:
[docs/ENGINE-CONTRACT.md](docs/ENGINE-CONTRACT.md). Commands: [docs/TOOLKIT.md](docs/TOOLKIT.md).

## Engine support

| Engine | Access | Status |
|---|---|---|
| Godot 4.x | CLI (headless), optional MCP add-on | Tested with a real Godot binary |
| Unity 6 | Official Unity MCP, batch mode CLI | Commands built, not yet run against Unity |
| Unreal Engine 5 | Built-in MCP (experimental), editor command line, RunUAT | Commands built, not yet run against Unreal |
| O3DE | `o3de` CLI, Editor Python | Experimental |
| CRYENGINE | Manual steps with checks | Experimental; Windows only, no public updates since 2022 |

## Credits

Forjia includes 79 skills from
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
(Apache-2.0) and replaces four of its skills with its own. What was kept and changed:
[docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
