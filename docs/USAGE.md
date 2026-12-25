# Using ForjIA

A walk through ForjIA with examples: what to prepare, how to start a game, what to answer at
kickoff, what the run produces, how to resume it, how to steer a game by hand and how to call the
toolkit yourself. The games here are fictional.

Contents: [before you start](#1-before-you-start), [which engine you get](#2-which-engine-you-get),
[a one-shot run](#3-a-one-shot-run-step-by-step), [good kickoff answers](#4-good-kickoff-answers),
[following and resuming a run](#5-following-and-resuming-a-run), [what you get](#6-what-you-get-at-the-end),
[guided mode](#7-guided-mode), [the toolkit by hand](#8-the-toolkit-by-hand),
[other agents](#9-agents-other-than-claude-code), [mistakes to avoid](#10-mistakes-to-avoid),
[troubleshooting](#11-troubleshooting).

## 1. Before you start

Everything after the kickoff is done by agents. The only steps that need you come before it,
because they need your own accounts or keys:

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

You do not need to prepare anything else. `forjia setup plan` lists any missing one-time step for
the engine you choose, and `gamedev-start` asks the account card before the run starts.

## 2. Which engine you get

`gamedev-start` recommends an engine from your answers and your computer
(`recommend_engine.py`, criteria in the [engine matrix](../skills/gamedev-start/assets/engine-matrix.md)).
You can always name another one.

| Your game | First choice | Why |
|---|---|---|
| A prototype, to see if an idea works | three.js | No editor or account; it opens in a browser, so you try the idea soonest |
| A finished game in 2D, or in 3D up to a mid-size team's | Godot | Free, light, no account, and ForjIA has run every operation with the real program |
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

## 3. A one-shot run, step by step

One shot is the default: you answer one round of questions, then the game is built from start to
release without another question.

**1. Open your agent in an empty folder and say what you want.**

> I want to make a small 3D game about a lighthouse keeper.

Short is fine. "Make me a game" with no details works too: every card offers "you decide".

**2. Answer the kickoff round.** The agent checks your computer (`forjia env detect`) and reads
your first message for what it says, what it implies, the goal behind it and any personal seed.
You decide what the game includes: it takes that from your words and asks wherever they leave a
doubt, up to four cards per prompt. "You decide the rest" ends the questions. Each card has a few concrete options, the recommended one first, and always
a last option to answer in your own words. A card looks like this:

```text
What should the player feel?
  1. The calm of keeping something alive through the night (recommended)
  2. The guilt of a light you cannot keep on for everyone
  3. The pride of a small job nobody sees
  4. Other: say it in your own words
```

The full list of choices, in order: build mode (one shot, by phases or step by step), how much to build first
(the whole game, one test level or a few levels), the idea, your seed (the moment you
would tell a friend about, or a true thing of yours), the idea (three to choose from, each with its
rule and its feeling, none recommended), clichés to ban (optional), 2D or 3D, genre, look, references you
love, size, device (PC or phone), screens, the most modest machine and stores, playing together, money, engine, tools to install, online asset services,
account steps (Unreal or Unity only), what goes in the game, when to polish, what "finished"
means, store pages, and finally "Start building?". What your message already settles is not asked,
and the engine is proposed from the game, its platforms and what you have installed. The start
card lists every answer and marks each one as said in your message, inferred (with the words it
came from) or chosen for you (only technical matters, or what you left to it), and one tap changes
any of them.

**3. Say "build the whole game now" on the last card.** From here nothing is asked. The agent:

- writes `game.yaml` and `.forjia/brief.json` (your answers), creates the engine project and
  checks it opens with no errors;
- plans every phase into `.forjia/plan.json`: setup, design, prototype, fun gate, production,
  systems, polish and release (a jam game is 16 to 18 tasks, an indie game about 55);
- writes the style bible first (`docs/style-bible.md`): one palette, one musical direction and
  one set of rules for art, scenery, UI, music and effects, all built from your seed;
- sends each task to a role agent (designer, programmer, artist, audio, UI, QA) up to four at a
  time, each on the model that fits its role, and starts the next task as soon as one finishes;
- has a fresh reviewer check every task, and a soul guardian check every creative task against
  your seed and the style bible (in a jam game one agent does both checks); work that breaks the
  game, misses what you asked or shows a fault goes back, and small flaws wait for the polish round;
- has the conversations read by somebody who saw nothing else of the game: a line that reader does
  not understand, or that is badly written in the game's language, goes back before any judge
  scores its style;
- writes a core-loop card (`docs/core-loop.json`) before any code: the loop, why it is fun and
  which shipped games prove it (`fun-review`);
- runs the fun gate with bots, then a fresh reviewer scores the play against a ten-point rubric
  and sends a weak loop back; plans the levels as one progression, and proves with bot logs
  that music plays in every game state and every event makes a sound;
- reuses free assets first (CC0 before anything else) and makes an asset from scratch only when
  you asked for it or no free one fits the style bible (`free-assets`), in Blender when it is
  installed, and otherwise with ForjIA's own generators (3D models, stylised or realistic, and
  sprites, terrain and effects in eleven 2D styles, nothing to install);
- before release, gives every mechanic, menu screen, button, cancel and game flow its own bot
  case and plays each one once; after a fix it replays only what failed or changed
  (`feature-qa`);
- refuses to call the game finished, write the final report as passed or let a build ship
  until the delivery gate passes: `docs/qa/coverage.md` with every case of this delivery green, music the bot
  heard really playing for at least 8 s in a row, depth in play (every step of the core-loop
  card's progression, every variation and choice reached by the bot, so an impressive first
  screen with nothing behind it fails), the ending reached by playing from the title screen
  (`game-completion`), and `CREDITS.md` in the project and every build; a
  pass the agent wrote for itself does not count;
- holds any model to these steps with the flow hooks (Claude Code, Codex, Gemini CLI, Cursor):
  no game code before the design, no end of the run while a step fails, and `forjia flow next`
  names the one step to do now;
- commits after every finished task, so it can resume if the session ends.

**4. Wait.** A jam game takes hours; an indie game longer; aa and aaa take days. A bigger game
only takes longer, it never adds stops.

**5. Play it, then polish it if you want.** The first delivery is a complete game you can play
from the title to the ending, not a perfect one. Say "polish it", with what bothers you if you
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
Every other choice is still taken for you and listed in the report. Step-by-step mode (the third
option) is the old guided way: you ask for each piece and answer a card at each creative choice.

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

The seed and the idea you choose, with its feeling and its odd rule, shape every later card and every creative task. A
specific answer gives a game nobody else would make; a vague one gives the genre's default.

You can give these answers in your first message instead of card by card: the kickoff records
each clear one, asks only the rest and reads everything back before building. What to write and
a template to copy: [PROMPTS.md](PROMPTS.md).

| Question | Weak answer | Strong answer |
|---|---|---|
| Seed: one true thing of yours | "I like the sea" | "My grandfather kept a radio on all night in case a boat called; it never did." |
| Feeling | "Fun", "exciting" | "The calm of keeping something alive through the night" |
| Odd rule | "There are upgrades" | "The light only turns when you stop moving" |
| Device | "Everywhere" | "PC first at 1080p; a phone version later" (the default is PC at 1920x1080; a phone game is designed for touch and short sessions, not shrunk) |
| What "finished" means | "It works" | "A full run from title to ending in under 40 minutes, 60 fps on a mid-range laptop" |

More examples from the eval briefs: "every spring my father and I flew a kite made from a
newspaper" became [kite-runner](../evals/one-shot/jam-3d-web.json), where you steer your hand on
the string, not the kite. Say "you decide" on any card you do not care about; on the seed card
the agent asks once more before writing a seed itself.

To ban something you are tired of seeing, say so when the round asks what you are tired of
seeing (for example "chosen-one story", "wind spirit"). The guardian rejects it for the whole run.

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
python <skills>/game-orchestrator/scripts/orchestrate.py status .forjia/plan.json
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

`forjia tokens report` shows how many tokens each phase has spent against the budget you chose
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

The steps left for you are listed at the end of the report as handoffs, for example "upload the
build to itch.io with butler" or "record the voice lines". If you have never published a game, say
"guide me to publish it" and `publish-guide` takes you through your steps one by one. Bots tested the fun; watch two or
three people play before you spend money on the game.

## 7. Guided mode

Choose "step by step" on the first card (`collaboration.mode: guided`) to steer each step yourself. Then say what you want to see in
your own words and `gamedev-router` loads the skills that own it. Some examples:

| You say | Skills it uses |
|---|---|
| "The jump feels floaty." | `game-feel`, `platformer` |
| "Add a boss for the end of level 3." | `combat-design`, `ai-behavior-design`, `level-design` |
| "Players get lost in the caves." | `level-design` |
| "It feels generic, give it some soul." | `game-soul` |
| "Make a phone version too, and support 4K on PC." | `platform-profile`, `ui-hud-design`, `input-systems` |
| "Make the music change when a fight starts." | `adaptive-music`, `music-production`, `audio-to-engine` |
| "The sound is too basic for this game." | `audio-sourcing`, `audio-sfx`, `music-production` |
| "Footsteps should sound muffled behind walls." | `spatial-audio` |
| "Add a pause menu and graphics settings." | `menu-system`, `settings-and-options` |
| "The game stutters when entering a new area." | `loading-and-streaming` |
| "Will it run on a Steam Deck?" | `performance-budgets`, `engine-optimization` |
| "Find free stone textures instead of making them." | `free-assets` |
| "It works but it is boring." | `fun-review`, `find-the-fun`, `design-lessons` |
| "Test every menu and button before release." | `feature-qa`, `playthrough-bot` |
| "The characters are just capsules and cubes." | `model-sourcing`, `character-modeling` |
| "I have never published a game. Guide me." | `publish-guide`, `privacy-policy` |
| "Prepare a build for itch.io." | `build-and-ship`, `release-checklist`, `itch-publish` |
| "Put it on Steam, Epic and GOG." | `store-listing`, `steam-publish`, `epic-publish`, `gog-publish` |
| "Publish it on Google Play and the App Store." | `store-listing`, `google-play-publish`, `apple-publish` |
| "Can we release it on Switch?" | `console-publish` |

In guided mode each creative choice comes as a card. Ask "what next?" to get the next task of the
current milestone.

## 8. The toolkit by hand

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
forjia export art/lantern.blend --engine godot      # export with the engine's settings
forjia engine run --seconds 10                      # start the game headless and read the log
forjia engine capture --scene main --resolution 1280x720 --out captures/main.png
forjia review palette captures/main.png --bible docs/style-bible.md
forjia budget --build build/web                     # triangles, texture memory, build size
```

Example output of `forjia asset check rock_albedo.png kite_paper.png`, shortened:

```json
{
  "ok": true,
  "summary": "2 asset(s) checked, no problems.",
  "data": {"assets": [{"path": "kite_paper.png", "kind": "texture", "width": 300, "height": 200,
            "warnings": ["300x200 is not a power of two: no mipmaps or block compression on some platforms"]}],
           "problems": []},
  "warnings": ["kite_paper.png: 300x200 is not a power of two: no mipmaps or block compression on some platforms"],
  "next": null
}
```

Every command and option: [TOOLKIT.md](TOOLKIT.md). Engine operations: [ENGINE-CONTRACT.md](ENGINE-CONTRACT.md).

## 9. Agents other than Claude Code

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

## 10. Mistakes to avoid

| Mistake | What happens | Instead |
|---|---|---|
| Answering the seed card with something generic | The game drifts to the genre's default look and story | Give one specific memory, place or obsession |
| Pasting an API key into the chat | It ends up in the conversation history | Set it as an environment variable before opening the agent |
| Choosing Unreal or Unity without the account step | The run cannot create the project and switches engine | Do the one-time account step first, or choose Godot, which needs no account |
| Asking "aaa" and expecting it in an hour | The run takes days | Start with jam or indie to learn the flow |
| Editing files while a one-shot run is working | Workers own their files; your edit may be overwritten | Wait for the report, then use guided mode for changes |
| Starting a new kickoff in a folder that already has a game | `forjia project init` refuses to overwrite `game.yaml` | Say "continue the run", or start in a new folder |
| Treating the bot fun gate as proof the game is fun | Bots and the fun reviewer measure pacing, variety and skill gap, not enjoyment | Watch real people play before you publish |

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| A command exits 3 | A tool it needs is missing | The envelope names the tool and the install command; or run `forjia setup plan` |
| Your agent is missing from `data.mcp_registered` in `forjia doctor` | The agent was installed after ForjIA | Run the installer again; it registers new agents |
| Freesound returns 401 | The key is missing or wrong in this terminal | Set `FREESOUND_API_KEY` and restart the agent; other CC0 sources still work without it |
| The run stopped and nothing happens | The session ended | Open the agent in the same folder and say "continue the run" |
| The engine project fails to open | Wrong engine version or missing export templates | `forjia setup apply --dry-run`, then `forjia setup apply --yes` |
| A step needs you (store upload, voice actors) | It needs your account or money | It is listed as a handoff in `docs/one-shot-report.md`; the run continued without it |
