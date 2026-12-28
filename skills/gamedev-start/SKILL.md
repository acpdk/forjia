---
name: gamedev-start
description: >
  Starts a new game from nothing for a person who knows no game tools: detects the computer,
  reads the opening prompt however short, infers what the words settle and asks every
  doubt left, in one kickoff round (mode, reach, a personal seed, the idea,
  2D or 3D, genre, style, size, device, content, what "done" means), recommends an engine
  (ForjIA Engine unless another is asked for), writes game.yaml and the brief, creates the
  project and hands the run to game-orchestrator (one shot or phased), or works step by step. Use for
  "I want to make a game", "make me a game", "which engine". Not for an existing project (use
  gamedev-router) or a quick throwaway test (use prototype-fast).
---

# Start a new game

Turn "I want to make a game" into a validated `game.yaml`, an empty engine project that opens
without errors, and a tool chain the person agreed to install. The person decides the vision;
you decide everything technical and explain each choice in one plain sentence. In one-shot mode
(the default) this is the only time the person is asked anything: every question goes into one
kickoff round, the answers become `.forjia/brief.json`, and `game-orchestrator` builds the whole
game from it without stopping. Phased mode has the same kickoff and run, plus a stop after each
key phase where the person answers only a few key cards. The reach card decides whether the run
builds the whole game or first a finished trial of one level or a few.

Most people write a short, vague first prompt and do not know which choices matter. So before
any card, read the opening message word by word and build a card plan
([reading the prompt](assets/reading-the-prompt.md)): what it says, what it implies, the goal
behind it, any personal seed, and what cannot stand as asked (`viability-check`): the person hears it now, once,
with the version that keeps their goal, not after days of work. The person is free to decide
what the game includes: take it from their words, ask wherever a doubt is left in any field, and
never fill a gap for them. Ask in prompts of up to four cards, each with "you decide the rest" as
a way out, and show every answer on the start card, where one tap changes any of them.

## When to use

- No `game.yaml` exists and the person wants to start a game.
- The person asks which engine or tools to use for an idea.
- A `game.yaml` exists but was never validated or has no engine project yet.

**Not this skill:** routing work inside an existing project (`gamedev-router`), testing one
mechanic in an hour (`prototype-fast`), a timed jam's rules and schedule (`game-jam`),
improving a game that already exists (`game-loop`), building after the kickoff
(`game-orchestrator`). "Make me a game" with no details starts here too: the kickoff round
offers "you decide" on every card.

## Inputs

- `forjia env detect` output (OS, RAM, GPUs, installed tools, package managers, agents).
- The person's answers to [the interview](assets/interview.md), asked as decision cards. Never
  ask them to choose an engine version, a file format or a folder layout.
- An existing folder: if it already holds `project.godot`, `Assets/` + `ProjectSettings/`,
  `*.uproject`, an O3DE `project.json` or a `package.json` that depends on `three`, or a
  `Cargo.toml` that depends on `forja-cli`, keep that engine and skip the engine choice.

## Decision points

Decision cards (`decision-cards`). The table says which cards exist, when each is asked and where its
answer goes. What each option means, in the words for the person, is in [the
interview](assets/interview.md): never show a card from the table alone.

*Always* means the answer is always needed, not that the card is always shown. The card plan
([reading the prompt](assets/reading-the-prompt.md)) shows a card whenever the opening message
neither answers nor clearly implies it. Only how the work is done (engine version, formats, polish,
token budget, finished checks) is decided without a card and read back on the start card.
Permissions are never inferred as yes, and the start card is always shown.

In one-shot and phased mode all of them are asked in the kickoff round, before any building starts,
and none is asked again later; a phased run only adds the key cards of its phase stops
(`game-orchestrator`). Every "*Always* in one shot" row below holds for phased mode too.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How do you want to build it? | one shot / by phases / step by step | *Always*, first; `collaboration.mode` and the brief's `mode` (`oneshot`, `phased`, `guided`) |
| How much should I build first? | the whole game / one test level / a few levels (the first 3) | *Always* in one shot and by phases, right after the mode; the brief's `reach` (`full`, `one-level`, `few-levels`) |
| What do you want to have at the end? | a full game / a demo / a tech demo / a prototype | When their words leave it open ("a demo" alone does); with no hint, a full game. The brief's `deliverable` (`full-game`, `demo`, `tech-demo`, `prototype`), their words in `deliverable_asked`, and `game.deliverable` in `game.yaml` (`game-completion`) |
| How involved do you want to be? | normal / many / few | *Always* in step-by-step mode, second; `collaboration.questions`. Not asked in one shot or by phases |
| Which moment of this game would you tell a friend about? | open answer; if nothing comes: something you lived / something you are obsessed with / a real place you know well | *Always*, before showing any idea or option; the brief's `soul.seed`, in their words |
| Which of these would you play? | three ideas found as `game-soul` says (finding the idea reference), each with its rule and its feeling, in the order `ideas.py card` gives and none recommended / Other: mix them or tell me yours | *Always*, after the seed, unless their words already hold the idea and its rule; the pitch, `soul.core_emotion` and `soul.odd_rule` |
| Your idea uses something that belongs to someone else (a known character, a brand, a song, a real person). What do we do? | our own version that does the same job / you have the owner's written permission | Only when their words use one; say in one sentence that it needs permission, also in a free game (`asset-production-plan`, provenance) |
| 2D, 3D or 2.5D? | 2D / 3D / 2.5D | *Always* |
| Genre | 3 genres closest to their pitch, each with an example game | *Taste.* *Always* |
| Look | 3 style families that fit the pitch, the seed and 2D/3D, none the genre's default look | *Taste.* *Always*; their words as `art_style`, the family as `style_family` |
| Do you have captures of the look you want? | yes / no / Other | *Always*, after the look |
| Size of the project | indie / jam / aa / aaa | *Always* |
| You asked for a AAA look: aim at it? | aim at the full AAA target / realistic without it / Other | *Always* when their words say AAA, triple A or "like a big-studio game", or they pick realistic at aaa size; the first sets `visual_target: aaa` |
| Which device is it for? | PC (recommended unless the pitch is a phone game) / mobile / both, each designed for its own device | *Always*, after the size; `platform.profiles` (`platform-profile`) |
| Which screens must it support? | PC: 1920x1080 / also 1440p, 4K and ultrawide; mobile: tall phones and tablets / phones only | *Always*, right after the device; the first resolution is the base the UI is laid out at |
| What is the most modest machine it must run well on? | PC: a normal laptop with no graphics card / this computer / a gaming PC; mobile: a mid-range phone a few years old / recent phones only | *Always*, with the screens, unless their words say it; the profile's `lowest_hardware`. Never assume this computer |
| How is the phone held? | portrait, one hand / landscape, two thumbs | *Always* when a mobile profile is chosen |
| Where will people get it? | PC: their own OS + Windows / also a web browser / also Steam Deck; mobile: Android and iPhone / Android only; consoles later | *Always*, after the screens; `targets` |
| Playing together | single-player / local co-op / online | *Always* |
| Paid tools | only free and open / free to start, pay if it earns | When the engine choice depends on it |
| The default engine cannot make your game for (the platform): what do you prefer? | the two options of `ask_person` in `recommend_engine.py`: ForjIA Engine without that platform / the other engine with it / Other | *Taste.* Only when `recommend_engine.py` returns `ask_person`; joined with the tools card. Otherwise no engine card: ForjIA Engine, or the engine they named, is read back on the start card with what `default_engine.missing` says |
| Tools to install | install all now / only the essentials now / show me each one | *Always*, before any install; in one shot the answer is `allowed.install_tools` for the whole run |
| Online asset services? | free sources with no account only / also services with your free key / also services with your own account, up to an amount you give | *Always* in one shot; `allowed.asset_keys` and `allowed.paid_tools` |
| AI-made sound? | no / yes | Only when `audio_route.py` (`audio-sourcing`) returns an `offer` for the look, scope and computer; never for pixel or retro games; `allowed.ai_audio` |
| Steps with no command line (editor-only operations in Unity, Unreal, O3DE) | steps for you, listed in the report / on your screen with computer use | *Always* in one shot when the host offers computer use and `forjia setup plan` or the engine's support matrix shows manual operations; yes sets `allowed.computer_use` and adds `computer-use` to `engine.access` |
| One-time account steps | done now, before the run / an engine that needs no account | *Always* in one shot when the engine is Unreal or Unity |
| What goes in the game? | content sets built from the pitch, naming only what is open | *Always* in one shot, unless their words settle every part; `content`, and where each came from in `settled` |
| When do I polish it? | first a complete game, then polish when you ask / polish before delivering | *Always* in one shot; the brief's `polish` (`later`, `now`), and `effort` with `now` |
| How many tokens should I spend? | balanced / maximum / minimum | *Always* in one shot and by phases, after the polish card; the brief's `budget` (`balanced`, `max`, `min`) |
| What does "finished" mean? | three measurable criteria from the pitch / add your own | *Always* in one shot; the brief's `acceptance` |
| Prepare store pages? | yes, prepare Steam or itch.io pages and builds; you upload / no, just the builds | *Always* in one shot; `content.publish` |
| Your ask has this problem: how do we go on? | the version that keeps your goal / your ask as it is, with what it costs / a small test first | *Always* when `viability-check` finds a limit, with the card of the field it touches; the brief's `viability` |
| Start building? | build it now / change an answer first | *Always* in one shot and by phases, last card of the round |

## Workflow

1. **Detect.** Run `forjia env detect > .forjia/env.json` (create `.forjia/` first). Read OS,
   `ram_gb`, `gpus` (empty list means no dedicated GPU found), installed tools and package managers.
2. **Read the prompt.** Read the pages of the kickoff in one call: `forjia skills read
   gamedev-start/assets/reading-the-prompt.md gamedev-start/assets/interview.md decision-cards`
   (every page). With forjia not installed yet, open the files. Before any card, read the whole opening message as in
   [reading the prompt](assets/reading-the-prompt.md) and write the card plan: said, implied
   (with quoted evidence), decided, asked. Keep any personal seed verbatim. Judge what they ask
   with `viability-check`, now and after each answer that adds something: where an ask cannot stand or
   works against their goal, say why in one sentence, recommend the version that serves the goal and
   keep theirs as the second option unless it is impossible. Ask every doubt left, up to four cards per prompt,
   and use each answer to settle later ones before the next prompt.
3. **Interview.** Follow [the interview](assets/interview.md) for the cards the plan asks: one decision card per topic, plain
   words, an example game for each option, the recommended option first and always a free
   "Other" option. Ask the mode card first, then (one shot or phased) the reach card. Right after the idea, ask the
   [soul questions](assets/interview.md#11-soul-game-soul) (seed, then the idea card) in every mode:
   they shape every later card, so build the genre, look and content options from them and
   never offer the genre's most common choice as the recommended one without a reason. In one shot or by phases, ask every card of the
   [one-shot round](assets/interview.md#one-shot-round) back to back, grouped up to three or
   four per prompt when the tool allows, and do no other work in between. Record each answer
   with `"kickoff": true`. A card the opening message already answers clearly is not asked
   again: record it with `"from_prompt": true` and read it back in the start card
   ([the interview](assets/interview.md#rules)). The device card decides the whole design, not only the builds: PC
   at 1920x1080 is the default, and a mobile game is designed for touch, short sessions and the
   phone's limits from the first mechanic (`platform-profile`). Only the pitch, the seed and its details, the banned clichés, the loved references and team
   and time are open questions. Accept "you decide" and take the
   recommended option. Explain scope tiers with the table in the script, then confirm the tier.
   Record each answer in `.forjia/decisions.json` (`decision-cards`).
4. **Recommend the engine.** Run
   `forjia run gamedev-start/recommend_engine.py --env .forjia/env.json --dims 3d --scope indie --targets windows,linux --paid-ok yes --style low-poly --deliverable full-game`
   (fill in their answers, the brief's `deliverable` included; add `--prefer ENGINE` when they
   named one and `--knows ENGINE` when their words say they or their team already work in one).
   Add `--needs` with what the idea needs from this list: `saves` (progress kept after the game
   closes), `pathfinding`, `ragdolls`, `streamed-world`, `server-netcode`, `rollback`.
   `--style` takes the look card's family. ForjIA Engine is the default for everything,
   prototypes and large games included: use it without a card, and never change to another engine by
   yourself, now or later in the run. Two things to tell the person before anything is created:
   - `default_engine.missing`: say what the engine lacks and that you will program that part in the
     game (`engine-forjia`, What the engine lacks). Go on with ForjIA Engine.
   - `ask_person`: the engine cannot reach a platform they asked for. Say it and let them choose.
     With "you decide", keep the platform they named, because they asked for it in their own words.
   A style never counts against an engine: the look
   asked for is the goal in all of them (`art-style-profiles`, engine-fidelity reference). It applies the criteria in
   [the engine matrix](assets/engine-matrix.md), reads the engines `env detect` found installed, and
   returns a ranked list with reasons and blockers. Their named engine wins unless it is blocked on
   their OS or by a target; then say why. A prototype in ForjIA Engine grows into the full game in the
   same project. When one made in three.js becomes the full game in another engine,
   follow [from prototype to engine](references/prototype-to-engine.md).
5. **Propose the tool chain.** Pick only the tools the game needs (see Defaults), and first the ones
   `env detect` found that do the job. Write a draft
   `game.yaml` with them, then run `forjia setup plan` to list missing tools with the exact
   install command for their OS and package manager (from `env/tools.yaml`). Show the list
   and ask the tools card (install all / only the essentials / show me each, plus "Other").
   **Install nothing until the person says yes.** On yes: `forjia setup apply --dry-run`, then
   `forjia setup apply --yes`. Steps marked for the user go to them as a numbered list.
   For ForjIA Engine on Linux add one that `setup plan` cannot see: the system packages of its
   [manual](https://github.com/acpdk/forjia-engine#try-it), installed once with administrator rights
   before the project is created.
6. **Write `game.yaml`.** Fill an answers file as in [answers format](references/answers-format.md)
   (with `game.platform` from the device and screen cards),
   then `forjia project init --answers .forjia/answers.json --dry-run`, then without `--dry-run`.
   Validate: `forjia project validate`. Fix every problem before continuing.
7. **Create the engine project.** `forjia engine project.create --name NAME --template 2d|3d --version VERSION`.
   Always pass `--version` with the version from `game.yaml`. For engines marked *Manual* in the
   contract (CryEngine), give the numbered steps and then check that the project file exists.
8. **Repository.** `git init` if needed; `forjia setup apply --yes` writes `.gitattributes` and
   `.gitignore` for the engine (Git LFS for binaries). Hand LFS details to `tool-setup`.
9. **Method and plan.** Step by step (`guided`): for indie and above, fill the game sheet with
   `game-sheet-template` and set the first milestone with `scope-and-milestones`; for jam, write
   the one-page pitch only. In every scope, no code is written before the core-loop card passes
   (`fun-review`): the loop, why it is fun, reference games (start from the person's loved
   references) and every core anti-pattern answered; then `game-completion` writes what the
   delivery owes and how it ends. One shot or phased: skip this step; those
   are tasks in the plan (`mechanics` writes the card).
10. **Verify.** Run `verify` steps 2–5 on the empty project (it must open headless and log no
   errors), then `forjia doctor`. Report with the plain-language summary below.
11. **Handoff (one shot or phased).** Write `.forjia/brief.json` from the answers
    (format in the `game-orchestrator` skill, `brief-format` reference), with today's date,
    `mode`, `reach`, `deliverable` with the words that ask for it, every `content` field, `technology` (what the game needs:
    physics, vehicles, a large world... chosen by you from `technology.json`, never asked), `settled` with
    the source and words of each choice, `viability` with each limit you told them and what they decided
    (`[]` when nothing they asked carries one), the `soul` object (seed verbatim, core emotion, odd rule, the person's
    details and banned clichés, `seed_source`) and the `platform` profiles from the device and
    screen cards, then
    `forjia run game-orchestrator/orchestrate.py check-brief .forjia/brief.json` and
    `forjia run game-soul/ideas.py check .forjia/soul/ideas.json`, and fix every problem. Commit, say
    in one sentence that the build starts now and what will be asked (nothing more in one shot;
    a few key cards at the end of each phase when phased), add in one line that `forjia watch` in a
    terminal in the game's folder shows the work live (never start it yourself: it keeps
    running, and it needs nothing from you), and continue with
    `game-orchestrator` in the same session.
12. **Follow the flow.** `forjia flow next` must now name the stage after the kickoff (the plan,
    or the design in guided mode). From here it names the one step to do after every step; the
    hooks `forjia install` added refuse game code before the design and, in one shot or phased,
    refuse to end the run while a stage fails.

## Defaults

| Decision | Default | Why |
|---|---|---|
| Engine | ForjIA Engine for everything (prototype, demo, full game, any size), unless the person names another ([engine matrix](assets/engine-matrix.md)) | The project owner's rule. The skills of the other engines are not listed: read them with `skill_read` or `forjia skills path NAME` |
| Device and screen when the person says "you decide" | PC, landscape, 1920x1080; mobile only when the pitch names phones or touch | 1920x1080 is the most common primary display in the Steam Hardware Survey |
| Unreal or CryEngine on a machine without dedicated GPU or under 16 GB RAM | Deprioritised, with the reason given | common practice |
| CryEngine | Only when the person asks for it; Windows only | Editor runs on Windows only |
| 3D modelling | Blender; Bob as well for games with many solid props, buildings or machines, or alone where Blender cannot be installed (`model-sourcing`) | Both free and run with no window: `forjia blender run`, `forjia bob build` |
| 2D art and pixel art | Own generators (`art-2d`: `sprite_kit.py`, `pixel_tiles.py`, `pixel_fx.py`, `pixel_sprite.py`), Inkscape for SVG, ImageMagick for batches | Free, run with no window, so agents work alone |
| Free assets | Poly Haven, ambientCG, the Open Source 3D Assets registry, Freesound CC0, Kenney through `free-assets`, before anything is made from scratch | CC0, fetched by script, logged with licence |
| Level maps for 2D tile games | Tiled, or the engine's own tilemap | Free, engine importers exist |
| Audio edit | ffmpeg and sox; loudness through `forjia audio`; effects and ambience synthesised by `audio-sfx` | Free, run with no window |
| Music | Song files rendered with FluidSynth and a SoundFont, or built-in studio and chip instruments (`music-production`) | Free, run with no window |
| Version control | Git + Git LFS, always | Every scope needs history and a way back |
| Exchange formats | glTF for 3D (FBX for Unreal skeletal work if the pipeline needs it), OGG for audio, PNG for textures | See `asset-conventions` |
| Units | meters (Unreal projects record `centimeters`) | Engine native units |

Hardware from Epic's published recommendation for the Unreal Editor on Windows: quad-core
2.5 GHz CPU, 32 GB RAM, 8 GB VRAM, DirectX 12 GPU (Unreal 5.9 page, verified 2026-12).

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Short interview: the pitch and the *Always* cards; skip references, paid tools and team. Engine: as any finished game, the ranking favours light engines. Guided: hand to `game-jam` (it owns the deadline) after step 7. One shot: continue to step 11 like any scope. |
| indie | Full interview. Game sheet and asset list. Tests set up with the project. |
| aa | Full interview plus team size and roles. Reference hardware written down. CI planned at start. Engine version pinned in its own commit. |
| aaa | As aa, plus platform holders' developer programs named early and a reviewer agent checking the engine choice. In one shot the milestones are checkpoints of the same run, not pauses. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| `game.yaml` valid | `forjia project validate` | exit 0 |
| Engine choice reasoned | `forjia run gamedev-start/recommend_engine.py ... --json` saved to `.forjia/engine-choice.json` | chosen engine is first or the reason it is not is written in the report |
| Project opens headless | `forjia engine run --seconds 5` | exit 0, no errors in `forjia engine logs` |
| Tools respond | `forjia doctor` | `data.problems` empty, or each remaining problem is an install the person declined |
| Repository ready | `git lfs ls-files` after the first commit with a binary | binaries listed as LFS |
| Brief valid (one shot) | `forjia run game-orchestrator/orchestrate.py check-brief .forjia/brief.json` | exit 0 |

## Gotchas

Mistakes of reading and asking (gaps filled alone, too many cards, parts they ruled out added back,
asks that defeat their goal, guesses without a quote) are in [reading the
prompt](assets/reading-the-prompt.md).

- **Asking the person which engine version, renderer or file format** → they cannot judge →
  decide with Defaults and say what you chose.
- **Open questions like "what style do you want?"** → a non-expert stalls → ask a card with three
  concrete styles and example games, plus "Other" for their own idea.
- **Recommending Unreal on a laptop with integrated graphics** → editor unusable → read `gpus` and
  `ram_gb` from `env detect`; the script applies the rule.
- **Installing tools as soon as they are found missing** → the person did not agree → show the plan,
  wait for yes.
- **`project.create` uses a different version than `game.yaml`** → the default version may lag →
  always pass `--version`.
- **"AAA" heard as "make it realistic"** → the run aims at tidy, empty scenes → ask the AAA look
  card; with yes the brief gets `visual_target: aaa` and every art task aims at the AAA target
  (`art-style-profiles`, `aaa-target.md` reference). Say in the same card that the target is
  the goal, not a promise, and that each level's gap is measured and reported.
- **"AAA" heard as "the AI will build a AAA game in an hour"** → explain that a bigger size runs
  through the same phases with many more tasks, so the run takes much longer (days), and that
  content they cannot make alone (voice actors, licensed music) becomes steps for them.
- **Building a generic game from a generic kickoff** → every card offered the genre's usual
  options → ask the soul questions first and build every later option from the seed; list the
  five obvious options in your head and offer past them (`game-soul`).
- **Asking more questions after the kickoff in one shot** → the person expects no stops → put
  every question in the round; after the start card, `game-orchestrator` decides and records.
  By phases, the only later cards are the key ones at each phase stop.
- **A trial built as a throwaway prototype** → the person judges a rough level, and extending
  means starting over → a trial is a finished slice (art, music, polish, an ending) of a game
  designed in full; "extend to the full game" continues the same plan (`game-orchestrator`).
- **Confusing the reach with the size** → "one test level" is not a jam game → keep the size the
  person chose; the reach only says how much of it is built first.
- **Treating "for phones too" as an export setting** → the phone build is the PC game with
  tiny text, too many buttons and hour-long levels → ask the device card, record one profile
  per device, and let `platform-profile` change controls, mechanics, UI, sessions and levels.
- **Treating "online multiplayer" as a small feature** → it changes architecture, testing and cost →
  confirm it explicitly and raise the scope tier by one if the team is small.
- **Overwriting an existing `game.yaml`** → `project init` refuses without `--force` → read it,
  ask before replacing.
- **Changing the engine because ForjIA Engine lacks something** → the person did not ask for it → say
  what is missing and program it in the game; only a platform it cannot reach is a question for them.
- **Engine choice from popularity alone** → use the criteria table; every reason must point to an
  answer, the OS or the hardware.

## Explain to the user

"I will build it with ForjIA Engine: it is free, needs no account, and is made for me to work with.
It is new, so I check each step by playing, and I fix what fails. I wrote down your game's
description and settings in a file called game.yaml so every later step follows the same plan.
The empty project opens without errors; next we make the first playable piece."

## Resources

- [interview](assets/interview.md): the question script with plain explanations. Read before step 3.
- [reading the prompt](assets/reading-the-prompt.md): how to turn a short or vague opening
  message into a card plan, how to ask, and asks that work against the goal. Read at step 2.
- [engine matrix](assets/engine-matrix.md): OS, hardware, target and cost criteria. Read at step 4
  and when the person asks why.
- [from prototype to engine](references/prototype-to-engine.md): what a three.js prototype hands to
  the finished game and what is rebuilt. Read when a prototype becomes the full game.
- [answers format](references/answers-format.md): example answers file for `forjia project init`. Read at step 6.
- `scripts/recommend_engine.py`: ranks engines from `env detect` plus answers. `--help`, `--json`; exit 0 ok, 1 no engine fits, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `game-sheet-template`, `gamedev-method`: the sheet and working method.
