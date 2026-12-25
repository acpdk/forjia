# Install ForjIA by asking your agent

The easiest install: copy the prompt below and paste it into any AI agent that can run commands
on your computer (Claude Code, Codex, Gemini CLI, OpenCode, Antigravity, Cursor or Copilot in
agent mode). The agent checks your computer, installs ForjIA, verifies it and leaves everything
ready to start a game. A chat that cannot run commands (a plain web chat) cannot install it; use
the [one-command install](INSTALL.md) in a terminal instead.

## The prompt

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

## Steps for the agent

These are the same steps as the prompt, with the details an agent needs when something goes
wrong. You are installing ForjIA for the person who pasted the prompt; talk to them in their
language and keep each message short.

### 1. Look before you change anything

| Check | macOS, Linux | Windows (PowerShell) |
|---|---|---|
| OS and shell | `uname -a`, `echo $SHELL` | `$PSVersionTable`, `[Environment]::OSVersion` |
| git | `git --version` | `git --version` |
| Download tool | `command -v curl \|\| command -v wget` | `irm` is built in |
| uv | `uv --version` | `uv --version` |
| ForjIA already here | `forjia --version` | `forjia --version` |

Which agent you are decides your id for step 3: `claude-code`, `codex` (Codex CLI and the
ChatGPT desktop app), `antigravity`, `opencode`, `gemini-cli`, `cursor`, `vscode-copilot`, or
`agents` for any other. Tell the person in a few lines what will be installed and where (uv and
the `forjia` command in their user folder, the skills linked into each agent found, the MCP
server registered), then continue. If git is missing, the installer cannot fetch ForjIA: give
the person the install link for their system (https://git-scm.com/downloads) and stop until it
is there.

### 2. Install or update

Run the official installer for the system. It installs [uv](https://docs.astral.sh/uv/) when
missing, installs `forjia` with `uv tool install`, links the skills into every agent it finds,
registers the MCP server, writes the role agents for one-shot runs and runs `forjia doctor`.
Running it again updates an existing install; it never replaces a skill or agent file the person
wrote. Details: [INSTALL.md](INSTALL.md).

- Never use `sudo` or an administrator shell: everything goes into the user's folder.
- If `forjia` is not found after the install, the shell has not picked up the new PATH. Run it
  by its full path (`"$(uv tool dir --bin)/forjia"`, on Windows the `forjia.exe` in the folder
  `uv tool dir --bin` prints) and tell the person a new terminal fixes it.
- A network or TLS error behind a company proxy: tell the person what failed and ask for their
  proxy settings. Never turn off certificate checks.
- Windows without developer mode cannot make symlinks: run `forjia install --copy`.

### 3. Verify

```sh
forjia doctor        # "ok": true, the skill count, links, MCP registrations, problems
forjia skills list   # every skill ForjIA ships
```

- `"ok": false`: each entry in `data.problems` and `warnings` says what is wrong; `next` says
  what to run. Fix it and run doctor once more.
- Your own id is not in `data.mcp_registered`, or `installed_skill_links` is 0: run
  `forjia install --agents <your id>` and doctor again.
- `extras.mcp` is false: the MCP server cannot start. Run
  `uv tool install --force "forjia[mcp,images] @ git+https://github.com/acpdk/forjia"`.
- Retry a failing step once. If it still fails, stop and show the person the `summary` of the
  last answer, not a guess.

### 4. Check what the computer can make

`forjia env detect` answers with the OS, hardware, the tools found, package managers, agents
and MCP servers. Tell the person, in a short list:

- OS, CPU, RAM and GPU (dedicated or not).
- Engines and content tools already installed (Godot, Unity, Unreal, Blender, ffmpeg,
  ImageMagick and the rest).
- The engine ForjIA would likely pick (rules in [USAGE.md](USAGE.md#2-which-engine-you-get)):
  three.js for a quick prototype; for a finished game, the engine that fits the game, the targets,
  this computer and the team. The person chooses, and any engine they name wins.

Do not install engines or content tools now. When a game starts, `gamedev-start` asks which
engine and tools it needs and installs them after the person agrees (`forjia setup plan`, then
`forjia setup apply`).

### 5. Report and hand over

End with one short message:

1. What was installed or updated, and the ForjIA version (`forjia --version`).
2. What doctor says, and anything still missing with its fix.
3. Only the steps that need the person:
   - **Restart the agent** (close and open it, or start a new session) so it loads the skills and
     the `forjia` MCP server.
   - **Unreal Engine**, only for large 3D games: an Epic Games account, the EULA and Unreal
     Engine 5 installed.
   - **Unity**, only if they want it: a Unity Hub sign-in, a licence and an editor.
   - **Optional, more free sounds:** a free Freesound key set as `FREESOUND_API_KEY` in the
     terminal before opening the agent. Never in the chat or a file.
4. How to start: open the agent in an empty folder and say what they want, for example "I want
   to make a small 3D game about a lighthouse keeper". The full guide is
   [USAGE.md](USAGE.md).
