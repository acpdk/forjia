# Installing ForjIA

ForjIA has two parts: the skills, which are guides your agent reads, and the `forjia` toolkit, a
command and an MCP server your agent uses. The installer sets up both in your user folder, without
administrator rights.

[Ask your agent](#ask-your-agent) · [One command](#one-command) · [Check](#check-the-install) ·
[Update](#updating) · [Uninstall](#uninstalling) · [Engines](#engines-and-tools) ·
[Options](#options) · [What the installer writes](#what-the-installer-writes)

## Ask your agent

The easiest way. Paste this prompt into any AI agent that can run commands on your computer: it
checks the computer, installs ForjIA, verifies it and tells you what is left for you. The steps behind it: [AGENT-INSTALL.md](AGENT-INSTALL.md).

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
   which engines and content tools (Bun, Blender, ffmpeg...) are already here, and whether
   ForjIA Engine, which ForjIA uses unless I ask for another engine, is ready to run (it needs
   Rust, CMake and a C compiler).
5. Finish with a short report: what you installed, what doctor says, and only the steps that need
   me (restart this agent so it loads the skills and the forjia MCP server; an Epic Games account
   for Unreal or a Unity Hub sign-in only if I want those engines; an optional FREESOUND_API_KEY
   set in my terminal, never pasted into the chat). End with the first sentence I can say to
   start a game, like "I want to make a small game about ...".

Never disable TLS checks, never ask for passwords or keys in the chat, and never install an
engine now: the game's kickoff installs what each game needs after I agree.
```
<!-- agent-install-prompt:end -->

## One command

| System | Command |
|---|---|
| macOS, Linux | `curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh \| sh` |
| Windows | `irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 \| iex` |
| From a clone | `./install.sh --local` or `.\install.ps1 -Local` |

What it does:

1. Installs [uv](https://docs.astral.sh/uv/) if it is missing.
2. `uv tool install "forjia[mcp,images,land] @ git+https://github.com/acpdk/forjia"` (Python 3.11+ is
   fetched by uv when needed).
3. `forjia install`: links every skill into each detected agent, registers the `forjia` MCP
   server with it and, in Claude Code, OpenCode, Codex and Gemini CLI, writes the nine role
   agents of a one-shot run (see below), and adds a short ForjIA block to the always-loaded
   instructions file of Claude Code and Codex (see [The instructions block](#the-instructions-block)),
   and adds the flow hooks to Claude Code, Codex, Gemini CLI and Cursor (see
   [The flow hooks](#the-flow-hooks)).
4. `forjia doctor`: checks that the skills, the MCP registration and the tools respond.

## Check the install

```sh
forjia doctor          # ok: true, or the list of what is missing
forjia skills list     # every installed skill
```

Restart your agent so it loads the skills and the MCP server. Then open it in an empty folder and say
"I want to make a game about ..."; [the guide](USAGE.md#3-your-first-game) walks through the rest.

## Updating

Run the installer again. It reinstalls the toolkit, links any new skills and removes the
links of skills ForjIA no longer has (a copy you edited stays); existing links and
the MCP entry are left as they are when they are already correct.

## Uninstalling

```sh
forjia uninstall             # skills, MCP entry, instructions block, hooks and role agents
uv tool uninstall forjia     # then the command itself
```

`forjia uninstall` removes only what `forjia install` added. Your own skills, settings and games stay,
and so does a copied skill you edited. Add `--dry-run` to see what it would remove.

## Engines and tools

ForjIA does not install engines on its own. In a game project, `forjia setup plan` lists what the
game needs (engine, Blender, texture and audio tools, editor plugins) with the install command for
your system, and `forjia setup apply` runs the safe steps after you agree. The `tool-setup` skill
walks the agent through it.

Two engines need a one-time step by you before a run, because they need your own account:
Unreal Engine (Epic Games account, EULA, Unreal Engine 5 installed) and Unity (Unity Hub sign-in,
a licence and an editor). Godot and three.js need none. An optional Freesound key
(`FREESOUND_API_KEY`, set in the environment, never in a file) adds more CC0 sounds. The full
list: [USAGE.md](USAGE.md#1-before-you-start).

## Other routes

- **Claude Code plugin:** `/plugin marketplace add acpdk/forjia`, then `/plugin install forjia@forjia`.
  The plugin lists the same skills as `forjia install`; its MCP server serves the other engines'.
  The plugin's MCP server runs `forjia mcp`, so install the toolkit too
  (`uv tool install "forjia[mcp,images,land] @ git+https://github.com/acpdk/forjia"`).
- **skills CLI:** `npx skills add acpdk/forjia` copies the skills only; install the toolkit as
  above for the commands and the MCP server.

## Options

```sh
forjia install --dry-run                    # show what would change
forjia install --agents claude-code,codex   # only these agents
forjia install --scope project              # into the current project instead of your user folder
forjia install --copy                       # copy instead of symlink (Windows without developer mode)
forjia install --engines godot,unity        # also list these engines' skills (default: ForjIA Engine)
forjia install --no-mcp                     # skills only
forjia install --no-instructions            # no ForjIA block in CLAUDE.md or AGENTS.md
forjia install --no-hooks                   # no flow hooks (the steps are then only advice)
forjia install --budget min                 # role agents for the token budget: max, balanced, min
forjia install --model codex:cheap=gpt-6-luna            # one tier's model in one agent
forjia install --strong-model anthropic/claude-opus-5-5   # OpenCode: strongest and strong tiers
forjia install --fast-model anthropic/claude-sonnet-5-5   # OpenCode: fast and cheap tiers
```

## What the installer writes

The rest of this page is the detail of each file, for anyone who wants to know or change it.

### Where the skills go

| Agent | Skills folder (user) | Skills folder (project) | MCP |
|---|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` | `claude mcp add` / `.mcp.json` |
| Codex CLI, ChatGPT desktop | `~/.agents/skills` | `.agents/skills` | `~/.codex/config.toml` |
| Google Antigravity | `~/.gemini/config/skills` | `.agents/skills` | `~/.gemini/antigravity/mcp_config.json` |
| OpenCode | `~/.config/opencode/skills` | `.opencode/skills` | `~/.config/opencode/opencode.json` |
| Gemini CLI | `~/.gemini/skills` | `.gemini/skills` | `~/.gemini/settings.json` |
| Cursor | `~/.cursor/skills` | `.cursor/skills` | `~/.cursor/mcp.json` |
| VS Code (Copilot) | `~/.copilot/skills` | `.github/skills` | `.vscode/mcp.json` |
| Any other agent | `~/.agents/skills` | `.agents/skills` | add `forjia mcp` as a stdio server |

### The instructions block

ForjIA has about 200 skills. Claude Code and Codex do not show every skill description to the
model, so without help they may not notice that "make me a game" belongs to `gamedev-start`:

- Claude Code fits the skill listing into 1% of the context window and drops the descriptions
  of the least-used skills first
  ([docs](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short)).
- Codex CLI 0.176.0 and later list only skill names and locations by default
  ([docs](https://learn.chatgpt.com/docs/build-skills)).

OpenCode lists every skill with its description, but it gets no flow hooks, so late in a long run
nothing reminds the model to give the plan's tasks to subagents. For Claude Code, Codex and
OpenCode, `forjia install` adds a block between `<!-- forjia:start ... -->` and
`<!-- forjia:end -->` to the file the agent reads in every session: it names the entry skills
(`gamedev-start`, `gamedev-router`, `game-orchestrator`), how to load any skill by path or
with the MCP tool `skill_read`, that a one-shot or phased run starts a `game-<role>` subagent
for each task, and that the answers in the chat are brief and precise.

| Agent | File (user) | File (project) |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` | `CLAUDE.md` |
| Codex CLI, ChatGPT desktop | `~/.codex/AGENTS.md` | `AGENTS.md` |
| OpenCode | `~/.config/opencode/AGENTS.md` | `AGENTS.md` |

OpenCode reads `~/.claude/CLAUDE.md` (in a project, `CLAUDE.md`) only while its own `AGENTS.md`
does not exist ([docs](https://opencode.ai/docs/instructions/)). When only that file exists,
install never creates an `AGENTS.md` that would hide it: the ForjIA block of Claude Code there
already serves OpenCode, and without a block install warns you.

Your own text in the file is kept; a re-install refreshes only the block and `forjia uninstall`
removes only the block. If `~/.codex/AGENTS.override.md` exists, Codex reads it instead of
`AGENTS.md`, and install warns you to copy the block there. `--no-instructions` skips the block.
In Claude Code you can also raise the listing budget with the `skillListingBudgetFraction`
setting (for example `0.03`) so more descriptions stay visible.

### Skills of other engines

`forjia install` lists the skill of ForjIA Engine, the default, and every skill
that is not tied to an engine. The skills of three.js, Godot, Unity, Unreal, O3DE and CRYENGINE are not linked: the
agent does not see their names or descriptions. When a game uses one of those engines, because you
chose it at the start or the project already had it, the agent reads them with the MCP tool `skill_read` or from the folder
that `forjia skills path NAME` prints.

```sh
forjia install --engines godot          # list the Godot skills in every session too
forjia install --engines godot --scope project   # only in the current game
forjia install --engines none           # back to ForjIA Engine only
```

An update keeps the engines you chose, and removes the links of the others that an older version
had added. A copy you edited stays.

### The flow hooks

A skill is text a model may skip. The flow hooks make ForjIA's steps hold for any model: each
agent runs `forjia flow hook` on its own events, and the hook checks the game's files
(`forjia flow next` shows the same result).

| Agent | File (user scope) | Project scope | Events |
|---|---|---|---|
| Claude Code | `~/.claude/settings.json` | `.claude/settings.json` | Stop, PreToolUse, UserPromptSubmit, SessionStart, SubagentStop |
| Codex CLI | `~/.codex/hooks.json` | `.codex/hooks.json` | Stop, PreToolUse, UserPromptSubmit, SessionStart, SubagentStop |
| Gemini CLI | `~/.gemini/settings.json` | `.gemini/settings.json` | AfterAgent, BeforeTool, BeforeAgent, SessionStart |
| Cursor | `~/.cursor/hooks.json` | `.cursor/hooks.json` | stop, preToolUse, beforeShellExecution |

What they do, only inside a game folder (one with `game.yaml`, or an empty one where you asked the agent
to make a game):

- **Design before code.** Game code (scripts, scenes, web pages, shaders) is refused until the
  kickoff and the design stage pass. In a guided game you set the order, so this rule is off.
- **No early end.** In a one-shot or phased run the agent cannot end its turn while a stage
  fails; it gets the stage and what to do as its next prompt. It may stop to ask you the
  kickoff questions and at a phase stop, and after three stops with no change, to tell you what
  blocks it. A program that sends your requests one at a time, such as ForjIA Editor, can start
  the agent with `FORJIA_ONE_REQUEST=1`: then a change or a question ends when it is done, and the
  agent goes on with the whole game only when the message says so ("continue", or a text that begins with
  "Continue the ForjIA run") or while the game is still being started or waits at a phase stop. Cursor does not show ForjIA your
  message, so there the run is always held.
- **Real evidence only.** `docs/qa/coverage.md`, `.forjia/bot-runs/` and the flow's own files
  are refused to the agent's file tools and to shell commands that write them by hand; only
  ForjIA's tools write them.
- **Verdicts from real judges.** In Claude Code and Codex, the answer of each review subagent is
  kept as it gave it, and a review nobody made is refused. Gemini CLI, Cursor, OpenCode, Antigravity
  and Copilot do not show ForjIA those answers: there the delivery gate warns that nobody can
  prove who judged.

In a folder that holds several games, only the session that asked for a game there, or that has
written in one of them, is given that game's stage and held to it. A session about something else
is left alone; the evidence stays protected from every session.

Your own hooks in those files are kept; `forjia uninstall` removes only the `forjia flow hook`
lines. Codex runs hooks only after you trust them once: type `/hooks` in Codex and approve the
forjia ones, also after an update that adds one. To stop the flow in one folder, run `forjia flow off` there yourself (the agent
cannot); `forjia flow on` turns it back on. `--no-hooks` installs without them. OpenCode,
Antigravity and Copilot get no hooks yet: there, the gates in `orchestrate.py`,
`ship_check.py` and `delivery_gate.py` still refuse an unfinished game.

### Role agents for one-shot runs

A one-shot run (`game-orchestrator`) sends each task to a role subagent (`game-designer`,
`game-programmer`, `game-artist`, `game-audio`, `game-ui`, `game-qa`, `game-reviewer`,
`game-guardian`, `game-reader`) so several run at once. `forjia install` writes them, generated from
`skills/game-orchestrator/references/roles.md`, where the agent reads custom subagents:

| Agent | Folder (user) | Folder (project) | Format |
|---|---|---|---|
| Claude Code | `~/.claude/agents` | `.claude/agents` | `model` and `effort` per role; judges get read-only tools, the cold reader only `Read` |
| OpenCode | `~/.config/opencode/agents` | `.opencode/agents` | `mode: subagent`; judges get `edit: deny`, the cold reader also `read` and `bash: deny`; no worker starts subagents (`task: deny`) |
| Codex | `~/.codex/agents` | `.codex/agents` | TOML: `model`, `model_reasoning_effort`, the brief as `developer_instructions` |
| Gemini CLI | `~/.gemini/agents` | `.gemini/agents` | `model`, `max_turns` and `timeout_mins` raised for long tasks; no effort field |

Each role's model tier and effort come from the token budget (`--budget max|balanced|min`,
default `balanced`) and each tier's model from `src/forjia/install/models.json`; `--model
HOST:TIER=MODEL` changes one. The Claude Code plugin carries the same agents (as
`forjia:game-<role>`, budget `balanced`). OpenCode has no default ids, so its role agents use
the session's model unless you give one per tier (`--model opencode:fast=provider/model`, or the
shortcuts `--strong-model` and `--fast-model`; `opencode models` lists yours). Which model suits
each role, in every agent, is in [MODELS.md](MODELS.md). The OpenCode files use OpenCode's V1
frontmatter, which V2 still reads ([migration guide](https://opencode.ai/docs/migrate-v1/)).
Check with `opencode agent list`: the nine `game-*` entries show as `(subagent)`. A file you
wrote yourself at the same path is never replaced. Other agents run the roles as general
subagents with the role briefs.

Paths marked unverified in `src/forjia/install/agents.json` come from incomplete vendor
documentation; `forjia install` warns when it uses one.
