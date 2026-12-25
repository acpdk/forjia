---
name: bob-modeling
description: >
  Models solid 3D parts with Bob, a small free scripted modeller that runs with no window: short
  .pipe scripts with exact cuts, bevels, sweeps and lofts, a closed-solid check on every part,
  size variants in one call, LODs, and plain-colour characters with a skeleton and ready-made
  clips, written as .glb. Use for "use Bob", a hard-surface prop, machine, building or kit piece,
  many sizes of one part, or modelling where Blender is not installed. Not for choosing between
  Bob and Blender (use model-sourcing), baked or painted textures, or editing an existing model
  (use blender-modeling).
---

# Bob modeling

Deliver a `.glb` of closed, correctly sized parts from one script that rebuilds it. Bob is a
young tool (first release in December 2026): ForjIA installs one pinned version, and the checks
below, not Bob's exit code, say whether a model is good.

## When to use

- `model-sourcing` (Blender or Bob) sends the asset here.
- A Bob script (`.pipe`) has to be changed or rebuilt.

**Not this skill:** which tool makes an asset (`model-sourcing`), realistic people and animals
(`model-sourcing` generators), baked maps and UV work (`blender-uv-bake`), hand-made clips or
weights (`blender-rigging-anim`), engine import (`blender-to-engine`, engine import reference).

## Inputs

- The asset's row in `docs/assets.csv` and its entry in `docs/model-map.json`: size, use, budget.
- `docs/style-bible.md` (Palette, shape rules) and `docs/art-direction.md`.
- `game.yaml`: `engine.name`, `budgets`. `.forjia/decisions.json`: choices already made.
- `forjia env detect`: `bob`, and `bob-fbx` when the engine project imports FBX.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| May I install Bob, a free 3D modelling program (about 1 MB)? | Yes (nothing else to set up) / No, use what is already here | Before step 1, when Bob is missing and the tools card did not settle it |

What the model looks like is decided by the bible and the cards of `blender-modeling`, which apply
here too.

## Workflow

1. **Have the tool.** `forjia setup plan --tools bob`, then `forjia setup apply --yes --tools bob`
   when installing is allowed. It downloads the pinned program and refuses one whose SHA-256
   differs. Do not run the project's own `install.sh`: it takes whatever version is newest and adds
   a skill and an MCP server to the person's agent. Exit 3 later means it is missing.
2. **Read the language from the program**, not from memory: `bob spec` (about 1,000 tokens), then
   only the topic you need: `sculta` (sketches, lofts, sweeps, `smooth_add`, `unwrap`,
   `decimate`), `rig` (skeletons, clips), `materials`, `cli`. `forjia env detect` gives the path
   when `bob` is not on `PATH`.
3. **Write one script per asset**, `art-source/<asset>/<asset>.pipe`. Metres, Z up, the front
   towards -Y, the base at z = 0 (or the hinge at the origin). Start helper parts with `_` so they
   are not exported. Put sizes in named values at the top: they become the variants. One material
   per part, colours from the bible as `"#rrggbb"`.
4. **State what must hold in the script** with `assert`: `size_z(part)`, `clearance(a, b)`,
   `connected(part)`, `swing_clear(...)` for doors and lids. A wrong size then stops the build.
5. **Build:** `forjia bob build <asset>.pipe --out <path>.glb`. It writes every part and fails on
   an open solid and on a picture that did not reach the file. Read `data.parts`: size, pieces
   (`components`) and holes (`genus`) must be the ones you meant. Fix every warning about parts
   that almost touch.
6. **Variants:** the same command with `--set width=1.6`, one `--out` each. Never copy the script.
7. **LODs** as parts of the same script: `Name_LOD0 = _body | smooth(40)`,
   `Name_LOD1 = _body | decimate(0.5) | smooth(40)`, `Name_LOD2` with 0.25. For a rigged part
   decimate before or after `bind()`; weights stay.
8. **A character or creature that moves** (plain colours): `skeleton()` with the joints moved to
   your body, one closed mesh per garment bound with `bind()`, eyes and hats bound to one bone,
   and `clips()` first in the script. In Godot end the repeating clips in `_loop`. Look at the
   shoulders and hips in a moving clip, not at rest: weights are automatic, and a dent there is
   fixed by the shape or a part of its own, never by painting.
9. **Look at it:** `python <skills>/model-sourcing/scripts/model_preview.py <path>.glb --out
   <id>.png` (`--clips` when it moves). Judge that, never Bob's own render: its wood, brick, fur,
   weather and window patterns do not exist in the `.glb`.
10. **Check and hand off.** `forjia review mesh <path>.glb`; `source: "bob"` and the `script` in
    `docs/model-map.json`; then the engine import. When the asset turns out to need textures,
    weights or clips made by hand, move it to Blender with
    `forjia blender run <skills>/bob-modeling/scripts/glb_to_blend.py -- --glb <path>.glb --out
    <asset>.blend` and continue in `blender-modeling`; after that the `.blend` is the source.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version | 1.3, pinned with its SHA-256 in `env/tools.yaml` | Release checksums, 2026-12 |
| File for the engine | `.glb`: Godot, three.js, O3DE; `.fbx` with `bob-fbx` where the project imports FBX | Bob's documentation; both imported in Godot 4.7.1 |
| Round parts | 24 to 40 segments near the camera, 8 to 16 for bolts and thin rods | common practice |
| Shading | `smooth(35)` to `smooth(40)` last, after every cut and bevel | common practice |
| Organic mesh | `remesh(voxel)` or `smooth_add`, then `decimate(faces=N)` to the budget | measured: a remeshed body is several times over budget without it |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One script per kit with `--set` variants; LODs only over 500 triangles. |
| indie | One script per asset, asserts for every size the game relies on, LODs. |
| aa | Bob for blockouts, kits and props; hero assets continue in Blender with baked maps. |
| aaa | Bob for blockouts and base meshes only. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Closed parts, pictures in the file | `forjia bob build <asset>.pipe --out <path>.glb` | exit 0, no unexplained warning |
| Game-ready | `forjia review mesh <path>.glb` | exit 0 |
| Seen | `model_preview.py` sheet, then `forjia engine capture` | opened and described; the reviewer accepts |
| Rebuilds | run the build again | the file is byte for byte the same |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Wood, brick or marble is one flat colour in the engine | Bob's patterns are computed in its renderer | Real picture files with `unwrap()` and `texture=`, `rough_tex=`, `normal_tex=`, or bake in Blender |
| `is not in the file` | Wrong picture path, or no `unwrap()`; Bob itself exits 0 | Fix the path; `unwrap()` last, after cuts and bevels |
| Only one part arrived | Plain `bob eval --out` writes the last part | `forjia bob build` writes all |
| Foliage or cloth costs far too many triangles | Every Bob surface is a solid with thickness, even `plane()` | Leaf cards and thin cloth in Blender or `model_kit.py` `leaves` |
| A loaded model lost its textures, rig or clips | `load()` reads shapes and plain materials only | Edit existing models in Blender |
| A leak where two parts meet | They touch only along an edge or a face | Overlap them, then `add()` |
| Cutter leaves a thin skin | It ends exactly on the surface | Make it pass right through |
| A script from the web behaves differently | The language changes between versions | `bob spec` of the installed version decides |

## Resources

- `scripts/glb_to_blend.py`: opens a `.glb` in Blender and saves it as `.blend`. Run at step 10.
- `references/skill-sources.md`: where the facts come from; only to check or update one.
