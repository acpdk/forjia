<p align="center">
  <img src="docs/assets/banner.jpg" width="971" alt="ForjIA: forge your own video game. A pixel-art blacksmith strikes a glowing sword on an anvil.">
</p>

# ForjIA

[![ci-fast](https://github.com/acpdk/forjia/actions/workflows/ci-fast.yml/badge.svg)](https://github.com/acpdk/forjia/actions/workflows/ci-fast.yml)
[![ci-full](https://github.com/acpdk/forjia/actions/workflows/ci-full.yml/badge.svg)](https://github.com/acpdk/forjia/actions/workflows/ci-full.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-ff893f)](LICENSE)

**Forge your own video game.** AI gives you something flashy in minutes, but that is not a game
yet. ForjIA guides you from start to finish, from the idea to the store.

You talk to the AI agent you already use. ForjIA teaches it how games are made and gives it the
tools to build yours, test it and get it ready for stores.

It is free, open source and runs on your computer, inside Claude Code, Codex, Gemini CLI,
OpenCode, Antigravity, Cursor or GitHub Copilot.

[Why it exists](#why-it-exists) · [Install](#install) · [How it works](#how-it-works) ·
[Engines and tools](#engines-and-tools) · [Publish](#publish-your-game) ·
[Questions](#questions) · [Documentation](docs/README.md)

## Why it exists

**A wow effect is not a game.**

> Since I was a child I have dreamed of creating my own video games. I started several projects,
> but I lacked the time, the budget and the knowledge, and I could not finish them or get them
> noticed.
>
> With AI I have found tools that let me build incredible things. It is good at almost everything,
> but turning a simple tech demo into a real game, ready to publish, is a whole job. And you need
> to know very well how to direct it. That is why ForjIA was born.
>
> I created it so that anyone can bring the game in their head to life, even without knowing any
> engine. The AI does the work and you bring the judgement: you decide, play and ask for changes.
>
> It is open source, like everything I publish. Anyone can read it, use it and improve it without
> paying anything.
>
> [acpdk](https://acpdk.com/en/), creator of ForjIA · [adkos.dev](https://adkos.dev/)

## Install

Copy this prompt and paste it into your agent. It checks your computer, installs ForjIA and tells
you if anything is left for you to do. It is the same for every agent, and it answers in your
language.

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

The agent must be able to run commands on your computer, so a plain web chat will not work. What
it does at each step: [docs/AGENT-INSTALL.md](docs/AGENT-INSTALL.md).

<details>
<summary><b>Prefer to install it yourself?</b></summary>

macOS or Linux:

```sh
curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 | iex
```

Then restart your agent. Other options, updating and uninstalling:
[docs/INSTALL.md](docs/INSTALL.md).

</details>

## How it works

1. **Describe your idea.** Open your agent in an empty folder and say "I want to make a game
   about ...". One sentence is enough, and so is "make me a game" if you have no idea yet. The
   agent asks about whatever you left open, and "you decide" is always a valid answer.
2. **Let it build.** The agent designs the game, makes or finds the art, sound and music, and
   writes the code in your folder. A bot plays it with the game's own controls to check that it
   can be finished.
3. **Play it and ask for changes.** Say what bothers you in plain words, such as "the jump feels
   heavy", and the agent finds what to adjust.

You choose how much it asks:

| Mode | What happens |
|---|---|
| **One shot** | You answer the questions at the start and it builds the whole game without stopping |
| **By phases** | It stops after the design, the first playable version, the whole game and the polish, and asks you only the key choices |
| **Step by step** | You choose each task |

To watch your game being made, run `forjia watch` in a terminal in its folder. It opens a page with the
tasks, the newest captures and what is being fixed. It updates by itself and spends no tokens.

If the session ends halfway, open the agent in the same folder and say "continue the run".

Next: [how to write your first message](docs/PROMPTS.md) and
[the full guide](docs/USAGE.md).

## What your agent gets

- **201 skills**, one guide for each part of making a game: design, levels, story, characters, art,
  animation, sound, music, menus, performance, testing and release. They use the open
  [Agent Skills](https://agentskills.io) format.
- **The `forjia` toolkit**, a command and an MCP server that detect your computer, run the engines,
  check the assets and test the game.
- **Checks it cannot skip by saying "done".** A step passes on evidence, such as a capture, a log
  or a bot run. In one-shot and phased games on Claude Code, Codex, Gemini CLI and Cursor, hooks
  also stop it from writing game code before the design.
- **A game of its own.** It starts from something true about you, looks at what worked in real
  games and rejects clichés and copies.
- **Quick controls and an even frame rate**, treated as a rule from the first playable version.
- **A token budget you choose**: maximum, balanced or minimum ([what each one does](docs/MODELS.md)).

## Engines and tools

**ForjIA Engine is the default for everything**, from a quick prototype to the finished game. It is
[our own engine](https://github.com/acpdk/forjia-engine), made for agents, and it needs no account. Ask for any
other and you get it.

| Engine | Good for | Account | Tested so far |
|---|---|---|---|
| ForjIA Engine | The default: 2D and 3D games for computers and browsers | No | Early: by hand on Linux; its bot plays the games, but no whole game has been made with it |
| Godot 4 | 2D, and 3D up to a mid-size team's game, on almost any platform | No | With the real engine, in CI on every change |
| three.js | Games and prototypes that open in a browser | No | Run and capture tested by hand, not yet in CI |
| Unity 6 | You or your team already use it | Yes | In real use by the maintainer, on a par with Godot; not in CI |
| Unreal Engine 5 | Very large or realistic 3D | Yes | In real use by the maintainer, on a par with Godot; not in CI |
| O3DE | You ask for it | No | Experimental |
| CRYENGINE | You ask for it, on Windows | Needs its Launcher | Experimental, mostly manual steps |

ForjIA Engine is new. When it lacks something your game needs, such as saved progress, ForjIA tells you and
programs it in the game. Its web games need a browser with WebGPU. It cannot make phone or console games
for their stores yet: if you want one, ForjIA says so and you choose between that platform, with another engine,
and ForjIA Engine on computers and browsers.

| For | Tools |
|---|---|
| 3D models and materials | Blender, Bob, Material Maker |
| Illustration, images and maps | Inkscape, ImageMagick, Tiled |
| Music, voices, audio and video | FluidSynth, Piper, FFmpeg, SoX |

The agent runs them without opening a window and installs what your game needs once you agree. It
looks for free assets first, starting with CC0, and makes its own when none fits.

### Recommended services

Optional, for when free assets and ForjIA's own generators are not enough. Each needs your own
account and may cost money. Say "guide me to use Tripo" and your agent takes you through it.

| Service | For | In ForjIA |
|---|---|---|
| [Tripo](https://developers.tripo3d.ai) | 3D models from a text or a picture | Connected: you approve the sign-in in your browser and set how much the game may spend |
| [ElevenLabs](https://elevenlabs.io) | Voices, sound effects and music | Connected: you paste a key once in a page of your own computer, never in the chat |
| [Retro Diffusion](https://www.retrodiffusion.ai) | Pixel art | Connected, in the same way |

Prices, terms and the day they were checked: `forjia services list`.

## Publish your game

ForjIA helps your agent prepare the build, the store page and the final checks for **Steam, itch.io,
Epic Games Store, GOG, Google Play and the App Store**. For PlayStation, Xbox and Nintendo Switch
it guides you through developer programs and certification.

Never published a game? Say "guide me to publish it". It takes you one step at a time, helps you
pick a first store and writes the privacy policy with you. You keep the developer account and
approve the submission; each store decides whether to accept the game.

## Questions

<details>
<summary><b>What gets installed on my computer?</b></summary>

The skills, the `forjia` command and its MCP server, in your user folder and without administrator
rights. It also adds [uv](https://docs.astral.sh/uv/) if you do not have it, a short block to your
agent's instructions file and, in some agents, the hooks. `forjia uninstall` removes what
`forjia install` added to your agents. Details: [docs/INSTALL.md](docs/INSTALL.md).

</details>

<details>
<summary><b>Do I need an engine or an account?</b></summary>

Not to get started. three.js and Godot need no account. Unity and Unreal need yours, and you
create it before the game starts: [what to prepare](docs/USAGE.md#1-before-you-start).

</details>

<details>
<summary><b>How much does it cost?</b></summary>

ForjIA is free under the Apache 2.0 license. Your AI agent, paid assets, store fees and hosting may
have their own costs. ForjIA never uses a paid service without your permission, and
what it spends itself stops at the cap you give each game.

</details>

<details>
<summary><b>How long does a game take?</b></summary>

A small game takes hours, and a big one can take days. You can ask for one finished test level first
and say "extend to the full game" if you like it.

</details>

<details>
<summary><b>How finished is ForjIA?</b></summary>

This is version 0.1. Godot is tested with the real engine on every change. Unity and Unreal work on a
par with it in the maintainer's own use, but no automatic test covers them yet, and some of their steps
are manual without the editor's MCP server. O3DE and CRYENGINE are experimental, and
ForjIA Engine, the default, is early. What is missing is in [docs/debt.md](docs/debt.md), and what comes next in
[docs/roadmap.md](docs/roadmap.md).

</details>

## Documentation

| I want to | Read |
|---|---|
| Install, update or remove ForjIA | [Installing](docs/INSTALL.md) |
| Write a good first message | [Your first prompt](docs/PROMPTS.md) |
| Follow, resume, change or publish a game | [Using ForjIA](docs/USAGE.md) |
| Choose models and spend fewer tokens | [Models](docs/MODELS.md) |
| Understand or change ForjIA | [All the documentation](docs/README.md) |

## Take part

[Report a problem or suggest an idea](https://github.com/acpdk/forjia/issues/new/choose), ask in
[Discussions](https://github.com/acpdk/forjia/discussions), or read
[CONTRIBUTING.md](CONTRIBUTING.md) to change the code or a skill. Security reports go through
[SECURITY.md](SECURITY.md).

## Credits and license

ForjIA includes 63 skills from
[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
(Apache-2.0) and replaces four of its skills with its own. What was kept and changed:
[docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
