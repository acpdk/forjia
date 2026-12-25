# Architecture

ForjIA lets a person with no knowledge of game tools build a game with any AI agent,
from a game-jam prototype to a AAA production run by milestones. How to use it, with examples:
[USAGE.md](USAGE.md). It has three parts:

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
gamedev-start (detect host, one kickoff round of questions, recommend an engine: three.js only for prototypes, write game.yaml)
   │
   ├─► one shot (default) ──► .forjia/brief.json ──► game-orchestrator ──► role agents
   │                                                    (plan, batches,      (designer, programmer,
   │                                                     review, checkpoints) artist, audio, ui, qa,
   │                                                                          reviewer, guardian, reader)
   ▼
gamedev-router (guided mode, request by request)
   │
   ├─► method      (how work is organised: sheet, PRs, audits, CI, code quality)
   ├─► production  (scope tier, milestones, asset plan, release)
   ├─► craft       (design, levels, story, characters, animation, audio, UX, ...)
   ├─► tools       (headless: Blender, Material Maker, Inkscape, ImageMagick, Tiled, audio tools)
   ├─► bridges     (tool → engine: export, import, packing, build)
   └─► engines     (engine-godot, engine-unity, engine-unreal, engine-o3de, engine-cryengine,
                    engine-threejs + engine-specific coding skills such as godot-gdscript,
                    unity-physics, threejs-scene-setup)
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

## One-shot runs

The default way to make a game. All questions are asked once, at kickoff; then the game is built
from start to release without stopping. Modelled on long autonomous runs with a checkable goal
(Codex persistent mode) and on orchestrators that give each worker a file-ownership contract and
send its work to a fresh reviewer.

1. **Kickoff** (`gamedev-start`): the opening message is read for what it says, implies and
   aims at ([reading the prompt](../skills/gamedev-start/assets/reading-the-prompt.md)); at most
   four key cards are asked in one prompt, the rest is inferred or decided and read back on the
   start card. The choices cover build mode, reach, idea, look, size, platforms, engine, tools,
   content, polish (`effort`), what "finished" means (acceptance criteria) and store pages. The
   answers become `game.yaml` (`collaboration.mode: oneshot` or
   `phased`) and `.forjia/brief.json`. In one shot nothing is asked after the start card; a
   phased run adds four phase stops to the plan (after design, the fun gate, production and
   polish), tasks the orchestrator handles itself by asking one to three key cards, and every
   later task waits for the answers. The brief's `reach` builds the full game or a finished trial
   of one level or a few; `orchestrate.py extend` later grows the trial into the full game from
   the same design, reopening only what must replay.
2. **Plan** (`game-orchestrator`, `orchestrate.py init`): the brief expands the
   [plan template](../skills/game-orchestrator/assets/plan-template.json) into
   `.forjia/plan.json`: eight phases (setup, design, prototype, fun gate, production, systems,
   polish, release), each task with a role, the skills to load, the paths it owns, its
   dependencies and acceptance checks. The
   [engine table](../skills/game-orchestrator/assets/engine-skills.json) turns the template's
   placeholders into the skills, folders and settings files of the brief's engine, look and
   stores. A bigger scope adds tasks; it never
   adds a stop. The first delivery is complete and playable, with each QA case played once;
   `orchestrate.py polish` then adds a round of improvement passes and the finest cases when the
   person asks.
3. **Batches**: `orchestrate.py next` returns ready tasks whose owned paths do not overlap, and
   each goes to a role worker: the plugin agents in [`agents/`](../agents) for Claude Code,
   generated from the role briefs by `scripts/sync_agents.py`; the same briefs as general
   subagents or sequential steps in other hosts.
4. **Verify and review**: the orchestrator checks that each worker changed only its paths and
   runs its checks; a fresh `game-reviewer` accepts or returns a fix list, and for creative
   tasks a fresh `game-guardian` does the same against the person's seed and the style bible
   (`game-soul`), so generic work is returned even when its checks pass. At `jam` scope the plan
   joins tasks that overlap and one agent does both checks. Only a blocker sends a task back; the
   judges' other notes wait for the polish round. A task that writes what characters say reaches its
   judges only after a `game-reader`, who gets nothing but the text as the player meets it, has
   understood every line (`narrative-review`, `cold_gate.py`). Three returns fail
   the task, which is split or simplified, never left blocking.
5. **Checkpoints**: after every batch the plan, `.forjia/progress.md` and a commit are saved;
   each finished phase gets a git tag and a token report; milestones in `game.yaml` move as
   phases finish. A new session resumes from the plan, and `forjia supervise` starts that
   session by itself when one ends early, so a long run continues without a person.
6. **Gates without people**: a core-loop card (`docs/core-loop.json`) is checked before any
   code, and the fun gate runs in bot mode (bot playthroughs measured from JSONL logs plus a
   fresh reviewer's rubric verdict, `fun-review`); a bot plays every level through the game's own controls
   in any engine and the build passes only when every level is finished from its start without
   cheats (`playthrough-bot`); a test plan built from the mechanics sheet and the menu flow
   gives every mechanic, limit, combination, menu screen, button, cancel and game flow its own
   bot case that checks the state before and after the input, and the release waits until
   every case passes on the release build (`feature-qa`); captures are judged beside the concept art by a reviewer with
   vision (`visual-review`); every "the person confirms" step goes to a reviewer agent.
   Steps that need the person's own accounts or money (store uploads) become handoffs.
7. **Report**: `docs/one-shot-report.md` lists the acceptance evidence, every decision taken
   without asking, the handoffs and the cuts.

The rules every skill follows in a one-shot run are the
[autonomy contract](../skills/game-orchestrator/references/autonomy-contract.md). Every skill's
`## Decision points` says what happens in a one-shot run; the validator checks it.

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
  name: godot              # godot | unity | unreal | o3de | cryengine | threejs | other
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
collaboration:
  mode: oneshot            # oneshot (default for new games) | guided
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

Every scope runs every phase in a one-shot run. A larger scope means more tasks
and more review, so the run takes longer (hours for a jam game, days for the
largest), and more steps become handoffs that only the person can do (platform accounts, voice
actors, paid assets). In guided mode the same skills apply milestone by milestone.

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
