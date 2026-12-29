# Brief format

Contents: the example, the fields, the rules.

`.forjia/brief.json` is written once, at the end of the kickoff round in `gamedev-start`, and is
the contract for the whole run: every task, review and the final report are judged against it.
Check it with `forjia run game-orchestrator/orchestrate.py check-brief .forjia/brief.json`.

```json
{
  "game": "<game-name>",
  "date": "2026-12-17",
  "pitch": "<the idea the person chose, in one sentence>",
  "player_experience": "<what the player should feel>",
  "core_loop": "<what the player repeats, in order>",
  "deliverable": "full-game",
  "deliverable_asked": "I want a game people can finish in an evening",
  "scope": "indie",
  "dims": "3d",
  "genre": "platformer",
  "art_style": "<the look, in the person's words>",
  "style_family": "low-poly",
  "references": ["<a game or work the person named> (<what to take from it>)"],
  "engine": "godot",
  "targets": ["windows", "linux"],
  "platform": {"profiles": [
    {"device": "pc", "orientation": "landscape", "resolutions": ["1920x1080", "2560x1440"],
     "lowest_hardware": "A laptop with integrated graphics and 8 GB of RAM"}]},
  "polish": "later",
  "effort": "overdrive",
  "budget": "balanced",
  "mode": "oneshot",
  "reach": "full",
  "content": {
    "levels": 5,
    "narrative": true,
    "cinematics": "full",
    "voice": false,
    "combat": false,
    "enemies": true,
    "economy": false,
    "multiplayer": "none",
    "languages": ["en", "es"],
    "music": true,
    "sfx": true,
    "publish": true
  },
  "technology": ["moving-bodies", "water"],
  "settled": {
    "deliverable": {"from": "said", "words": "a game people can finish in an evening"},
    "narrative": {"from": "implied", "words": "<their words that imply a story>"},
    "cinematics": {"from": "asked", "words": "Scenes at the key moments"},
    "voice": {"from": "delegated", "words": "You decide the rest"}
  },
  "viability": [],
  "acceptance": [
    {"id": "A1", "criterion": "The game runs from the title screen to the ending.",
     "check": "bot full run: .forjia/bot-runs/full-*.jsonl ends with run_end result=win"},
    {"id": "A2", "criterion": "A first session lasts at least 20 minutes.",
     "check": "median bot session minutes in docs/final-review.md"},
    {"id": "A3", "criterion": "Steady 60 fps on the reference machine.",
     "check": "performance-budgets frame stats report"}
  ],
  "soul": {
    "seed": "<the moment they would tell a friend about, or the true thing of theirs>",
    "core_emotion": "<how the idea they chose feels>",
    "odd_rule": "<the rule of the idea they chose, or none>",
    "personal_details": ["<a detail only they would add>"],
    "banned": ["<a phrase they are tired of>"],
    "seed_source": "person"
  },
  "allowed": {"install_tools": true, "paid_tools": false, "network": true, "asset_keys": false, "ai_audio": false,
              "computer_use": false},
  "constraints": ["Only free and open tools", "No gore"],
  "notes": "Anything the person said that does not fit a field, in their words, in English."
}
```

| Field | Meaning |
|---|---|
| `game`, `pitch`, `scope`, `dims`, `engine`, `targets` | Same values as `game.yaml`. ForjIA Engine (`forjia`) only takes windows, linux, macos, steamdeck and web. |
| `deliverable`, `deliverable_asked` | Required. What the person asked for: `full-game`, `demo`, `tech-demo` or `prototype` (`game-completion`), and their words that say so, quoted; the quote is required for anything but a full game. It decides the tasks of the plan and what the delivery gate asks. A `tech-demo` needs no `core_loop`, and a `tech-demo` or `prototype` needs no `soul` or `style_family`. |
| `platform` | Required. One profile per device the game is designed for: `device` (`pc` or `mobile`), `orientation` (`landscape`, or `portrait` for a phone game held upright), `resolutions` (`WIDTHxHEIGHT`, the first is the base the UI is laid out at) and `lowest_hardware` (the most modest machine the game must run well on; required, `performance-budgets` budgets for it). Default when the person did not choose: one PC profile, landscape, `1920x1080`. A phone target (`android`, `ios`) needs a mobile profile, a mobile profile needs `android`, `ios` or `web` (a phone browser game), and each profile is designed for its device, not ported (`platform-profile`). The `platform-plan` task turns it into `docs/platform.json`. |
| `art_style`, `style_family` | The look in the person's words, and the one style family (`art-style-profiles`: `pixel-art`, `illustrated-2d`, `low-poly`, `cartoon`, `toon`, `hand-painted`, `voxel`, `retro-3d`, `realistic`, `stylized-realism`, `anime-3d`, `hd-2d`, `vector-flat`, `silhouette`, `painterly-3d`, `papercraft`, `noir`, `retro-console`) whose profile every art task follows, and whose target (six pillars, `style-targets.md` reference) the art direction, each level and the final review are scored against. Required: the family must suit `dims`. The person's reference captures go in `docs/style-references/` and set the target's band. Same values as `game.yaml`. |
| `visual_target` | Optional. `aaa` when the person asked for a AAA, "triple A" or big-studio look: every art, lighting and post task aims at the AAA target (`art-style-profiles`, `aaa-target.md` reference), and the art direction, each level and the final review are scored against it with `forjia review visual --target aaa` (`visual-review`). Needs `dims` `3d` and `style_family` `realistic`. A goal, not a promise: the report gives the measured gap. Absent: the style family's own target. |
| `player_experience` | One sentence: what the player should feel. Reviewers test every task against it. |
| `core_loop` | The loop the fun gate tests. |
| `mode` | `oneshot` (default): nothing is asked after the kickoff. `phased`: the same run, with a stop after design, the fun gate, production and polish where the orchestrator asks one to three key cards. Same value as `game.yaml` `collaboration.mode`. |
| `reach` | `full` (default): every level. `one-level` or `few-levels` (the first 3): a trial finished with art, music and polish, while every level is still designed; `orchestrate.py extend` grows it into the full game later. A trial prepares no store page, and needs a game with more levels than it builds. |
| `polish` | `later` (default): the first delivery is the complete, playable game, with each QA case played once and no improvement passes; the person asks for polish rounds afterwards (`orchestrate.py polish`). `now`: the passes of `effort` and every QA case come before the first delivery, which takes much longer; only when the person asked for it. |
| `effort` | Used with `polish: now`. `quick`, `arcade`, `overdrive`, `insane` or `ultra`: the number of improvement passes (game-loop effort table). It changes how long the run takes, never whether it finishes. |
| `budget` | `max`, `balanced` (default) or `min`: how many tokens the run may spend. It picks the model tier and effort of each role and the review rounds (Models table in [roles](roles.md)); in every budget design, code and the guardian never sit on a weaker tier than another role. It changes cost and how carefully each task is checked, never whether the run finishes. |
| `guidance` | Optional: `auto` (default), `open`, `standard` or `closed`: how closed the steps of each work order are (Models in [roles](roles.md)). Never ask about it. Set `closed` only when the person says the model they use is small or gets lost. |
| `content` | What the plan template expands: number of levels (default by scope: jam 1, indie 5, aa 12, aaa 30; common practice), story (`narrative`), `cinematics` (`none`; `short`: an intro and an ending; `full`: also the key moments), `voice`, combat, enemies, economy, multiplayer, `music`, `sfx`, languages, and whether store pages are prepared. Any size may have any part: the scope never adds or removes one. Every field is required except in a tech demo or a prototype. |
| `technology` | What the game needs beyond its engine: physics, vehicles, destruction, pathfinding, a large world, netcode... Ids from [technology.json](../assets/technology.json), whose `what` says when each applies. It adds skills to tasks, and tasks with their own checks (`vehicles`, `world`, `character-motion`...). You choose it from the answers and never ask the person about it: read every `what` and list each one the pitch, the references or `content` needs ("like Cyberpunk 2077": vehicles, ragdolls, crowds, ground-contact...). `[]` when nothing applies, as in a card game. The genre's own entries are always added. Absent: the plan uses the ones the brief's words name, and `check-brief` warns. |
| `settled` | Required. Where each choice that is the person's came from: `from` is `said` (their words), `implied` (their words have one reading), `asked` (a card) or `delegated` ("you decide"), and `words` quotes them. The example is shortened; the keys are `deliverable`, `scope`, `dims`, `genre`, `style_family`, `platform`, `lowest_hardware` and every `content` field (a tech demo or a prototype: `deliverable`, `dims`, `platform`, `lowest_hardware`). A missing key is a doubt nobody asked about: ask it. `music` or `sfx` `false` must be `said` or `asked`. |
| `viability` | Required in a new brief. One row per ask that carries a limit: the verdict, the fact it rests on, what it needs or the version offered, and what the person decided (`viability-check`, record reference). `[]` when every ask was judged and none carries one. Online play, aaa size and the AAA look always need a row. |
| `soul` | Required. The person's own truth and what grows from it (`game-soul`): `seed` (something lived, an obsession or a real place, in their words, translated faithfully to English), `core_emotion` (what the player feels, past the obvious), `odd_rule` (the one constraint the game grows from, or `none` when the person chose none), optional `personal_details` and `banned` (their own clichés, as the words that would appear in the game), and `seed_source` (`person`, or `agent` when they declined and the agent wrote one). The guardian judges every creative task against it. |
| `acceptance` | Measurable criteria with the command or artifact that proves each. The final review fills `evidence`. At least one. |
| `allowed` | What the person approved at kickoff. `install_tools: false` means only tools already installed. `asset_keys: true` means asset services whose keys the person set as environment variables (for example `FREESOUND_API_KEY`) may be used; the keys themselves are never written down. `ai_audio: true` lets the audio tasks use open AI models on the person's computer (`audio-sourcing`); the store page must then declare it, so only the person's yes sets it. `computer_use: true` lets a host that can control the screen do editor steps that have no command line (autonomy contract, Tools); `false` or absent turns those steps into handoffs. |
| `constraints`, `notes` | The person's own limits and words, kept verbatim. |

Rules:

- Some checks hold for every game whatever the brief says, so they are not acceptance rows: the
  plan's integration and final review prove music in every state and a sound for every event
  (`check_audio_map.py play`), and the soul review proves one style (`check_soul.py cohesion`).

- Every kickoff answer lands in the brief or in `game.yaml`; nothing is left in the conversation.
- Acceptance criteria are things a script, a capture or a bot log can show. "Feels good" becomes
  "bot measures from the fun gate stay at or above round 1" plus the reviewer's verdict.
- The brief is not edited during the run, except when the person changes what they want: append
  their words to `notes` with the date and record what they decide (`decision-cards`), update the `content` field and its `settled` entry, and
  add or skip the tasks it changes.
