# Architecture

Forjia lets a person with no knowledge of game tools build a game with any AI agent,
from a game-jam prototype to a AAA production run by milestones. It has three parts:

1. **Skills** (`skills/`): Agent Skills (`SKILL.md` folders) that hold the knowledge and the
   procedures. They work in any agent that reads the open format.
2. **Toolkit** (`src/forjia`, command `forjia`): deterministic Python commands that do repetitive
   work in one call and print a short JSON result. Skills call it instead of improvising code.
3. **MCP server** (`forjia mcp`): a thin server that exposes the same commands, the engine
   contract and the skills themselves to MCP clients that do not read skill folders.

```text
user request
   │
   ▼
gamedev-router ──► gamedev-start (new project: detect host, interview, pick engine, write game.yaml)
   │
   ├─► method      (how work is organised: sheet, PRs, audits, CI, code quality)
   ├─► production  (scope tier, milestones, asset plan, release)
   ├─► craft       (design, levels, story, characters, animation, audio, UX, ...)
   ├─► tools       (Blender, Material Maker, ArmorPaint, Krita, GIMP, Tiled, audio tools)
   ├─► bridges     (tool → engine: export, import, packing, build)
   └─► engines     (engine-godot, engine-unity, engine-unreal, engine-o3de, engine-cryengine
                    + engine-specific coding skills such as godot-gdscript, unity-physics)
                         │
                         ▼
                   forjia (CLI / MCP) ──► official engine MCP when present, else engine CLI
```

## Layers

| Layer | Owns | Examples |
|---|---|---|
| core | Entry, routing, conventions, verification, tool setup | `gamedev-router`, `gamedev-start`, `asset-conventions`, `verify`, `tool-setup` |
| method | How the work is run and how code stays maintainable | `gamedev-method`, `game-code-quality`, `game-sheet-template` |
| production | Scope tiers, milestones, asset plans, release | `scope-and-milestones`, `asset-production-plan`, `release-checklist` |
| craft | Professional knowledge of each discipline, with review gates | `design-pillars`, `level-design`, `endings`, `character-design`, `audio-mix` |
| tools | Getting the most out of each content tool | `blender-modeling`, `materials-procedural`, `art-2d`, `tilemaps` |
| bridges | Moving content from a tool into an engine | `blender-to-engine`, `textures-to-engine`, `audio-to-engine`, `build-and-ship` |
| engines | Operating each engine through the common contract, plus engine coding skills | `engine-godot`, `engine-unreal`, `godot-physics`, `unreal-niagara` |
| genres | Whole-game structure for a known genre (vendored from upstream) | `platformer`, `rpg`, `roguelike`, `visual-novel` |

Skills live flat in `skills/<name>/` so every agent and installer can discover them.
The layer, origin and review state of each skill are recorded in [`catalog.yaml`](../catalog.yaml).
Skills vendored from awesome-gamedev-agent-skills carry `source: upstream@<commit>`; how each one
was reviewed is in [UPSTREAM-REVIEW.md](UPSTREAM-REVIEW.md).

## Project state: `game.yaml`

`gamedev-start` writes `game.yaml` at the root of the game project. Every other skill reads it
before acting. The schema is [`schemas/game.schema.json`](../schemas/game.schema.json).

```yaml
game:
  name: lantern-keeper
  pitch: A lighthouse keeper defends the coast from storms that carry memories.
  dims: 3d                 # 2d | 2.5d | 3d
  genre: action-adventure
  art_style: stylized-low-poly
  scope: indie             # jam | indie | aa | aaa
  targets: [windows, linux]
  multiplayer: none        # none | local | online
host:
  os: linux
  arch: x64
  gpu: {vendor: nvidia, vram_gb: 8}
  ram_gb: 32
engine:
  name: godot              # godot | unity | unreal | o3de | cryengine | other
  version: "4.8"
  language: gdscript
  access: [cli, mcp]       # how forjia reaches it, best first
tools:
  modeling: {name: blender, version: "5.0", access: [cli, mcp]}
  materials: {name: material-maker, access: [cli]}
conventions:
  units: meters
  up_axis: y
  exchange_3d: gltf
  exchange_audio: ogg
budgets:
  triangles_hero_character: 30000
  texture_memory_mb: 1024
  build_size_mb: 2000
milestone: prototype       # concept | prototype | vertical-slice | alpha | beta | release
```

## Scope tiers

The same skills scale with `game.scope`. Each skill has a `## Depth by scope` section that says
what changes per tier. Defaults:

| Tier | Typical team / time | Documents | Review gates | Testing |
|---|---|---|---|---|
| jam | 1 person, days | One-page pitch | Gates marked *always* | Play it |
| indie | 1–5 people, months | Short GDD, asset list | All gates of the skills in use | Unit tests on logic, playtests each milestone |
| aa | 5–50 people, 1–2 years | GDD per pillar, bibles for story and art | All gates, second reviewer for story and art | CI per engine, performance budgets enforced |
| aaa | 50+ people, years | Full documentation set, milestone reviews | All gates, external reviewers | Full CI, soak tests, platform certification |

An AI does not build a AAA game in one session. AAA scope means the skills apply in full depth,
milestone by milestone, with the person making the vision decisions.

## Engine contract

Every engine skill implements the same twelve operations so that craft, tools and bridges never
depend on a specific engine. See [`ENGINE-CONTRACT.md`](ENGINE-CONTRACT.md).

## Toolkit and MCP server

See [`TOOLKIT.md`](TOOLKIT.md) for every command, the output envelope and the rules that scripts follow.

## Installation

See [`INSTALL.md`](INSTALL.md). One command (`forjia install`) links the skills into every
detected agent, registers the MCP server and prepares the tools.

## Upstream skills

Engine coding, discipline and genre skills come from
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
(Apache-2.0). Each one is reviewed and either adopted, improved or replaced. The state of each
review is in [`UPSTREAM-REVIEW.md`](UPSTREAM-REVIEW.md).
