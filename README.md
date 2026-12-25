# ForjIA

[![ci-fast](https://github.com/acpdk/forjia/actions/workflows/ci-fast.yml/badge.svg)](https://github.com/acpdk/forjia/actions/workflows/ci-fast.yml)
[![ci-full](https://github.com/acpdk/forjia/actions/workflows/ci-full.yml/badge.svg)](https://github.com/acpdk/forjia/actions/workflows/ci-full.yml)

Make games with AI, from a one-screen jam game to a large 3D project, without knowing the tools
first. ForjIA gives any AI agent (Claude, ChatGPT/Codex, Antigravity, OpenCode, Gemini CLI,
Cursor, Copilot) the professional knowledge of each game discipline and the commands to operate
the engines and content tools.

- **195 skills** in the open [Agent Skills](https://agentskills.io) format: design, levels, combat,
  economy, story, endings, complete games, dialogue, characters, modeling, animation, facial animation,
  lighting, colour, composition, cinematography, storyboards, colour grading, effects, shaders
  (toon, water, volumes, GPU compute, Unity, Unreal and three.js), sound, music, UI,
  accessibility, localization, performance and GPU profiling, playtesting, PC and mobile design
  and release; advanced netcode (prediction, rollback, determinism), runtime animation (IK,
  ragdolls, springs, motion matching), pathfinding and crowds, terrain, foliage, open-world
  streaming and LOD, vehicles and destruction, ECS, data-driven content and modding, and
  strategy, racing, fighting, stealth and metroidvania games.
- **three.js for quick prototypes, an engine for the finished game**: a prototype opens in the
  browser with no editor or account; for the full game ForjIA recommends Godot, Unity or Unreal
  Engine from your game, targets, computer and team, and you choose. Open 3D Engine (O3DE) and
  CRYENGINE work behind the same contract. The skills of an engine load only when a game uses it.
- **Content tools that run without a window**: Blender (headless), Bob, Material Maker, Inkscape,
  ImageMagick, Tiled, FluidSynth, Piper, ffmpeg and sox, so agents make 2D, 3D, textures, sound
  and music alone. Free assets come first, CC0 before anything else: textures and HDRIs from
  Poly Haven and ambientCG, GLB models from the Open Source 3D Assets registry, sounds from
  Freesound and packs such as Kenney; an asset is made from scratch only when you ask for it or
  no free one fits the style.
- **The `forjia` toolkit**: a command line and an MCP server that detect your computer, validate
  assets, export from Blender with the right settings for each engine, measure loudness, run
  engine operations and check the results. Every command answers in JSON for the agent.
- **Fewer tokens**: scripts read for the model. Logs and test reports arrive as their distinct
  errors with counts, captures as small copies sent only when they change, the project as a
  searchable map, unchanged checks are skipped, and a meter compares each phase's spend with
  the token budget you chose. Every summary keeps a `--full` view.
- **Watch it being made**: `forjia watch` opens a local page with the tasks, the newest captures,
  what has to be fixed and the game as soon as it can be played. It reads files ForjIA already
  writes, so it spends no tokens.
- **Steps any model must follow**: a skill is text a model may skip, so ForjIA also enforces
  its steps. `forjia flow next` checks the game's files and names the one step to do now, and
  hooks in Claude Code, Codex, Gemini CLI and Cursor refuse game code before the design, keep
  a one-shot run going while a step fails, and refuse QA reports the model writes by hand.
  Powerful or small, the model follows the same path.
- **Review gates**: every skill ends with a check that produces an artifact (a render, a report,
  a log), so "done" means verified, not "the model thinks so".
- **A bot that plays it**: in Godot, Unity, Unreal or the browser, a bot uses the game's own
  controls to walk each level, talk to the characters and finish the quest; a build passes only
  when every level is finished from its start without cheats. A reviewer with vision compares
  the screenshots with the concept art for odd poses, wrong proportions and lighting. Before
  release, every mechanic, mechanic limit, menu screen and button gets its own bot case that
  checks the game before and after the input (`feature-qa`), so dead buttons do not ship.
- **Fun by design**: before any code, a core-loop card says what the player does again and
  again, why it is fun and which shipped games prove it; after each bot round a fresh reviewer
  scores the play against a ten-point rubric and sends weak loops back (`fun-review`).
- **One shot or by phases**: you answer one round of questions, then an orchestrator and nine
  role agents (design, code, art, audio, UI, QA, a reviewer, a soul guardian and a cold reader) build the whole
  game, start to finish, without stopping to ask; or by phases, stopping only to ask a few key
  choices as cards at the end of each phase. You can also build one finished test level (or a
  few) first and say "extend to the full game" later.
- **Games with a soul**: the first question asks for the moment you would tell a friend about;
  then you choose among three ideas that start from random points and from what worked in real
  games, never from an invented example; every key choice discards the five obvious ones, a style bible takes its references
  from outside games, and the soul guardian rejects clichés and anything that looks like a known
  game.
- **One game, with music**: music in every state and a sound for every event are essential, never
  cut, and bot logs prove the player hears them; the style bible gives art, scenery, UI, music
  and effects one direction, and the guardian rejects anything that looks or sounds like another
  game.

## Install

The easiest way: copy this prompt and paste it into your AI agent (any agent that can run
commands: Claude Code, Codex, Gemini CLI, OpenCode, Antigravity, Cursor, Copilot in agent mode).
It checks your computer, installs ForjIA, verifies it and leaves everything ready to make a game.

<!-- agent-install-prompt:start -->
```text
Install ForjIA (https://github.com/acpdk/forjia), the game-development skills and toolkit, on
this computer, verify it and leave it ready to make games. Answer me in my language. Follow the
steps in https://raw.githubusercontent.com/acpdk/forjia/main/docs/AGENT-INSTALL.md (section
"Steps for the agent"); if you cannot read that page, do this:

1. Check first, change nothing: my OS and shell, which AI agent you are, whether git, curl (or
   PowerShell) and uv exist, and whether `forjia` is already installed (`forjia --version`).
   Tell me in a few lines what you will install and where, then go ahead.
2. Install or update with the official installer, without sudo or administrator rights:
   macOS/Linux: curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh | sh
   Windows (PowerShell): irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 | iex
   If `forjia` is not on PATH afterwards, run it from the folder `uv tool dir --bin` prints.
3. Verify: `forjia doctor` must answer "ok": true, `forjia skills list` must list the skills, and
   doctor's "mcp_registered" must include you. If you are missing, run
   `forjia install --agents <your id>` (claude-code, codex, antigravity, opencode, gemini-cli,
   cursor, vscode-copilot, or agents for any other) and run doctor again. When a command fails,
   read its JSON "summary" and "next", fix the cause and retry once.
4. Check what this computer can make: run `forjia env detect` and tell me the OS, CPU, RAM, GPU,
   which engines and content tools (Node.js, Blender, ffmpeg...) are already here, and whether
   three.js, which ForjIA uses for quick prototypes, and an engine for a finished game (Godot,
   Unity or Unreal) are ready to run.
5. Finish with a short report: what you installed, what doctor says, and only the steps that need
   me (restart this agent so it loads the skills and the forjia MCP server; an Epic Games account
   for Unreal or a Unity Hub sign-in only if I want those engines; an optional FREESOUND_API_KEY
   set in my terminal, never pasted into the chat). End with the first sentence I can say to
   start a game, like "I want to make a small game about ...".

Never disable TLS checks, never ask for passwords or keys in the chat, and never install an
engine now: the game's kickoff installs what each game needs after I agree.
```
<!-- agent-install-prompt:end -->

What the agent does at each step and how it fixes problems:
[docs/AGENT-INSTALL.md](docs/AGENT-INSTALL.md).

Or install it yourself. macOS or Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 | iex
```

The installer gets [uv](https://docs.astral.sh/uv/) if needed, installs `forjia`, links the skills
into every AI agent it finds and registers the MCP server. From a clone, run `./install.sh --local` (or
`.\install.ps1 -Local`). Details, other agents and
uninstalling: [docs/INSTALL.md](docs/INSTALL.md).

## Before you start

Only these steps need you, and only once, because they need your own accounts:

- **Unreal Engine** (only if you ask for it): create an Epic Games account, accept the EULA and install
  Unreal Engine 5. Every later step runs from the command line with no editor window.
- **Unity** (only if you ask for it): sign in to Unity Hub, activate a licence and install an editor.
- **Optional, more free sounds**: set a free Freesound key as `FREESOUND_API_KEY` in the terminal
  before you open the agent. Never paste keys into the chat.

Godot and three.js need no account; after you agree, the kickoff installs most tools itself and
gives you a numbered step for any it cannot. Details: [docs/USAGE.md](docs/USAGE.md#1-before-you-start).

## Use

Open your AI agent in an empty folder and say what you want:

> I want to make a small 3D game about a lighthouse keeper.

A first message that already gives the seed, the look, the size and the rest saves cards and
gives a sharper game: the guide and a template to copy are in **[docs/PROMPTS.md](docs/PROMPTS.md)**.

The `gamedev-start` skill checks your computer and reads your first message, however short, for
what it says, what it implies and the goal behind it. You decide what the game includes: whatever
your words leave in doubt is asked as decision cards, up to four at a time, and "you decide the
rest" ends the questions. Each card has a few concrete options, one recommended, and always a
last option to say exactly what you want in your own words; "you decide" works on every card.
Then a start card reads every answer back (said, inferred or decided), and one tap changes any
of them before building starts.

```text
What should the player feel?
  1. The calm of keeping something alive through the night (recommended)
  2. The guilt of a light you cannot keep on for everyone
  3. The pride of a small job nobody sees
  4. Other: say it in your own words
```

A specific seed makes a game nobody else would make: "my grandfather kept a radio on all night
in case a boat called" gives far more than "I like the sea".

Then it builds the whole game in one go (`game-orchestrator`): it plans every phase from setup
to release, sends each task to a role agent, checks the result, has a separate reviewer accept
it, saves its progress after every step and resumes on its own if the session ends (open the
agent in the same folder and say "continue the run"). A bigger game only takes longer. At the
end you get the builds, captures and `docs/one-shot-report.md`: every decision it took for you,
plus the steps only you can do, such as uploading to a store.

Want to see it grow? Choose "by phases" on the first card: the same run stops after design, the
first playable, the whole game and the polish, and asks you only the key choices. Not sure about
the idea yet? Choose "one test level" on the second card: you get one finished level, and "extend
to the full game" builds the rest from the same design without redoing it. Prefer to steer every
step? Choose "step by step": then you ask for what you want to see and `gamedev-router` picks the
skills that own it.

| You say | Skills it uses |
|---|---|
| "The jump feels floaty." | `game-feel`, `platformer` |
| "It works but it is boring." | `fun-review`, `find-the-fun` |
| "It feels generic, give it some soul." | `game-soul` |
| "Test every menu and button before release." | `feature-qa` |
| "Make a phone version too." | `platform-profile` |
| "The level looks empty, and the boxes repeat." | `set-dressing`, `lighting-and-mood` |
| "I want the whole game to look like a film." | `cinematography`, `set-dressing`, `color-grading-and-post` |
| "Make the intro look like a film." | `storyboard-and-previs`, `cinematography`, `color-grading-and-post` |
| "Give it cel shading with outlines and a sea with foam." | `toon-shading`, `water-shaders` |
| "Make the music change when a fight starts." | `adaptive-music`, `music-production` |
| "The game stutters when entering a new area." | `loading-and-streaming` |
| "I have never published a game. Guide me." | `publish-guide`, `privacy-policy` |
| "Prepare a build for itch.io." | `build-and-ship`, `itch-publish` |
| "Publish it on Google Play and the App Store." | `store-listing`, `google-play-publish`, `apple-publish` |

Which engine you get: three.js for a quick prototype. For a finished game ForjIA recommends an engine
and you choose; any engine you name wins, three.js included. You are told when your computer cannot run the engine you name.

How many tokens it spends is your choice at kickoff: **maximum**, **balanced** (default) or
**minimum**. The budget picks the model tier and effort of each role agent and the review
rounds; design, code and the soul check never run on a weaker model than the rest. It works the same in
Claude Code, Codex, Gemini CLI and OpenCode (`forjia install` writes the role agents for each),
and the others run the roles as general subagents. Tiers, prices and set-up per agent:
**[docs/MODELS.md](docs/MODELS.md)**.

The full guide, with every kickoff card, good and weak answers, what the run produces, the
toolkit by hand and troubleshooting: **[docs/USAGE.md](docs/USAGE.md)**.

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

Every skill and its layer is listed in [catalog.yaml](catalog.yaml). Guide:
[docs/USAGE.md](docs/USAGE.md). Design:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Engine operations:
[docs/ENGINE-CONTRACT.md](docs/ENGINE-CONTRACT.md). Commands: [docs/TOOLKIT.md](docs/TOOLKIT.md).

## Engine support

| Engine | Access | Status |
|---|---|---|
| three.js (prototypes) | Node, Vite, Vitest and headless Chromium through Playwright; Electron and Capacitor | Every operation through the CLI; run, capture and the Linux app tested by hand, not yet in CI |
| Godot 4.x | CLI (headless), optional MCP add-on | Tested with a real Godot binary |
| Unity 6 | Official Unity MCP, batch mode CLI | Commands built, not yet run against Unity |
| Unreal Engine 5 | Built-in MCP (experimental), editor command line, RunUAT | Commands built, not yet run against Unreal |
| O3DE | `o3de` CLI, Editor Python | Experimental |
| CRYENGINE | Manual steps with checks | Experimental; Windows only, no public updates since 2022 |

## Principles

Safe on your computer first, then true knowledge, then any agent on any OS, then simplicity:
[docs/FOUNDATIONS.md](docs/FOUNDATIONS.md). What ForjIA promises and the tests that prove it:
[docs/guarantees.md](docs/guarantees.md).

## Status

Version 0.1. Godot is tested against a real Godot 4.8 in CI. Unity, Unreal and O3DE commands
follow the official documentation but have not yet run against real editors, and some of their
operations are still manual steps. Everything known to be missing is in
[docs/debt.md](docs/debt.md); what comes next is in [docs/roadmap.md](docs/roadmap.md).

## Develop

```sh
git clone https://github.com/acpdk/forjia && cd forjia
uv sync --all-extras
uv run python scripts/ci.py fast   # lint, sizes, guarantees, skills, catalog, tests
```

| Path | What |
|---|---|
| `skills/<name>/` | One folder per skill ([AUTHORING.md](docs/AUTHORING.md)) |
| `src/forjia/` | The toolkit: CLI and MCP server |
| `schemas/`, `env/` | `game.yaml` schema; tool install recipes and engine git settings |
| `agents/` | The nine role agents of a one-shot run (Claude Code plugin; `forjia install` writes them for Claude Code, OpenCode, Codex and Gemini CLI) |
| `evals/one-shot/` | Example briefs, from a jam web game to an AAA online game |
| `tests/` | Toolkit, skill scripts and vendored upstream tests |
| `scripts/` | CI checks and the repository settings script |
| `docs/` | Usage guide, first-prompt guide, agent install prompt, models, architecture, contract, toolkit, foundations, guarantees, debt, roadmap |

Contributions: [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

ForjIA includes 63 skills from
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
(Apache-2.0) and replaces four of its skills with its own. What was kept and changed:
[docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
