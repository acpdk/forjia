# Upstream review

ForjIA builds on [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)
(Apache-2.0), vendored at commit `70affc740b0922045f13f673e582c9605b3e7069` (2026-12-16). This file
records what was done with each upstream skill. The vendored tests in `tests/upstream/` carry the same notice in their first lines. `catalog.yaml` holds the same status per skill.

## Statuses

| Status | Meaning |
|---|---|
| replaced | A ForjIA skill took over the job; the upstream text was used as one of its sources. |
| adopted | Vendored under its own name, flat in `skills/`. Checked: frontmatter and links pass `forjia skills validate --strict`, names of replaced skills were updated, and skills that overlap a ForjIA skill now name it under "Related skills". The body is upstream's. Every adopted skill that ForjIA changed ends with a "Modified by ForjIA" notice, as Apache-2.0 section 4(b) requires; `unchanged` skills are byte-identical to upstream. |
| improved | Adopted and then rewritten in part by ForjIA. None yet. |
| dropped | Not vendored. None: the engines outside ForjIA's five-engine contract stay available for people who already use them. |

An adopted skill keeps upstream's section layout (no Review gate or Depth by scope), so the
validator applies the ForjIA section rules only to `source: forjia` skills.

## Replaced

| Upstream | ForjIA | What changed |
|---|---|---|
| `router` | `gamedev-router` | Reads `game.yaml`, routes by production stage to the ForjIA skills, adds O3DE and CRYENGINE detection. Upstream's engine detection, custom-engine guide and routing table are kept as its references. |
| `level-design` | `level-design` | Adds guidance techniques, teaching sequence, pacing curve, metrics from the real controller and a script-checked review gate. |
| `game-feel` | `game-feel` | Keeps upstream's tiers and feedback bundles; adds timings in simulation steps, hit-stop caps and a checker. |
| `game-ui-ux` | `ui-hud-design` | Adds HUD priority, diegetic categories, XAG text size and contrast, safe areas and a checker. |

## Adopted

Last verified is upstream's own date in each skill's Version notes.

| Skill | Layer | Last verified | Status | ForjIA changes |
|---|---|---|---|---|
| `ai-behavior-trees-utility-ai` | craft | 2026-11-11 | adopted | ForjIA companions added |
| `audio-design` | craft | 2026-11-30 | adopted | ForjIA companions added, renamed links |
| `bevy-ecs` | engines | 2026-11-30 | adopted | unchanged |
| `camera-systems` | craft | 2026-11-30 | adopted | ForjIA companions added |
| `card-game` | genres | 2026-11-11 | adopted | ForjIA companions added, renamed links |
| `create-game-assets` | craft | 2026-11-30 | adopted | ForjIA companions added, renamed links; Pillow floor raised to 13.0.0 for GHSA-8g5g-8vmr-9782 (requires-python kept at upstream's >=3.10; Pillow 13 itself needs 3.11) |
| `defold-core` | engines | 2026-12-14 | adopted | renamed links |
| `dialogue-systems` | craft | 2026-11-30 | adopted | ForjIA companions added, renamed links |
| `ebitengine-game` | engines | 2026-12-14 | adopted | renamed links |
| `fps-shooter` | genres | 2026-11-11 | adopted | ForjIA companions added |
| `game-ai` | craft | 2026-11-11 | adopted | ForjIA companions added |
| `game-docs` | production | — | adopted | ForjIA companions added; test helper `testing` marked `__test__ = False` so pytest does not collect it |
| `game-jam` | production | 2026-11-30 | adopted | ForjIA companions added |
| `game-loop` | production | — | adopted | ForjIA companions added |
| `game-visuals` | craft | — | adopted | ForjIA companions added; a "look AAA" row and a "best of any style" row in the words table pointing to the AAA and style targets |
| `godot-2d-movement` | engines | 2026-12-16 | adopted | unchanged |
| `godot-3d-essentials` | engines | 2026-12-16 | adopted | unchanged |
| `godot-animation` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-audio` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-csharp` | engines | 2026-12-14 | adopted | unchanged |
| `godot-export` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-gdscript` | engines | 2026-12-16 | adopted | unchanged |
| `godot-gdscript-headless-testing` | engines | 2026-12-16 | adopted | unchanged |
| `godot-multiplayer` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-nodes-scenes` | engines | 2026-12-16 | adopted | unchanged |
| `godot-physics` | engines | 2026-12-16 | adopted | unchanged |
| `godot-resources` | engines | 2026-12-16 | adopted | unchanged |
| `godot-shaders` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-signals-groups` | engines | 2026-12-16 | adopted | unchanged |
| `godot-tilemap` | engines | 2026-12-16 | adopted | ForjIA companions added |
| `godot-ui-control` | engines | 2026-12-16 | adopted | ForjIA companions added, renamed links |
| `input-systems` | craft | 2026-11-11 | adopted | ForjIA companions added, renamed links |
| `itch-publish` | production | 2026-11-30 | adopted | ForjIA companions added |
| `love2d-core` | engines | — | adopted | unchanged |
| `performance-optimization` | craft | — | adopted | ForjIA companions added |
| `phaser-arcade-physics` | engines | 2026-12-14 | adopted | unchanged |
| `phaser-core` | engines | 2026-12-14 | adopted | renamed links |
| `physics-tuning` | craft | 2026-11-11 | adopted | unchanged |
| `pixijs-rendering` | engines | 2026-12-14 | adopted | renamed links |
| `platformer` | genres | 2026-11-30 | adopted | ForjIA companions added |
| `procedural-gen` | craft | 2026-11-11 | adopted | ForjIA companions added |
| `prototype-fast` | production | — | adopted | ForjIA companions added |
| `puzzle` | genres | 2026-11-11 | adopted | ForjIA companions added |
| `pygame-core` | engines | — | adopted | unchanged |
| `roblox-characters` | engines | 2026-11-30 | adopted | unchanged |
| `roblox-datastores` | engines | 2026-11-30 | adopted | unchanged |
| `roblox-luau` | engines | — | adopted | unchanged |
| `roblox-networking` | engines | 2026-11-30 | adopted | unchanged |
| `roblox-physics` | engines | 2026-11-30 | adopted | unchanged |
| `roblox-simulator-economy` | engines | 2026-11-30 | adopted | unchanged |
| `roblox-studio-workflow` | engines | 2026-11-30 | adopted | description lengthened, renamed links |
| `roblox-ui` | engines | 2026-11-30 | adopted | renamed links |
| `roguelike` | genres | 2026-11-30 | adopted | ForjIA companions added; workflow step 2 decides first what wins a run |
| `rpg` | genres | 2026-11-11 | adopted | ForjIA companions added, renamed links |
| `save-systems` | craft | 2026-11-11 | adopted | ForjIA companions added |
| `shader-programming` | craft | 2026-11-30 | adopted | ForjIA companions added; a `style-effects.md` reference (pixel snap, palette lock, dither, HD-2D billboard, grain, fog layers per style family) |
| `steam-publish` | production | 2026-11-30 | adopted | ForjIA companions added |
| `survival-crafting` | genres | 2026-11-11 | adopted | ForjIA companions added, renamed links |
| `threejs-gltf-loading` | engines | 2026-11-30 | adopted | unchanged |
| `threejs-materials-lighting` | engines | 2026-11-11 | adopted | unchanged |
| `threejs-scene-setup` | engines | 2026-12-14 | adopted | unchanged |
| `tower-defense` | genres | 2026-11-30 | adopted | ForjIA companions added, renamed links |
| `unity-animation` | engines | 2026-11-11 | adopted | ForjIA companions added |
| `unity-build-pipeline` | engines | — | adopted | ForjIA companions added |
| `unity-build-size` | engines | — | adopted | unchanged |
| `unity-csharp-scripting` | engines | — | adopted | unchanged |
| `unity-input-system` | engines | 2026-12-16 | adopted | unchanged |
| `unity-navmesh` | engines | 2026-11-30 | adopted | unchanged |
| `unity-physics` | engines | 2026-11-30 | adopted | unchanged |
| `unity-scriptableobjects` | engines | 2026-11-11 | adopted | unchanged |
| `unity-tilemap-2d` | engines | 2026-11-30 | adopted | ForjIA companions added |
| `unreal-behavior-trees` | engines | — | adopted | ForjIA companions added |
| `unreal-blueprints` | engines | — | adopted | unchanged |
| `unreal-cpp-gameplay` | engines | — | adopted | unchanged |
| `unreal-enhanced-input` | engines | — | adopted | renamed links |
| `unreal-niagara` | engines | — | adopted | ForjIA companions added |
| `unreal-packaging` | engines | — | adopted | ForjIA companions added |
| `visual-novel` | genres | 2026-11-30 | adopted | ForjIA companions added, renamed links |
| `web-game-playtest` | engines | 2026-12-14 | adopted | ForjIA companions added |
## Updating from upstream

1. Clone upstream at the new commit next to this repository.
2. For each adopted skill, diff the upstream folder (`upstream_path` in `catalog.yaml`) against
   `skills/<name>/`. The only ForjIA edits are the "ForjIA companions" line, the renamed skill
   names (`game-ui-ux` → `ui-hud-design`, `router` → `gamedev-router`) and the fixes listed above.
3. Copy the new upstream text, reapply those edits, update the commit in `catalog.yaml` and here.
4. Run `forjia skills validate --strict` and `pytest`.

## Upstream tests

Upstream's tests for the scripts and code examples of adopted skills run from `tests/upstream/`,
with paths changed to the flat layout. Tests that extracted code from the replaced `game-feel`,
`level-design` and `game-ui-ux` skills were removed; the ForjIA skills have their own tests in
`tests/skills/`. Tests that need an engine binary (Godot, .NET, Go) are skipped when it is not
installed, and the butler installer test (a Linux CI snippet run with fake POSIX commands) is skipped on Windows. Upstream's repository tooling (site generator, trigger evals, its own validator) was
not vendored. Vendored code keeps upstream's style and is excluded from ruff.
