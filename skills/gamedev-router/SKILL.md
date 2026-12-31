---
name: gamedev-router
description: >
  Routes any game-development request to the right ForjIA skills: reads game.yaml (engine,
  scope, milestone), detects the engine from project files when there is no game.yaml, works
  out which stage the request belongs to (start, design, story, art, audio, engine work, test,
  ship) and loads the one or two skills that own it. Use when unsure which skill fits, for
  "what next", "continue the game", or any request inside an existing game project. Not for
  starting a game from nothing (use gamedev-start) or doing the work itself.
---

# Game development router

Pick the skill that owns the next piece of work, load it, and start. A person using ForjIA
usually does not know the tools, so they describe results ("the jump feels floaty", "add a
boss", "make it sound better"). Translate the result into a stage and a skill, say in one
sentence which skill you are using and why, and do the work.

## When to use

- The request lands in a project and it is not obvious which skill owns it.
- The person asks "what next", "continue", "keep going" or "where are we".
- A skill finished and the next step belongs to another discipline.

**Not this skill:** no project and no `game.yaml`, including "make me a game" (`gamedev-start`,
which runs the one-shot kickoff); a one-shot run in progress (`game-orchestrator`); one
throwaway mechanic test (`prototype-fast`).

## Inputs

- `game.yaml` at the project root: `engine`, `scope` (jam, indie, aa, aaa), `milestone`,
  `platforms`, budgets. Run `forjia project validate` first; a schema error is fixed before routing.
- If there is no `game.yaml`: engine evidence from the files being discussed (see
  [engine detection](references/engine-detection.md)). An existing engine project stays on its
  engine; offer `gamedev-start` to write the missing `game.yaml`.
- `docs/game-sheet.md`, `docs/milestones.md` and `docs/status.md` when the question is "what next".
- `forjia project context`: `game.yaml`, the brief and the decisions in force. It stands for
  `.forjia/decisions.json` wherever a skill says to read it; never ask again what it holds. What the
  person decides or rejects in the chat goes to the log before you build it (`decision-cards`).
- `collaboration.mode` in `game.yaml`: `oneshot` or `phased` hands the whole request to
  `game-orchestrator` (step 1); missing or `guided` routes request by request as below.
- Each skill you load lists its own `## Decision points`; ask them as cards when its workflow
  reaches them. `collaboration.questions` in `game.yaml` (`few`, `normal`, `many`; missing means
  `normal`) sets how many cards to ask. Vendored upstream skills have no Decision points and keep
  their own question rules; ask their questions as cards too.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should we work on next? | 2–3 unchecked tasks from the current milestone in `docs/milestones.md`, the first one first (it is next in the plan) / the task that fixes the worst open bug in `docs/status.md` | *Always*, at step 2 when the person says "what next", "continue" or "keep going" |
| The current milestone has nothing left: what now? | Check its exit criteria and plan the next milestone (`scope-and-milestones`) / playtest what exists first (`playtesting`) / fix the known debt before adding more | At step 2 when `docs/milestones.md` has no unchecked item |
| This request is not in the current milestone: when do we do it? | Add it to the next milestone (keeps the current one on time) / swap it in for a current task of similar size / do it now and move the milestone date | At step 2 when the request adds a feature the milestone does not list |
| The game already has a look. Which one goes on? | the look it has now / the new look, seen in one scene of the game / the look it has now with one change | *Taste.* *Always*, before a new look reaches a second scene (`changing-a-look.md` of `art-style-profiles`) |
| This is a jam: test the fun first or build straight away? | Quick fun test with 3 people first (catches a dull core early) / build straight away and test at the end | At step 4, jam scope only, when production is requested, the gate has not passed and the log has no answer |

## Workflow

1. **Locate the project.** Talk to the person in their language; write every file in English for
   agents (`gamedev-method`, Language). Read `game.yaml`. If it is missing and there are no engine files, hand
   off to `gamedev-start`. If it is missing but engine files exist, keep that engine. If it has
   `collaboration.mode: oneshot` or `phased` and `.forjia/brief.json` exists, hand off to
   `game-orchestrator`: it resumes the run, grows a trial into the full game ("extend to the
   full game"), starts a polish round on a delivered game ("polish it"), or adds the request to the plan as new tasks without asking anything. Run
   `forjia flow next`: it names the game's current stage from its files; a request that skips
   past it (a release before the delivery gate, code before the design) does that stage first.
2. **Name the stage.** Match the request to a row in [Route by stage](#route-by-stage). A request
   about how something *feels or reads to the player* is a design or craft skill; a request about
   *making it work in the engine* is an engine skill. Many requests need one of each: load the
   design skill first, then the engine skill to build it. For "what next", "continue" or "keep
   going", ask the next-task card (Decision points) instead of picking silently. When the request
   is not in the current milestone, ask the new-work card before routing it.
   **A short or vague request** ("make it more fun", "add enemies", "it looks bad") is read the
   way `gamedev-start` reads an opening prompt (its reading-the-prompt asset): find what it says,
   what it implies given `game.yaml`, the brief, the pillars and `.forjia/decisions.json`, and
   the result the person wants. Restate it in one sentence as a concrete task and start. Ask a
   card whenever a real doubt is left about what they want, all doubts in one prompt, and never
   one the request, the brief or the log already settles. When it changes the look of a game that
   already has one, read `changing-a-look.md` of `art-style-profiles` before any art skill.
   **A request that adds or changes a part of the game** is judged with `viability-check` before it is
   routed: whether it can be built and kept alive, and whether it fits the core loop and what exists. An
   ordinary request passes in silence; one that does not hold gets its card first.
3. **Add the engine binding.** For engine work load `engine-<engine>` for the contract
   (`forjia engine <op>`), then the coding skill for the API (`godot-*`, `unity-*`, `unreal-*`,
   `threejs-*`).
   A new game or prototype uses ForjIA Engine (`engine-forjia`) unless the person asks for another.
   **Load a skill of three.js, Godot, Unity, Unreal, O3DE or CRYENGINE only
   when `game.yaml` names that engine, the project already uses it, or the person asks for it**:
   those skills are left out of the skill list on purpose. Read one with `skill_read`, or from the
   folder `forjia skills path NAME` prints.
   O3DE, CRYENGINE and ForjIA Engine have no coding skills; use `engine-o3de` / `engine-cryengine` /
   `engine-forjia` with `game-code-quality`. Other engines: [upstream routing](references/upstream-routing.md).
4. **Fun gate before production.** While `game.yaml` has `milestone: concept` or `prototype`,
   content production (levels beyond a test level, final art, music, voice, story volume, more
   features) waits until the core loop is proven fun. From the project root run
   `forjia run find-the-fun/check_fun_gate.py .forjia/fun-gate.json --require-passed`
   (`forjia run SKILL/SCRIPT.py` runs a script of any skill). Exit 0: go on. Exit 1 or 2 (failed or no file): route to
   `find-the-fun` (and `mechanics-design` when the rules are not written yet), say why in one
   sentence, and build only prototypes and greyboxes. Skip the gate when:
   - scope is `jam` and `.forjia/decisions.json` records "build straight away" on the jam card
     (Decision points; ask it if it is not recorded);
   - the request is `prototype-fast` work (that is the test itself) or a `game-loop` "make me a
     game" run, which has its own build, play and improve passes;
   - the milestone is already `vertical-slice` or later; offer `find-the-fun` once if the
     project has no `.forjia/fun-gate.json`.
5. **Add a genre guide** when the game is of a known genre and the request is about its structure
   (`platformer`, `rpg`, `roguelike`, `fps-shooter`, `puzzle`, `tower-defense`, `card-game`,
   `survival-crafting`, `visual-novel`, `strategy-rts`, `racing`, `fighting-game`, `stealth`,
   `metroidvania`).
6. **Apply the method.** Any change to code or assets in a repository follows `gamedev-method`
   (branch, small PR, audit, CI). Close every piece of work with `verify`.
7. **Say what you picked.** One sentence: "I'm using level-design for the layout and engine-godot
   to build it." Then start.

## Route by stage

| Stage | The person says | Skill |
|---|---|---|
| Start | "new game", "make me a game", "which engine", "what tools do I need" | `gamedev-start`, `tool-setup` |
| Whole game | "build all of it", "continue the run", a one-shot project | `game-orchestrator` |
| Plan | "how big", "milestones", "cut features", "what next" | `scope-and-milestones`, `game-sheet-template` |
| Viability | "is this possible", "what do you think of my idea", "am I asking too much", "be honest" | `viability-check` |
| Vision | "what is the game about", pillars, core loop | `design-pillars` |
| Soul | "it feels generic", "give it soul", "avoid clichés", "make it personal", style bible | `game-soul` |
| Mechanics | rules, player actions, choices, difficulty, progression, rewards | `mechanics-design`, `design-lessons` |
| Fun | "is it fun?", "it's not fun", prototype test, keep or drop an idea | `find-the-fun` |
| Fun quality | "it's boring", "feels off", repetitive, unfair, "avoid the classic mistakes", core loop before code | `fun-review`, `design-lessons` |
| Levels | layout, map, dungeon, "players get lost", "boring level" | `level-design`, `tilemaps` |
| Feel | "floaty", "no impact", juice, screen shake, coyote time | `game-feel` |
| Combat | enemies, bosses, damage, "too hard", "unfair hit" | `combat-design`, `ai-behavior-design` |
| Living characters | villagers, shopkeepers, animals, daily routines, "the town feels dead", "NPCs just stand there", memory of what the player did | `npc-daily-life` |
| Movement AI | A*, navmesh, flow fields, "units get stuck", crowds, hundreds of agents | `pathfinding`, `crowd-simulation`, and in Godot `godot-navigation` |
| Game maths | "the turret misses", aim ahead, throw an arc, turn to face, smooth at any frame rate, follow a curve | `game-math` |
| Vehicles and destruction | car handling, tyres, suspension, karts; breakable walls, fracture, debris | `vehicle-physics`, `destruction` |
| Economy | currency, prices, loot, XP curve, crafting balance | `economy-and-balancing` |
| UI | HUD, readable text, controller navigation | `ui-hud-design`, `ux-onboarding` |
| Devices and screens | "make it for phones", PC and mobile, touch controls, 1440p, 4K, ultrawide, portrait | `platform-profile`, then `ui-hud-design`, `input-systems` |
| Menus | Title, pause, save slots, dialogs, back and focus flow | `menu-system` |
| Settings | Graphics quality presets, display, audio sliders, controls, rebinding | `settings-and-options` |
| UI look | UI style, fonts, colours, component states, menu motion | `ui-art-direction` |
| Tutorial | "players don't understand", onboarding, first five minutes | `ux-onboarding` |
| Access | subtitles, colour-blind, remapping, difficulty options | `accessibility` |
| Multiplayer | co-op, PvP, servers, lag, cheating | `multiplayer-design` |
| Netcode | client prediction, server reconciliation, lag compensation, snapshot rate, bandwidth | `netcode-authoritative` |
| Online play in a browser | "play with friends by a link", rooms, Colyseus, PartyKit, boardgame.io, WebSocket, WebRTC | `multiplayer-design`, then `web-multiplayer` |
| Rollback | GGPO-style rollback, input delay, frame advantage online, peer-to-peer fighting or action | `rollback-netcode`, `deterministic-simulation` |
| Determinism | lockstep, replays drift, desync, fixed point, checksums | `deterministic-simulation` |
| Story | world, lore, factions, themes | `worldbuilding-and-story` |
| Structure | branching, choices, story graph | `narrative-structure` |
| Finished game | "it has no ending", "feels like a demo", "make a tech demo", "make it the full game" | `game-completion`, then `endings` |
| Ending | "how does it end", multiple endings, final boss as climax | `endings` |
| Quests | missions, side quests, journal | `quest-design` |
| Dialogue | lines, barks, voice, choices | `dialogue-writing`, then `dialogue-systems` to implement |
| Story scenes | cutscene script, story scene, intro or ending scene, "write the script" | `cutscene-script`, then `storyboard-and-previs` |
| Game text | tutorial text, item descriptions, quest journal, menu wording, achievements, loading tips | `game-text` |
| Writing quality | "is the writing good?", flat dialogue, characters sound alike, players skip the story | `narrative-review` |
| Characters | look, silhouette, cast, shape language | `character-design` |
| 3D models | model, mesh, low poly, LOD | `model-sourcing` (Blender or Bob), then `character-modeling`, `blender-modeling` or `bob-modeling` |
| Rig and animate | skeleton, walk cycle, attack animation | `blender-rigging-anim`, `animation` |
| Runtime animation | foot IK on slopes, look-at, hand on a ledge, ragdoll, hit reactions, springs, tails, motion matching | `inverse-kinematics`, `ragdoll-physics`, `procedural-animation`, `motion-matching` |
| UV and bake | UVs, normal map, AO | `blender-uv-bake` |
| Materials | textures, PBR, procedural materials, painting | `materials-procedural`, `texture-painting` |
| 2D art | sprites, pixel art, icons, tiles | `art-2d`, `tilemaps` |
| Look | lighting, mood, "too dark" | `lighting-and-mood`, `game-visuals` |
| Colour | palette, "colours clash", colour script, colour-blind palette | `color-theory` |
| Grade | colour grading, LUT, bloom, film look, post effects | `color-grading-and-post` |
| Framing | composition, "where should the eye go", key art, screenshots | `composition-and-framing` |
| Art style | pixel art game, low poly, cartoon, cel shading, toon, hand-painted, voxel, retro, realistic, "doesn't look like the style" | `art-style-profiles` |
| Toon shader | cel shading in the engine, toon ramp, outlines, "shadows look smooth", anime look | `toon-shading` |
| Water | sea, river, lake, waves, shoreline foam, "water looks like plastic" | `water-shaders` |
| Volumes and SDF | volumetric fog or clouds, metaballs, SDF shapes, raymarching | `raymarching-sdf` |
| GPU compute | "move it to the GPU", 100,000 particles, GPU simulation, compute shader | `compute-shaders` |
| Engine shaders | Shader Graph, URP HLSL, SRP Batcher; Unreal materials and instances; three.js TSL and WebGPU | `unity-shaders`, `unreal-materials`, `threejs-tsl` (Godot: `godot-shaders`) |
| Effects | particles, explosions, magic | `vfx`, then the engine particle skill |
| Camera | cutscenes, shots, camera follow | `cinematics-and-camera`, `camera-systems` |
| Cinematic look | lenses, depth of field, "make it cinematic", "like a film", camera moves, photo mode | `cinematography` |
| Scenery | props, clutter, wear, "looks empty", "the boxes repeat", "nobody lives here" | `set-dressing` |
| Storyboard | storyboard, animatic, previs, editing a scene | `storyboard-and-previs` |
| Faces | lip sync, expressions, blinking, "faces look dead" | `facial-animation` |
| Which sound tools | "sounds too basic", realistic sound, AI music or voices, what fits this game | `audio-sourcing` |
| Sound | sound effects, footsteps, hits | `audio-sfx`, `audio-design` |
| Music | soundtrack, loops, adaptive music | `music-production`, `adaptive-music` |
| Mix | "too loud", volume balance, loudness | `audio-mix` |
| 3D sound | where sounds come from, walls muffling, room echo, headphones, too many sounds at once | `spatial-audio` |
| Voices | voice acting, recording lines, AI or synthetic voices, lip sync, subtitle timing | `voice-and-dialogue-audio` |
| AI in the game | AI NPCs, LLM in the game, local model, llama.cpp, runtime TTS | `local-ai-runtime` |
| Into the engine | import, export, "model looks wrong in engine" | `blender-to-engine`, `textures-to-engine`, `audio-to-engine`, `asset-conventions` |
| Assets list | what assets we need, licences, credits | `asset-production-plan` |
| Free assets | free textures, HDRIs, models, sounds, CC0, "don't make it, find it" | `free-assets`, then `asset-production-plan` |
| Services with an account | Tripo, ElevenLabs, Retro Diffusion, "a paid generator", API key, what it costs | `account-services` |
| Real 3D models | capsules, cubes or spheres instead of characters, "use real models", placeholders in 3D | `model-sourcing`, then `character-modeling` or `blender-modeling` |
| Engine work | scenes, scripts, input, run, build | `engine-<engine>` plus coding skill |
| Code health | "messy code", refactor, big files | `game-code-quality` |
| Speed | FPS drops, steady stutter, memory, size, "will it run on Steam Deck" | `performance-budgets`, then `engine-optimization` (with `performance-optimization`) |
| GPU cost | "the GPU is the bottleneck", which pass is slow, costly shader, phone gets hot | `gpu-profiling` |
| Loading | long loads, hitches when entering areas or on first effects, shader stutter, streaming | `loading-and-streaming` |
| Big worlds | terrain, heightmaps, grass and trees, open world, World Partition, cells, LOD, HLOD, impostors | `terrain-systems`, `vegetation-foliage`, `open-world-streaming`, `lod-hlod` |
| Architecture | ECS outside Bevy, data-driven content, tables and schemas, mods and mod loading | `ecs-architecture`, `data-driven-design`, `modding-support` |
| Test | playtest of a later build, bug hunt | `playtesting`, `verify` |
| Bot play | "play it yourself", can every level be finished, a bot route, "it gets stuck here" | `playthrough-bot` |
| Judge the look | "does it look good?", compare with a reference, "looks amateur", captures side by side | `visual-review` |
| Translate | languages, translation, fonts | `localization` |
| Ship | build, export, sign, upload, launch checklist, "is it done", "QA passed" | `build-and-ship`, `release-checklist` (its `delivery_gate.py` decides: feature-qa coverage, music heard, CREDITS) |
| First release | "how do I publish it", "I have never published a game", "where were we with the store" | `publish-guide` |
| Patents | "is this patented", "could they sue us", "avoid patents", another way around one | `patent-check` |
| Privacy | privacy policy, "what data does my game collect", GDPR, COPPA | `privacy-policy` |
| Store page | store page, description, screenshots for the store, capsules, icon | `store-listing` |
| PC stores | Steam, itch.io, Epic Games Store, GOG | `steam-publish`, `itch-publish`, `epic-publish`, `gog-publish` |
| Phone stores | Google Play, Play Console, AAB, closed test, App Store, TestFlight, App Store Connect | `google-play-publish`, `apple-publish` |
| Consoles | PlayStation, Xbox, Switch, devkit, ID@Xbox, certification | `console-publish` |

Cross-engine systems (saves, input, physics, AI code, shaders, procedural generation) are in the
[upstream routing](references/upstream-routing.md) under Disciplines.

## Defaults

- Load at most two skills at a time: the owner of the problem and its engine binding.
- When two skills match, the one closer to the player's experience goes first (design before
  engine), and the engine skill decides how to build it.
- "What next" with no other context: the next-task card, with the first unchecked item of the
  current milestone in `docs/milestones.md` recommended; if there is none, the milestone-done card.
- No engine named and no engine project: ForjIA Engine, for a prototype too. A three.js prototype that becomes the full game follows its
  prototype-to-engine reference.
- Unknown or custom engine: keep it, follow [custom engines](references/custom-engines.md).

## Depth by scope

| Scope | Routing changes |
|---|---|
| jam | Skip production skills except `scope-and-milestones`; one design skill, then build. |
| indie | Add `game-sheet-template` and `asset-production-plan` before the first content milestone. |
| aa | Add `performance-budgets`, `accessibility` and `localization` from pre-production. |
| aaa | Every discipline owner reviews its area at each milestone; route through `gamedev-method` audits. |

## Review gate

- The chosen skill names are real folders: `forjia skills list --engines all` lists them. A name that is
  not there is a routing error; pick again.
- `forjia project validate` passes, and the engine, scope and milestone you told the person match
  `game.yaml`.

## Gotchas

- **Routing to the engine skill for a design problem.** "Combat feels unfair" loaded as an
  `unity-*` coding task changes numbers at random. Load `combat-design` first; it says which
  numbers to change and why.
- **Changing engines by accident.** A web or Unity example in a skill is not a reason to migrate.
  The engine in `game.yaml` or the project files wins.
- **Loading every related skill.** Context fills and the work stalls. Two skills, then start.
- **Taking a vague request literally, or answering it with five questions.** "Make it more
  fun" is not a request for new features, and a questionnaire stalls a person who could not
  name the problem. Read it against the brief and the last playtest, name the likely cause
  ("the jump has no air control"), and fix that; one card only when two causes are equally
  likely.
- **Asking the person which skill to use.** They do not know the skills. Decide, and say why.
- **Skipping verify.** Work is not done until `verify` has an artifact for it.
- **Picking the next task silently on "continue".** The person loses the steering wheel. Ask
  the next-task card with 2–3 tasks from the plan, recommended first.

## Resources

- [references/engine-detection.md](references/engine-detection.md): project fingerprints and
  version sources for every engine.
- [references/upstream-routing.md](references/upstream-routing.md): engine, discipline, genre and
  workflow skills with trigger words and companions.
- [references/custom-engines.md](references/custom-engines.md): working inside an engine with no
  skill.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

---

Based in part on the `router` skill of [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) at commit
`70affc7` (Apache-2.0), rewritten and extended by ForjIA.
