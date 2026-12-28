# Using ForjIA

This guide follows a game from the first message to the store. If you are new, read sections 1 to
3 and start; come back to the rest when you need it.

| I want to | Go to |
|---|---|
| Know what to prepare | [1. Before you start](#1-before-you-start) |
| Understand which engine I will get | [2. Which engine you get](#2-which-engine-you-get) |
| Make my first game | [3. Your first game](#3-your-first-game) |
| Give answers that make a better game | [4. Good kickoff answers](#4-good-kickoff-answers) |
| Watch the game being made, or carry on after a stop | [5. Following and resuming a run](#5-following-and-resuming-a-run) |
| Find the game and its files | [6. What you get at the end](#6-what-you-get-at-the-end) |
| Publish it | [7. Publishing your game](#7-publishing-your-game) |
| Change one thing at a time | [8. Asking for changes](#8-asking-for-changes) |
| Use the commands myself, or another agent | [9. The toolkit by hand](#9-the-toolkit-by-hand), [10. Agents other than Claude Code](#10-agents-other-than-claude-code) |
| Fix a problem | [11. Mistakes to avoid](#11-mistakes-to-avoid), [12. Troubleshooting](#12-troubleshooting) |

## 1. Before you start

You need ForjIA installed in an agent that can run commands on your computer, and an empty folder
for the game. The other steps depend on what you want to use, and only you can do them because they
need your own account or key:

| Step | When you need it | How |
|---|---|---|
| Install ForjIA | Always, once | Paste the [install prompt](AGENT-INSTALL.md#the-prompt) into your agent, or run `curl -LsSf https://raw.githubusercontent.com/acpdk/forjia/main/install.sh \| sh` (Windows: `irm https://raw.githubusercontent.com/acpdk/forjia/main/install.ps1 \| iex`), see [INSTALL.md](INSTALL.md) |
| Check the install | Always, once | `forjia doctor` answers `ok: true`, or lists what is missing |
| Unreal Engine | Only if you ask for Unreal | Create an Epic Games account, accept the Unreal Engine EULA and install Unreal Engine 5. After that every step runs from the command line with no editor window. |
| Unity | Only if you ask for Unity | Sign in to Unity Hub, activate a licence and install an editor version. After that forjia runs the editor in batch mode. |
| Freesound key | Optional, for more CC0 sound effects | Get a free API key on freesound.org and set it as an environment variable before you open the agent (below). |

Godot and three.js need no account. After you say yes on the tools card, the kickoff installs
most of what the game needs (the engine, Blender, ffmpeg and the other content tools); any tool it
cannot install on your system comes back as a numbered step with its download page.

Set the Freesound key in the terminal that starts your agent. Never paste it into the chat or a
file; ForjIA reads it from the environment and never writes it down.

```sh
export FREESOUND_API_KEY=your-key        # macOS, Linux
$env:FREESOUND_API_KEY = "your-key"      # Windows PowerShell
```

**Recommended services** (Tripo for 3D models, ElevenLabs for sound, Retro Diffusion for pixel art)
are optional and need your own account. Ask "guide me to use Tripo": the agent shows the price and
the terms, gives you the steps one at a time and asks how much the game may spend. With Tripo you
approve the sign-in in your browser and never copy a key. The other two work with a key: a page of
your own computer asks for it once and keeps it in the password store of the system, so it never
goes through the chat or into the game. `forjia services disconnect elevenlabs` deletes it.

You do not need to prepare anything else. `forjia setup plan` lists any missing one-time step for
the engine you choose, and `gamedev-start` asks the account card before the run starts.

## 2. Which engine you get

`gamedev-start` recommends an engine from your answers and your computer
(`recommend_engine.py`, criteria in the [engine matrix](../skills/gamedev-start/assets/engine-matrix.md)).
You can always name another one.

| Your game | First choice | Why |
|---|---|---|
| A prototype, to see if an idea works | three.js | The fastest to a playable prototype: no editor or account, and it opens in a browser |
| A finished game in 2D, or in 3D up to a mid-size team's | Godot | Free, light, no account, and the agent can run every operation from the command line |
| A very large 3D game, or a realistic one from mid size up | Unreal | High-end light, geometry and world tools; it needs a dedicated graphics card and an Epic Games account |
| You or your team already work in Unity or Unreal | Usually that engine | What you know is worth more than a small advantage of another engine |
| You name an engine, or the project already uses one | That engine, three.js included | Unless it cannot run on your system or ship to your target; then you get the reason and the best alternative |

For a finished game you choose on the engine card, between the two that fit best or any other. To skip
the card, say it in your first message: "make it in Godot". The skills of an engine stay unloaded until
a game uses it, so they take no room in the agent's memory ([how](INSTALL.md#skills-of-other-engines)).

When a three.js prototype convinces you, ask for the full game. Its rules, numbers and art move to the
engine you choose, and its code is written again there
([how](../skills/gamedev-start/references/prototype-to-engine.md)).

You can still choose three.js for a finished game: it ships to the web, to PC inside Electron and to
phones inside Capacitor, not to consoles. A browser limits the memory of a very large world.

The engine never lowers the look you ask for. Realistic, toon, pixel art or any other style is the
same goal in all of them; ForjIA uses the best technique each engine has
([table](../skills/art-style-profiles/references/engine-fidelity.md)) and tells you what is missing.

## 3. Your first game

**1. Say what you want.** Open your agent in an empty folder and write:

> I want to make a game about ...

One sentence is enough. "Make me a game" works too: the agent asks for a moment you would like the
game to have, proposes three ideas and you pick one or mix them. If you already know more, [your
first prompt](PROMPTS.md) has a template.

**2. Answer the questions.** The agent checks your computer, reads your message and asks only what it
leaves open, up to four questions at a time. These are the *decision cards*: each one has a few
options and always lets you answer in your own words. Where one option is safer or cheaper it is
marked as recommended; in matters of taste none is. "You decide" settles one card, and "you
decide the rest" ends the questions.

The first card asks how you want to work:

| Mode | Choose it when | What it asks after the start |
|---|---|---|
| One shot (default) | You want to come back to a built game | Nothing |
| By phases | You want to see it grow and correct its course | A few key cards at four stops ([below](#by-phases-instead-of-one-shot)) |
| Step by step | You want to decide each piece | A card at each creative choice ([section 8](#8-asking-for-changes)) |

The second asks how much to build first: the whole game, [one test level](#try-one-level-first) or a
few levels. The others cover the idea, the look, the size (jam, indie, aa or aaa, from smallest to
largest), the device, the engine, the tools it may install, what the game includes, how many tokens to
spend and what "finished" means.

**3. Check the start card.** It reads every answer back and marks which ones you said, which ones it
inferred and which ones it chose for you. Change any of them, then say "build the whole game now".

From here, in one shot, nothing is asked. The agent:

- **Plans** the whole game in phases (setup, design, prototype, fun gate, production, systems, polish
  and release) and creates the project. A jam game is 16 to 18 tasks; an indie game, about 55.
- **Designs before writing code**: the core loop, why it is fun and which shipped games prove it,
  and a style bible that gives art, music and menus one direction.
- **Shares out the work** among role agents (design, code, art, audio, UI and QA), up to four at a
  time. A reviewer who did not do the work checks each task and sends back what is broken.
- **Finds or makes the art and sound.** Free assets come first, CC0 before anything else. When none
  fits, it makes them in Blender, in Bob or with ForjIA's own generators.
- **Plays the game with a bot** that uses the game's own controls. It walks every level, tries every
  menu and button, and must reach the ending from the title screen.
- **Saves its progress** after every finished task, so it can resume if the session ends.

It does not call the game finished until the delivery check passes: every test case green, music that
is really heard, the ending reached by playing and every author credited. How each step works inside:
[ARCHITECTURE.md](ARCHITECTURE.md#one-shot-runs).

**4. Wait, or [watch it live](#5-following-and-resuming-a-run).** A jam game takes hours; an indie game longer; aa and aaa take days. A bigger game
only takes longer, it never adds stops.

**5. Play it, then ask for polish if you want it.** The first delivery is a complete game you can
play from the title to the ending, not a perfect one. Say "polish it", with what bothers you if you
know it, and the run does a short round: your changes, three improvement passes, the finest test
cases (mechanics at their limits, combinations, rapid input) and new builds. The delivered
version stays tagged in Git. Ask for as many rounds as you like, or choose "polish it before
delivering" at the start.

### By phases instead of one shot

Choose "by phases" on the first card when you want to see the game grow and steer it without
answering every small choice. The kickoff and the run are the same; the run just stops four times,
shows you what it made, and asks only the key choices as cards:

| Stop | What you see | What it asks |
|---|---|---|
| After design | The style bible, the pillars, the core mechanic and the odd rule | Keep this direction or change one thing? |
| After the fun gate | A playable prototype of the core loop | Does it feel right, or change one thing first? |
| After production | The whole game, from the title screen to the ending | Should a level, character, sound or song change? Is the length and difficulty right? |
| Before release | The finished build | Deliver it as it is (you can polish later), or one last change? |

Each card offers "keep going as it is" first, one or two concrete changes and your own words.
Every other choice is still taken for you and listed in the report.

### Try one level first

On the second card, "one test level" builds a single level finished like the real game: art,
music, sounds, menus, polish and an ending. "A few levels" builds the first three, to show the
progression. Either way the whole game is designed (every level is planned in
`docs/levels/progression.json`), so if you like it, say:

> Extend to the full game.

The run adds the missing levels from that design, replays only what
the bigger game changes (integration, reviews, builds), and keeps everything already made. A trial
prepares no store page; the full game does, if you asked for one.

## 4. Good kickoff answers

Two answers shape everything that comes after: your **seed**, which is the moment you would tell a
friend about or something true of yours, and the **idea** you pick, with its feeling and its odd
rule. The more specific they are, the less the game looks like any other of its genre.

| Question | A weak answer | A strong answer |
|---|---|---|
| Seed | Names a topic many people like | Tells one thing that happened to you, a place you know well or an obsession, with a detail only you would know |
| Feeling | "Fun", "exciting" | Says what stays with the player when they stop playing |
| Odd rule | Adds a feature the genre already has | Changes how the game is played, so you could explain the game with that rule alone |
| Device | "Everywhere" | Names the one you will play on first. The default is a computer at 1920x1080; a phone game is designed for touch and short sessions, not shrunk |
| What "finished" means | "It works" | Something that can be measured: from the title to the ending, how long a session lasts, how many frames per second and on which computer |

You can give these answers in your first message: the kickoff records the clear ones and asks only the
rest. What to write and a template to copy: [PROMPTS.md](PROMPTS.md). Say "you decide" on any card
you do not care about; on the seed card the agent asks once more before writing one itself.

To ban something you are tired of seeing, say so when the round asks what you are tired of
seeing. The soul guardian, the agent that watches for clichés and copies, rejects it for the whole run.

## 5. Following and resuming a run

To watch the game being made, open a terminal in the game's folder and run:

```sh
forjia watch
```

It opens a page in your browser that updates by itself: every task of every phase, what is being made
now, the newest captures and art, what has to be fixed and, for a browser game, a Play button as soon
as there is a build (for Godot, the command that opens the game once its prototype is accepted). It only
reads files ForjIA already writes, so it spends no tokens, it can be opened or closed at any time, and
nothing leaves your computer. Stop it with Ctrl+C. The page is in English or Spanish, as your browser.

Read `.forjia/progress.md` at any time to see the phase, what is done and what is running. For
the full picture:

```sh
forjia run game-orchestrator/orchestrate.py status .forjia/plan.json
# 12 of 39 tasks finished; phase prototype.
```

`<skills>` is the folder where your agent keeps skills (for Claude Code, `~/.claude/skills`).

If the session ends (a crash, a closed laptop, a usage limit), open the agent in the same folder
and say:

> Continue the run.

The orchestrator reads the plan, puts unfinished tasks back in the queue and carries on from the
last checkpoint. It never re-plans over an existing plan.

To let a long run continue on its own, for example overnight, start it under the supervisor from
the game folder instead:

```sh
forjia supervise --host claude-code      # or codex, gemini-cli, opencode
```

It runs your agent without a window and, whenever a session ends before the plan is finished,
starts a new one that resumes from the plan, waiting a little longer each time (for a usage
limit to reset). It stops when the game is finished, or after three sessions in a row that
finished nothing, and leaves one line per session in `.forjia/supervisor.jsonl`. Set your
agent's tool permissions once before (its own settings): the supervisor never skips them.

`forjia tokens report` shows how many tokens each phase and task has spent against the budget you chose
at the start; the final report has the same numbers.

## 6. What you get at the end

| File | What it holds |
|---|---|
| The builds | One per target, started and checked |
| `docs/one-shot-report.md` | Your seed, the evidence for each "finished" criterion, every decision taken for you, the cuts and the steps only you can do |
| `docs/final-review.md` | The reviewer's evidence for each acceptance criterion |
| `docs/style-bible.md` | The direction every art, scenery, UI, music and effect choice followed |
| `docs/levels/progression.json` | How each level adds a mechanic or raises the difficulty |
| `docs/audio-map.json` | The music cue for each game state and the sound for each event |
| `docs/playtests/` | Bot playthrough logs and the fun gate verdict |
| `docs/core-loop.json` | The core loop, why it is fun and the games that prove it |
| `.forjia/fun/review.json` | The fun reviewer's score, evidence and gaps for each dimension |
| `docs/qa/coverage.md` | Every mechanic, menu screen and button case and its passing bot run |
| `docs/assets.csv` | Every asset with its source, author and licence, for the credits |
| `CREDITS.md` | Every author, tool, font, sound and music track with its licence; a copy ships in every build |
| `store/`, `docs/stores/` | Store page text and images, and the notes for each store, if you asked for store pages |
| `.forjia/decisions.json` | Every kickoff answer and every automatic decision with its reason |

The steps left for you, such as uploading the build to a store, are at the end of the report. Bots
tested the fun, not people: watch two or three people play before you spend money on the game.

## 7. Publishing your game

If you have never published a game, say:

> Guide me to publish it.

The agent (`publish-guide`) helps you pick a first store by cost, waiting time and what you need, and
then goes one step at a time. It does everything that needs no account and explains each step that
is yours. You can stop and come back days later.

If you already know where, name the store:

| Where | What ForjIA prepares | Skills |
|---|---|---|
| Steam, itch.io, Epic Games Store, GOG | The build, the store page and the upload steps | `steam-publish`, `itch-publish`, `epic-publish`, `gog-publish` |
| Google Play, App Store | The same, plus signing, the test phases and the data forms | `google-play-publish`, `apple-publish` |
| PlayStation, Xbox, Nintendo Switch | Guidance on developer programs, devkits and certification | `console-publish` |

In every case it can also help you with:

- **The store page** (`store-listing`): descriptions, icons, screenshots and trailer material.
- **The privacy policy** (`privacy-policy`): it looks in the project for anything that collects player
  data, asks you what only you know and writes a policy that matches. Google Play and the App Store
  ask for one even when the game collects nothing. It is not legal advice.
- **Patents** (`patent-check`): while the game is designed it searches patents for its main mechanics,
  and looks for another way, or invents one, when a patent in force covers one. Before publishing it
  looks again. It lowers the risk; no search finds every patent and it is not legal advice.
- **Rights** (`asset-production-plan`): every image, sound, model and font has its origin and licence
  written down, and one without permission is replaced. Known characters, brands and songs are not
  copied unless you have their owner's written permission.
- **The last review** (`release-checklist`): tests, licences, languages and what is still missing.

You manage the developer account, pay its fees and approve the submission. Each store decides whether
to accept the game.

## 8. Asking for changes

To change something in a finished game, or to steer every step (choose "step by step" on the first
card), say what you want in your own words. You do not need to know the skills: `gamedev-router`
picks them.

| You say | Skills it uses |
|---|---|
| "The jump feels floaty." | `game-feel`, `platformer` |
| "The controls feel slow to respond." | `game-feel`, `gamedev-method` |
| "It works but it is boring." | `fun-review`, `find-the-fun`, `design-lessons` |
| "It feels generic, give it some soul." | `game-soul` |
| "It feels like a copy of another game." | `signature-rule`, `game-soul` |
| "Can I use this image, song or character?" | `asset-production-plan` |
| "Is this possible? Be honest." | `viability-check` |
| "Could this mechanic be patented?" | `patent-check` |
| "Players get lost." | `level-design` |
| "Add a boss." | `combat-design`, `ai-behavior-design`, `level-design` |
| "The characters are just capsules and cubes." | `model-sourcing`, `character-modeling` |
| "The level looks empty." | `set-dressing`, `lighting-and-mood` |
| "Make it look like a film." | `cinematography`, `set-dressing`, `color-grading-and-post` |
| "Make the music change when a fight starts." | `adaptive-music`, `music-production`, `audio-to-engine` |
| "Add a pause menu and graphics settings." | `menu-system`, `settings-and-options` |
| "The game stutters when entering a new area." | `loading-and-streaming` |
| "Will it run on a Steam Deck?" | `performance-budgets`, `engine-optimization` |
| "Make a phone version too." | `platform-profile`, `ui-hud-design`, `input-systems` |
| "Test every menu and button." | `feature-qa`, `playthrough-bot` |

In step-by-step mode each creative choice comes as a card. Ask "what next?" to get the next task of
the current milestone.

## 9. The toolkit by hand

Agents call `forjia` for you, but every command also works in a terminal. Each one prints one
JSON object (`ok`, `summary`, `data`, `warnings`, `next`) and exits 0 when everything passed, 1
when a check found problems, 2 on bad input and 3 when a tool is missing. Every command that
writes accepts `--dry-run`.

```sh
forjia env detect                                   # your OS, RAM, GPU, tools and agents
forjia project validate                             # game.yaml against its schema
forjia setup plan                                   # what this game still needs installed
forjia asset check art/ --budget triangles_hero_character  # meshes, textures, audio
forjia audio report audio/music/*.ogg               # loudness (LUFS) and true peak
forjia export art/MODEL.blend --engine godot        # export with the engine's settings
forjia engine run --seconds 10                      # start the game headless and read the log
forjia engine capture --scene main --resolution 1280x720 --out captures/main.png
forjia review palette captures/main.png --bible docs/style-bible.md
forjia budget --build build/web                     # triangles, texture memory, build size
```

Every answer has the same shape, whatever the command:

```json
{
  "ok": true,
  "summary": "one sentence with the result",
  "data": {},
  "warnings": [],
  "next": "the command to run next, or null"
}
```

Every command and option: [TOOLKIT.md](TOOLKIT.md). Engine operations: [ENGINE-CONTRACT.md](ENGINE-CONTRACT.md).

## 10. Agents other than Claude Code

The skills work in every agent the installer supports (Codex, Antigravity, OpenCode, Gemini CLI,
Cursor, Copilot). The nine role agents of a one-shot run ship with the Claude Code plugin and
`forjia install` writes them for Claude Code, OpenCode, Codex and Gemini CLI, so in all four the
orchestrator starts several role subagents at once, each on the model and effort of the token
budget chosen at kickoff ([MODELS.md](MODELS.md)). In OpenCode you can watch each worker in its own child session
(Leader+Down enters one, Right and Left move between them, Up goes back). In Antigravity, Cursor and
Copilot the orchestrator starts general subagents with the same role briefs, or runs the tasks one after
another when the agent has no subagents. Agents that do not read skill folders reach everything
through the `forjia mcp` server.

If a one-shot run in OpenCode does everything in one thread, run `forjia install --agents
opencode` again and check that `opencode agent list` shows the `game-*` subagents, then restart
OpenCode and say "continue the run".

## 11. Mistakes to avoid

| Mistake | What happens | Instead |
|---|---|---|
| Answering the seed card with something generic | The game drifts to the genre's default look and story | Give one specific memory, place or obsession |
| Pasting an API key into the chat | It ends up in the conversation history | Set it as an environment variable before opening the agent |
| Choosing Unreal or Unity without the account step | The run cannot create the project and switches engine | Do the one-time account step first, or choose Godot, which needs no account |
| Asking "aaa" and expecting it in an hour | The run takes days | Start with jam or indie to learn the flow |
| Editing files while a one-shot run is working | Workers own their files; your edit may be overwritten | Wait for the report, then [ask for changes](#8-asking-for-changes) |
| Starting a new kickoff in a folder that already has a game | `forjia project init` refuses to overwrite `game.yaml` | Say "continue the run", or start in a new folder |
| Treating the bot fun gate as proof the game is fun | Bots and the fun reviewer measure pacing, variety and skill gap, not enjoyment | Watch real people play before you publish |

## 12. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| A command exits 3 | A tool it needs is missing | The envelope names the tool and the install command; or run `forjia setup plan` |
| Your agent is missing from `data.mcp_registered` in `forjia doctor` | The agent was installed after ForjIA | Run the installer again; it registers new agents |
| Freesound returns 401 | The key is missing or wrong in this terminal | Set `FREESOUND_API_KEY` and restart the agent; other CC0 sources still work without it |
| The run stopped and nothing happens | The session ended | Open the agent in the same folder and say "continue the run" |
| The engine project fails to open | Wrong engine version or missing export templates | `forjia setup apply --dry-run`, then `forjia setup apply --yes` |
| A step needs you (store upload, voice actors) | It needs your account or money | It is listed as a handoff in `docs/one-shot-report.md`; the run continued without it |
