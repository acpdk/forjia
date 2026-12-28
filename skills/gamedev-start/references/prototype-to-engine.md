# From a three.js prototype to the engine of the finished game

Read when a prototype made in three.js passed (`prototype-fast` says keep, or the fun gate passed) and
the person wants the full game, a demo or a tech demo.

The prototype proved an idea; it is not the first version of the game. Take its decisions, numbers
and files, and write the code again with the engine's own systems. A line-by-line translation
brings the prototype's shortcuts and leaves out what the engine was chosen for.

If the person prefers to stay in three.js, say the trade-off once and continue there
(`engine-threejs`): the code still gets its rewrite as production code, in the same engine.

## Steps

1. **Freeze the evidence.** Commit the prototype. Save what the engine version will be compared
   with: captures of the main views, a bot run or a recording of the core action, and every tuning
   value with its unit. Measure what the player feels and the code hides: jump height and time in
   the air, time to top speed, stopping distance, time from the key press to the first visible
   change.
2. **Choose the engine.** Run `recommend_engine.py` with the new `--deliverable` and the real
   targets; the engine is ForjIA Engine unless they ask for another. The kickoff cards a prototype skipped (soul, look, content,
   store) are asked now, because the full game needs them.
3. **Make room.** Keep the prototype in `prototypes/<idea>/`, out of the new project's folders and
   never imported by it. Then rewrite `game.yaml` with the new `deliverable` and `engine`
   (`forjia project init --answers FILE --force`, after reading the old one), create the project with
   `forjia engine project.create`, and make a new plan
   (`game-orchestrator`, `orchestrate.py init --force`) or new milestones in guided mode.
4. **Rebuild the core action first**, in a greybox, with the prototype's numbers. Compare it with the
   measures of step 1 before adding any content, and tune until it matches or the person prefers
   the new one.
5. **Pass the fun gate again** in the engine (`find-the-fun`). Input, physics and camera changed, so
   the old pass does not prove the new build.
6. **Bring the assets** through the engine's import (`blender-to-engine`, `textures-to-engine`,
   `audio-to-engine`), then continue with the plan.

## What goes across

| From the prototype | In the engine |
|---|---|
| Pitch, seed, rules, decision log, fun-gate results, playtest notes | Kept as they are: they do not depend on the engine |
| Tuning values | Kept, after converting units and axes (below) |
| Rules with no engine calls (score, economy, turn order) and their tests | Ported to the engine's language, tests first |
| `.glb` models, PNG textures, OGG and WAV sounds made for the final look | Imported again from their sources, with the licence rows of `docs/assets.csv` |
| Positions in `src/scenes/*.json` | A starting layout, converted with the table of `set-dressing` (engine placement reference) |
| Placeholder art, debug HUD, hard-coded shortcuts | Left behind |
| Rendering, input, camera, physics, UI and sound code | Written again with the engine's systems |
| TSL or GLSL shaders, post-processing | Written again; keep a capture as the target (`toon-shading`, `vfx`, the engine's shader skill) |

## What changes the feel without an error

| Topic | three.js prototype | Check in the engine |
|---|---|---|
| Units | 1 unit = 1 m | Unreal uses centimetres: speeds, sizes and gravity times 100. Godot 2D works in pixels: fix one pixels-per-metre value and use it everywhere |
| Axes | +Y up, right-handed | Godot 3D is the same. Unity is left-handed. Unreal is left-handed with Z up (`game-math`, `asset-conventions`) |
| Gravity | The value the prototype sets in its own code or in Rapier | Set the same value; do not keep the engine's default |
| Physics step | Usually 1/60 s | Unity's default fixed step is 0.02 s. Set the step on purpose, then measure the jump again |
| Physics engine | Rapier | Friction, bounce, slopes and steps differ with the same numbers: compare the measures of step 1, not the values |
| Field of view | `PerspectiveCamera.fov` is vertical | Unreal's camera field of view is horizontal: convert it with `lens_calc.py` (`cinematography`) |
| Colour and light | The renderer's tone mapping and exposure | Tone mapping and light units differ: match a capture of the same view, not the numbers |

## Done when

- The engine project runs and imports nothing from `prototypes/`.
- The measures of the core action match those of step 1, or the difference was chosen and is written
  in the decision log.
- The fun gate passed on the engine build.
- `game.yaml` names the new engine and deliverable, and `forjia project validate` exits 0.
