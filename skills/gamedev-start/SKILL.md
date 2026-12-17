---
name: gamedev-start
description: >
  Starts a new game from nothing for a person who knows no game tools: detects the computer,
  interviews them in plain language (2D or 3D, genre, style, references, size, platforms,
  multiplayer, budget), recommends an engine with explicit reasons, proposes the tools and
  install commands, writes and validates game.yaml and creates the empty engine project. Use
  for "I want to make a game", "new project", "which engine should I use". Not for an existing
  project (use gamedev-router) or a quick throwaway test (use prototype-fast).
---

# Start a new game

Turn "I want to make a game" into a validated `game.yaml`, an empty engine project that opens
without errors, and a tool chain the person agreed to install. The person decides the vision;
you decide everything technical and explain each choice in one plain sentence.

## When to use

- No `game.yaml` exists and the person wants to start a game.
- The person asks which engine or tools to use for an idea.
- A `game.yaml` exists but was never validated or has no engine project yet.

**Not this skill:** routing work inside an existing project (`gamedev-router`), testing one
mechanic in an hour (`prototype-fast`), a timed jam's rules and schedule (`game-jam`), "just
make me any game now" with no interest in setup (`game-loop`).

## Inputs

- `forjia env detect` output (OS, RAM, GPUs, installed tools, package managers, agents).
- The person's answers to [the interview](assets/interview.md), asked as decision cards. Never
  ask them to choose an engine version, a file format or a folder layout.
- An existing folder: if it already holds `project.godot`, `Assets/` + `ProjectSettings/`,
  `*.uproject` or an O3DE `project.json`, keep that engine and skip the engine choice.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option. The full wording and examples are in [the interview](assets/interview.md).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How involved do you want to be? | normal: a card at each creative choice / many: also details and visible trade-offs / few: only the big choices | *Always*, first; store in `game.yaml` `collaboration.questions` |
| 2D, 3D or 2.5D? | 2D (cheapest for a first game) / 3D / 2.5D (3D seen from a fixed angle) | *Always* |
| Genre | 3 genres closest to their pitch, each with an example game | *Always* |
| Look | 3 styles that fit the pitch and 2D/3D, each with an example game | *Always* |
| Size of the project | indie / jam / aa / aaa, using the size table | *Always* |
| Where people will play | their own OS + Windows / web browser / phones / consoles later | *Always* |
| Playing together | single-player / local co-op / online | *Always* |
| Paid tools | only free and open / free to start, pay if it earns | When the engine choice depends on it |
| Engine | first and second from `recommend_engine.py`, each with one reason | *Always*, after the interview |
| Tools to install | install all now / only the essentials now / show me each one | *Always*, before any install |

## Workflow

1. **Detect.** Run `forjia env detect > .forjia/env.json` (create `.forjia/` first). Read OS,
   `ram_gb`, `gpus` (empty list means no dedicated GPU found), installed tools and package managers.
2. **Interview.** Follow [the interview](assets/interview.md): one decision card per topic, plain
   words, an example game for each option, the recommended option first and always a free
   "Other" option. Only the pitch, the loved references and team and time are open questions. Accept "you decide" and take the
   recommended option. Explain scope tiers with the table in the script, then confirm the tier.
   Record each answer in `.forjia/decisions.json` (`decision-cards`).
3. **Recommend the engine.** Run
   `python scripts/recommend_engine.py --env .forjia/env.json --dims 3d --scope indie --targets windows,linux --paid-ok yes`
   (fill in their answers; add `--prefer ENGINE` when they named one). It applies the criteria in
   [the engine matrix](assets/engine-matrix.md) and returns a ranked list with reasons and
   blockers. Ask the engine card: the first choice (recommended) and one or two alternatives, one
   sentence each, plus "Other". Their named engine wins unless it is blocked on their OS; then
   say why and offer the best alternative.
4. **Propose the tool chain.** Pick only the tools the game needs (see Defaults). Write a draft
   `game.yaml` with them, then run `forjia setup plan` to list missing tools with the exact
   install command for their OS and package manager (from `env/tools.yaml`). Show the list
   and ask the tools card (install all / only the essentials / show me each, plus "Other").
   **Install nothing until the person says yes.** On yes: `forjia setup apply --dry-run`, then
   `forjia setup apply --yes`. Steps marked for the user go to them as a numbered list.
5. **Write `game.yaml`.** Fill an answers file as in [answers format](references/answers-format.md),
   then `forjia project init --answers .forjia/answers.json --dry-run`, then without `--dry-run`.
   Validate: `forjia project validate`. Fix every problem before continuing.
6. **Create the engine project.** `forjia engine project.create --name NAME --template 2d|3d --version VERSION`.
   Always pass `--version` with the version from `game.yaml`. For engines marked *Manual* in the
   contract (CryEngine), give the numbered steps and then check that the project file exists.
7. **Repository.** `git init` if needed; `forjia setup apply --yes` writes `.gitattributes` and
   `.gitignore` for the engine (Git LFS for binaries). Hand LFS details to `tool-setup`.
8. **Method and plan.** For indie and above, fill the game sheet with `game-sheet-template` and
   set the first milestone with `scope-and-milestones`. For jam, write the one-page pitch only.
9. **Verify.** Run `verify` steps 2–5 on the empty project (it must open headless and log no
   errors), then `forjia doctor`. Report with the plain-language summary below.

## Defaults

| Decision | Default | Why |
|---|---|---|
| Engine for jam or indie, 2D or 3D | Godot, latest stable (4.8 in 2026-12) | Free, small download, runs on all three desktop OSs, full CLI so forjia can drive every contract operation |
| Engine for aa/aaa 3D, Windows with dedicated GPU and 32 GB RAM | Unreal Engine | Highest-end 3D pipeline; Epic recommends 32 GB RAM, 8 GB VRAM, DirectX 12 GPU |
| Engine when mobile or web is a main target and the team wants C# | Unity | Mature mobile and web exports |
| Unreal or CryEngine on a machine without dedicated GPU or under 16 GB RAM | Deprioritised, with the reason given | common practice |
| CryEngine | Only when the person asks for it; Windows only | Editor runs on Windows only |
| 3D modelling | Blender | Free, scriptable through `forjia blender run` |
| 2D painting / pixel art | Krita | Free, batch exporter plugin |
| Level maps for 2D tile games | Tiled, or the engine's own tilemap | Free, engine importers exist |
| Audio edit | Audacity; loudness work through ffmpeg (`forjia audio`) | Free, scriptable |
| Version control | Git + Git LFS, always | Every scope needs history and a way back |
| Exchange formats | glTF for 3D (FBX for Unreal skeletal work if the pipeline needs it), OGG for audio, PNG for textures | See `asset-conventions` |
| Units | meters (Unreal projects record `centimeters`) | Engine native units |

Hardware from Epic's published recommendation for the Unreal Editor on Windows: quad-core
2.5 GHz CPU, 32 GB RAM, 8 GB VRAM, DirectX 12 GPU (Unreal 5.9 page, verified 2026-12).

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Short interview: the pitch and the *Always* cards; skip references, paid tools and team. Engine the person already has, else Godot. Hand to `game-jam` (it owns the deadline) after step 6. |
| indie | Full interview. Game sheet and asset list. Tests set up with the project. |
| aa | Full interview plus team size and roles. Reference hardware written down. CI planned at start. Engine version pinned in its own commit. |
| aaa | As aa, plus platform holders' developer programs named early, milestone plan agreed before any content work, external review of the engine choice. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| `game.yaml` valid | `forjia project validate` | exit 0 |
| Engine choice reasoned | `python scripts/recommend_engine.py ... --json` saved to `.forjia/engine-choice.json` | chosen engine is first or the reason it is not is written in the report |
| Project opens headless | `forjia engine run --seconds 5` | exit 0, no errors in `forjia engine logs` |
| Tools respond | `forjia doctor` | `data.problems` empty, or each remaining problem is an install the person declined |
| Repository ready | `git lfs ls-files` after the first commit with a binary | binaries listed as LFS |

## Gotchas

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
- **"AAA" heard as "the AI will build a AAA game today"** → explain the tier means milestones over
  months or years with them deciding the vision; start with a vertical slice.
- **Treating "online multiplayer" as a small feature** → it changes architecture, testing and cost →
  confirm it explicitly and raise the scope tier by one if the team is small.
- **Overwriting an existing `game.yaml`** → `project init` refuses without `--force` → read it,
  ask before replacing.
- **Engine choice from popularity alone** → use the criteria table; every reason must point to an
  answer, the OS or the hardware.

## Explain to the user

"Your computer runs Linux with 16 GB of memory and no separate graphics card, so I picked Godot:
it is free, light and works well for a small 3D game like yours. I wrote down your game's
description and settings in a file called game.yaml so every later step follows the same plan.
The empty project opens without errors; next we make the first playable piece."

## Resources

- [interview](assets/interview.md): the question script with plain explanations. Read before step 2.
- [engine matrix](assets/engine-matrix.md): OS, hardware, target and cost criteria. Read at step 3
  and when the person asks why.
- [answers format](references/answers-format.md): example answers file for `forjia project init`. Read at step 5.
- `scripts/recommend_engine.py`: ranks engines from `env detect` plus answers. `--help`, `--json`; exit 0 ok, 1 no engine fits, 2 bad input.

## Related skills

- `gamedev-router`: everything after the project exists.
- `tool-setup`: plugins, settings, MCP servers, Git LFS.
- `decision-cards`: the card format every question here uses.
- `game-sheet-template`, `gamedev-method`: the sheet and working method.
- `scope-and-milestones`: tiers and the milestone plan.
- `asset-conventions`: units, axes, naming before the first asset.
- Upstream workflows: `prototype-fast`, `game-jam`, `game-loop`.

## Sources

- Epic, hardware and software specifications for Unreal Engine: https://dev.epicgames.com/documentation/unreal-engine/hardware-and-software-specifications-for-unreal-engine
- Godot download and supported platforms: https://godotengine.org/download
- Unity system requirements: https://docs.unity3d.com/Manual/system-requirements.html
- O3DE system requirements: https://docs.o3de.org/docs/welcome-guide/requirements/
- CRYENGINE: https://www.cryengine.com/
- Godot console support (through third-party publishers): https://docs.godotengine.org/en/stable/tutorials/platform/consoles.html
- Last verified: 2026-12 (Unreal hardware page for 5.9); other engine requirements change with each release, re-check before quoting numbers.
