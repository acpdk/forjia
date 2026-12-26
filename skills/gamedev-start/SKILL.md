---
name: gamedev-start
description: >
  Starts a new game from nothing for a person who knows no game tools: detects the computer,
  reads the opening prompt however short, infers what the words settle and asks every
  doubt left, in one kickoff round (mode, reach, a personal seed, the idea,
  2D or 3D, genre, style, size, device, content, what "done" means), recommends an engine
  (three.js for prototypes), writes game.yaml and the brief, creates the project and hands
  the run to game-orchestrator (one shot, or phased with key cards after each phase), or works
  step by step. Use for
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
behind it, any personal seed, and asks that work against that goal. The person is free to decide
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
  `*.uproject`, an O3DE `project.json` or a `package.json` that depends on `three`, keep that
  engine and skip the engine choice.

## Decision points

Decision cards (`decision-cards`). The full wording and examples are in [the
interview](assets/interview.md).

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
| How do you want to build it? | one shot: you answer everything now and I build the whole game without stopping / by phases: I build each phase alone and at its end ask you only the key choices, as cards / step by step: I ask at each creative choice | *Always*, first; store in `game.yaml` `collaboration.mode` (`oneshot`, `phased` or `guided`) and the brief's `mode` |
| How much should I build first? | the whole game, every level start to finish / one test level, finished with art, music and polish, so you see if it convinces you / a few levels (the first 3) that show the progression | *Always* in one shot and by phases, right after the mode card; store as the brief's `reach` (`full`, `one-level`, `few-levels`) |
| What do you want to have at the end? | a full game: it starts, grows and ends, at the size you chose / a demo: one part, polished, that closes by inviting to the rest / a tech demo: one technical thing shown working, no story or levels / a prototype: a rough test of whether an idea works | When the person's words leave it open ("a demo" alone does); with no hint it is a full game. Store as the brief's `deliverable` (`full-game`, `demo`, `tech-demo`, `prototype`), their words as `deliverable_asked`, and `game.deliverable` in `game.yaml` (`game-completion`) |
| How involved do you want to be? | normal: a card at each creative choice / many: also details and visible trade-offs / few: only the big choices | *Always* in step-by-step (`guided`) mode, second; store in `collaboration.questions`. Not asked in one shot or by phases |
| Which moment of this game would you tell a friend about? | open answer; if nothing comes: something you lived / something you are obsessed with / a real place you know well | *Always*, before showing any idea or option; store as the brief's `soul.seed` in their words |
| Which of these would you play? | three ideas found as `game-soul` says (finding the idea reference), each with its rule and its feeling, in the order `ideas.py card` gives and none recommended / Other: mix them or tell me yours | *Always*, after the seed, unless their words already hold the idea and its rule; store the line as the pitch, `soul.core_emotion` and `soul.odd_rule` |
| 2D, 3D or 2.5D? | 2D (cheapest for a first game) / 3D / 2.5D (3D seen from a fixed angle) | *Always* |
| Genre | 3 genres closest to their pitch, each with an example game | *Taste.* *Always* |
| Look | 3 styles that fit the pitch, the seed and 2D/3D, each a style family from `art-style-profiles` (pixel art, faithful 8 or 16-bit, HD-2D, vector and flat, illustrated 2D, silhouette, low poly, colourful cartoon, toon, anime 3D, hand-painted, painterly 3D, papercraft, noir, voxel, retro 3D, stylised realism, realistic) with one trait sentence and a reference from outside games (a film, a painter, a craft), and none the genre's default look | *Taste.* *Always*; store the person's words as `art_style` and the family as `style_family` |
| Do you have captures of the look you want? | yes: three to eight in `docs/style-references/`, and the style's target follows them / no: aim at the style's typical best (its six pillars in `art-style-profiles`) / Other | *Always*, after the look card; say in one line that every level is scored against the style's target |
| Size of the project | indie / jam / aa / aaa, using the size table | *Always* |
| You asked for a AAA look: aim at it? | aim at the full AAA target (realistic 3D: dense dressing, worn materials, volumetric light and fog, layered plants, a lit sky, depth, wet surfaces and particles, film framing) and report honestly how far each level gets / realistic without the AAA target: lighter scenes, faster / Other | *Always* when the person's words say AAA, triple A or "like a big-studio game", or they pick realistic at aaa size; the first option sets the brief's `visual_target: aaa` with `dims: 3d` and `style_family: realistic` |
| Which device is it for? | PC: a computer with a 1920x1080 screen, keyboard, mouse and gamepad (recommended unless the pitch is a phone game) / mobile: phones and tablets, played by touch / both, each designed for its own device (two control schemes, UI sizes and level lengths: more work) | *Always*, after the size; store as `platform.profiles` (`platform-profile`) |
| Which screens must it support? | PC: 1920x1080 / 1080p plus 1440p, 4K and ultrawide; mobile: tall phones and tablets / phones only | *Always*, right after the device; the first resolution is the base the UI is laid out at |
| What is the most modest machine it must run well on? | PC: a normal laptop with no graphics card / this computer, as `env detect` describes it / a gaming PC; mobile: a mid-range phone a few years old / recent phones only | *Always*, with the screens, unless their words say it; store as the profile's `lowest_hardware`. Never assume this computer |
| How is the phone held? | portrait, one hand (puzzle, casual) / landscape, two thumbs (action, racing) | *Always* when a mobile profile is chosen |
| Where will people get it? | PC: their own OS + Windows / also a web browser / also Steam Deck; mobile: Android and iPhone / Android only; consoles later | *Always*, after the screens; store as `targets` |
| Playing together | single-player / local co-op / online | *Always* |
| Paid tools | only free and open / free to start, pay if it earns | When the engine choice depends on it |
| Engine | the first two unblocked engines of `recommend_engine.py`, each with one reason, whether it is installed and the account it needs / Other: any engine they prefer, three.js included | For a full game, a demo or a tech demo when the person named no engine; joined with the tools card. A prototype uses three.js, read back on the start card |
| Tools to install | install all now / only the essentials now / show me each one | *Always*, before any install; in one shot the answer is `allowed.install_tools` for the whole run |
| Online asset services? | free sources with no account only (Poly Haven, ambientCG, Kenney) / also services that need your free key, set now as environment variables (Freesound: `FREESOUND_API_KEY`) / also recommended services with your own account (`forjia services list`: 3D, sound, pixel art), up to an amount you give | *Always* in one shot; `allowed.asset_keys` and `allowed.paid_tools`; for a service, `account-services` connects it and records the cap before the run; keys are never written to any file |
| AI-made sound? | no: free recordings and ForjIA's own generators, nothing to declare / yes: free AI models on this computer for realistic music, places and voices; several GB to download, and the store page must say it | Only when `audio_route.py` (`audio-sourcing`) returns an `offer` for the look, scope and computer; never for pixel or retro games; store as `allowed.ai_audio` |
| Steps with no command line (editor-only operations in Unity, Unreal, O3DE) | turn them into steps for you, listed in the report (recommended) / let me do them on your screen with computer use, only in the engine editor and Blender | *Always* in one shot when the host offers computer use and `forjia setup plan` or the engine's support matrix shows manual operations; yes sets `allowed.computer_use` and adds `computer-use` to `engine.access` |
| One-time account steps | done now, before the run: Epic Games account and Unreal installed, or a Unity licence activated, as `forjia setup plan` lists them / choose an engine that needs no account | *Always* in one shot when the engine is Unreal or Unity |
| What goes in the game? | content sets built from the pitch, naming only what is open: levels, story, a short intro and ending or full cinematics, voices, enemies, combat, economy, music, sound effects, languages | *Always* in one shot, unless their words settle every part; store in `content`, and where each came from in `settled` |
| When do I polish it? | first a complete game you can play, then polish rounds when you ask / polish it before delivering, takes much longer (the effort for the scope: jam arcade, indie overdrive, aa insane, aaa ultra) | *Always* in one shot; store as the brief's `polish` (`later`, `now`), and `effort` with `now` |
| How many tokens should I spend? | balanced: a stronger model for design, code and the soul check, a faster one for the rest / maximum: the best models and more review rounds, about twice the cost / minimum: faster models and fewer rounds, about half the cost, more small flaws (estimates from Claude list prices) | *Always* in one shot and by phases, after the polish card; store as the brief's `budget` (`max`, `balanced`, `min`) |
| What does "finished" mean? | three measurable criteria proposed from the pitch (runs start to end, session length, frame rate) / add your own | *Always* in one shot; store as the brief's `acceptance` |
| Prepare store pages? | yes, prepare Steam or itch.io pages and builds; you upload / no, just the builds | *Always* in one shot; store as `content.publish` |
| Start building? | build the whole game now (or the trial, or the first phase) / change an answer first | *Always* in one shot and by phases, last card of the round |

## Workflow

1. **Detect.** Run `forjia env detect > .forjia/env.json` (create `.forjia/` first). Read OS,
   `ram_gb`, `gpus` (empty list means no dedicated GPU found), installed tools and package managers.
2. **Read the prompt.** Before any card, read the whole opening message as in
   [reading the prompt](assets/reading-the-prompt.md) and write the card plan: said, implied
   (with quoted evidence), decided, asked. Keep any personal seed verbatim. Where a literal ask
   works against the person's goal, make the version that serves the goal the recommended
   option and keep theirs as the second. Ask every doubt left, up to four cards per prompt,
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
   `python scripts/recommend_engine.py --env .forjia/env.json --dims 3d --scope indie --targets windows,linux --paid-ok yes --style low-poly --deliverable full-game`
   (fill in their answers, the brief's `deliverable` included; add `--prefer ENGINE` when they
   named one and `--knows ENGINE` when their words say they or their team already work in one).
   `--style` takes the look card's family. three.js comes first only for a prototype: take it without
   a card and say on the start card that the finished game would move to an engine. For every other
   delivery the engines with an editor come first. A style never counts against an engine: the look
   asked for is the goal in all of them (`art-style-profiles`, engine-fidelity reference). It applies the criteria in
   [the engine matrix](assets/engine-matrix.md), reads the engines `env detect` found installed, and
   returns a ranked list with reasons and blockers. When the person named no
   engine, ask the engine card: the first choice (recommended) and one alternative, one
   sentence each, saying "already installed" or "I would install it", plus "Other". Use the installed
   version when the engine's skill supports it. Their named engine wins unless it is blocked on their OS or by a target; then
   say why and offer the best alternative. three.js named for a finished game is respected: say the
   trade-off once, in one sentence, and build it there. When a prototype becomes the full game,
   follow [from prototype to engine](references/prototype-to-engine.md).
5. **Propose the tool chain.** Pick only the tools the game needs (see Defaults), and first the ones
   `env detect` found that do the job. Write a draft
   `game.yaml` with them, then run `forjia setup plan` to list missing tools with the exact
   install command for their OS and package manager (from `env/tools.yaml`). Show the list
   and ask the tools card (install all / only the essentials / show me each, plus "Other").
   **Install nothing until the person says yes.** On yes: `forjia setup apply --dry-run`, then
   `forjia setup apply --yes`. Steps marked for the user go to them as a numbered list.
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
    the source and words of each choice, the `soul` object (seed verbatim, core emotion, odd rule, the person's
    details and banned clichés, `seed_source`) and the `platform` profiles from the device and
    screen cards, then
    `python <skills>/game-orchestrator/scripts/orchestrate.py check-brief .forjia/brief.json`
    (`<skills>` is the folder that holds this skill's folder) and
    `python <skills>/game-soul/scripts/ideas.py check .forjia/soul/ideas.json`, and fix every problem. Commit, say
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
| Engine of a prototype | three.js (r187 in 2026-12) through `engine-threejs` | The project owner's rule. No editor or account, so it is playable soonest |
| Engine of a finished game (full game, demo, tech demo) | The first of `recommend_engine.py`: Godot for 2D and for 3D up to aa; Unreal for aaa 3D, or realistic 3D from aa, on a computer that runs it; the engine the team already works in on a close call ([engine matrix](assets/engine-matrix.md)) | The project owner's rule: finished games use an engine. The skills of these engines are not listed: read them with `skill_read` or `forjia skills path NAME` |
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
| Engine choice reasoned | `python scripts/recommend_engine.py ... --json` saved to `.forjia/engine-choice.json` | chosen engine is first or the reason it is not is written in the report |
| Project opens headless | `forjia engine run --seconds 5` | exit 0, no errors in `forjia engine logs` |
| Tools respond | `forjia doctor` | `data.problems` empty, or each remaining problem is an install the person declined |
| Repository ready | `git lfs ls-files` after the first commit with a binary | binaries listed as LFS |
| Brief valid (one shot) | `python <skills>/game-orchestrator/scripts/orchestrate.py check-brief .forjia/brief.json` | exit 0 |

## Gotchas

- **Asking the person which engine version, renderer or file format** → they cannot judge →
  decide with Defaults and say what you chose.
- **Open questions like "what style do you want?"** → a non-expert stalls → ask a card with three
  concrete styles and example games, plus "Other" for their own idea.
- **Recommending Unreal on a laptop with integrated graphics** → editor unusable → read `gpus` and
  `ram_gb` from `env detect`; the script applies the rule.
- **Installing tools as soon as they are found missing** → the person did not agree → show the plan,
  wait for yes.
- **Filling a gap instead of asking** (no story because it is a jam, voices because it is big, this
  computer as the target) → the person gets a game they did not choose → ask every doubt;
  `check-brief` refuses a choice with no source in their words.
- **Twenty separate cards because the prompt was short** → the person tires → infer what the
  words settle, join the content doubts in one card, let each answer settle later ones, and offer
  "you decide the rest" ([reading the prompt](assets/reading-the-prompt.md)).
- **Adding back what they ruled out** ("every game needs music") → their game, their choice → build
  without it.
- **Obeying a literal ask that defeats the person's goal** (an MMO alone, AAA on a weak
  laptop, a copy of a named game) → the run fails or makes a game they did not want → make the
  version that serves the goal the recommended option, keep theirs second, one sentence why.
- **Inferring without evidence** → the start card reads like a stranger's game → infer only
  what you can quote from the message, and decide the rest from the goal you read.
- **Asking again what the opening message already said** → the person repeats themselves and
  stops trusting the round → record it as `from_prompt` and read it back in the start card.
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
- **Accepting "you decide" for the seed at once** → the game loses its only personal source →
  ask once more with the narrowest prompt; only then write one from the pitch with
  `seed_source: agent`.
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
- **A finished game started in three.js because it is quick to set up** → later it lacks the
  editor, exporters and tools it needs → three.js is for prototypes; run the script with the real
  `--deliverable`, and keep three.js only when the person chooses it.
- **Engine choice from popularity alone** → use the criteria table; every reason must point to an
  answer, the OS or the hardware.

## Explain to the user

"I will build it with Godot: it is free, needs no account, and has the tools a finished game needs.
I can open, play and fix the game myself while I make it. I wrote down your game's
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
