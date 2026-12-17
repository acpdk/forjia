---
name: blender-modeling
description: >
  Builds and fixes game-ready 3D models in Blender, headless first: bpy scripts that use the data
  API, idempotent rebuilds, Geometry Nodes variation, applied transforms, origin at the base,
  clean quads, LODs and a rendered contact sheet as proof. Use when the user asks to model a
  prop, building, weapon, rock or kit piece, "make it low poly", "add LODs", or when Blender
  scripts fail with "context is incorrect". Not for rigging or animation (use
  blender-rigging-anim), UVs and baking (use blender-uv-bake) or engine export (use
  blender-to-engine).
---

# Blender modeling

Deliver a mesh that drops into any engine at the right size, facing the right way, with sane
topology, LODs and a preview image that proves it looks as intended. Work headless through
`forjia blender run` with scripts that can be rerun safely; open the Blender UI or an MCP bridge
only when a person needs to see or sculpt interactively.

## When to use

- Modeling props, architecture, modular kits, weapons, vehicles, rocks and foliage cards.
- Turning a concept or blockout into a game mesh; making procedural variations (Geometry Nodes).
- Fixing scale, rotation, origin, n-gons, shading or triangle count before export.
- Making LOD0..LOD3 and a preview sheet for review.

**Not this skill:** characters' design and proportions (`character-modeling`), skeletons and
clips (`blender-rigging-anim`), UV layout and baking (`blender-uv-bake`), materials
(`materials-procedural`, `texture-painting`), engine export presets (`blender-to-engine`).

## Inputs

- `game.yaml`: `game.art_style`, `game.scope`, `conventions.units` and `up_axis`, `budgets`
  (`triangles_*`), `engine.name`, `tools.modeling.access` (cli and/or mcp).
- The asset entry in the asset plan (`asset-production-plan`): name, real-world size, use
  (hero, background, kit piece), camera distance.
- Reference images or a concept if they exist.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open; decide everything technical.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What shape style should the models have? | Follow the game's art style and references (keeps the set consistent) / Rounded and toy-like / Sharp and realistic | *Always*, before step 3, when no reference or concept exists; show a quick blockout of each |
| How detailed should this model be? | Background prop, 100–2k triangles (cheap, many on screen) / Hero prop, 2k–10k triangles (seen up close) | Before step 2, when `game.yaml` budgets do not settle it |
| How many variations do you want? | A few seeded variations from one setup (rocks, trees, fences; varied at little cost) / One hand-shaped model / Many variations for a large world (more review time) | Before step 4, for rocks, trees, fences or debris |
| Should it have cheaper far-away versions? | Yes, LODs for anything seen far away (faster game) / No, one version (fine for a small scene or a jam) | Before step 7 |

## Workflow

1. **Check the tool.** `forjia env detect` lists Blender and its version. Exit 3 from any
   command means Blender is missing: hand to `tool-setup`.
2. **Pick the size and budget.** Ask the detail card if the budget is not set. Use real-world metres
   (a door is 2.1 m, a crate 0.6–1 m) and the triangle budget from the table in Defaults or
   `game.yaml`. Write both in the asset plan.
3. **Write one generator script per asset** (shape style from its card) in the game repo
   (`art/source/<asset>/build_<asset>.py`), following [bpy patterns](references/bpy-patterns.md):
   data API, objects reused or deleted by name, one `FORJIA_RESULT` line at the end. Run it:
   `forjia blender run art/source/crate/build_crate.py --blend art/source/crate/crate.blend`.
   The script owns the mesh: edit the script and rerun, never patch the result by hand.
4. **Variation with Geometry Nodes.** For rocks, trees, fences, debris, ask the variations card:
   build one node group, expose seed and size inputs, create N objects that share it with different
   seeds. Apply (realise) before export: exporters write the evaluated mesh, but engines cannot run
   nodes.
5. **Fix transforms and origin.**
   `forjia blender run skills/blender-modeling/scripts/apply_transforms.py --blend FILE.blend`
   applies rotation and scale with the data API, puts the origin at the base centre and sets
   metric units ×1.0. Pass `-- --origin center` for things that spin around their middle
   (wheels, coins); for doors and lids pass `-- --origin keep` and set the hinge in the script.
6. **Clean topology.** Quads where the mesh deforms or will be subdivided; triangles are fine on
   rigid props. No n-gons on export, no non-manifold edges on closed objects, merged doubles,
   normals consistent. `forjia review mesh FILE.blend` lists every problem.
7. **LODs.** Per the far-away card: `forjia blender run skills/blender-modeling/scripts/create_lod.py --blend FILE.blend -- --style unity`
   (or `unreal`, `godot`). Ratios 0.5, 0.25, 0.125 by default. Check silhouettes of LOD2+ in the
   sheet; if the outline breaks, raise the ratio or hand-model that LOD.
8. **Preview.** `forjia blender run skills/blender-modeling/scripts/contact_sheet.py --blend FILE.blend -- --out art/review/crate_sheet.png`.
   Open the PNG and describe it in one sentence. `data.problems` lists meshes without a
   material, missing image files and objects hidden from render.
9. **Interactive pass only if needed.** Sculpting, artistic tweaks, or the user wants to watch:
   use an MCP bridge, see [interactive and MCP](references/mcp-interactive.md). Save, then rerun
   steps 5–8 headless so the result is reproducible.
10. **Hand off.** UVs and bakes → `blender-uv-bake`; export → `blender-to-engine`; then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Units | Metric, unit scale 1.0, 1 unit = 1 m | Blender scene units; glTF uses metres ([glTF 2.0 spec](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)) |
| Up / forward in Blender | +Z up, model faces −Y (front view) | Blender convention; exporters convert axes |
| Origin | Base centre for props and characters; hinge point for doors, lids | common practice |
| Rotation and scale | Applied (rotation 0, scale 1) before export | engines read object scale as a transform; non-uniform scale breaks collision |
| Hero prop (third person, indie) | 2k–10k triangles | common practice; set the real figure in `game.yaml` budgets |
| Background prop | 100–2k triangles | common practice |
| Modular kit grid | 1 m, 2 m or 4 m snap; pivots on grid corners | common practice |
| LOD ratios | LOD1 50 %, LOD2 25 %, LOD3 12.5 % of LOD0 triangles | common practice |
| Bevel on hard edges | 1–2 segments or weighted normals instead of more geometry | common practice |
| Smoothing | Auto smooth / "Smooth by Angle" 30° | Blender default angle |
| Preview | Workbench, 512 px per view, 4 views | this skill's `contact_sheet.py` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Primitives and kitbash; one generator script per kit; skip LODs; sheet for the hero only. |
| indie | Every asset scripted or saved with its script; applied transforms; LODs for anything seen far away; sheet per asset. |
| aa | Modular kits with a documented grid; LODs and collision for every placed mesh; triangle budgets in `game.yaml` enforced by `forjia review mesh --budget`. |
| aaa | Asset specs per class (hero, mid, background) with texel density, LOD distances and budgets; batch generation in CI; a second reviewer signs off each sheet. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Topology and scale | `forjia review mesh FILE.blend [--budget KEY]` | exit 0: no n-gons, non-manifold edges, unapplied scale; within budget |
| Transforms idempotent | rerun `apply_transforms.py` | `applied` and `origin_moved` are empty |
| LODs reduce cost | `create_lod.py` output | each level has fewer triangles than the previous |
| Looks right | `contact_sheet.py` PNG | opened and described; `data.problems` empty |
| Exported file valid | `forjia asset check export/...glb --strict` (after `blender-to-engine`) | exit 0 |

## Gotchas

- **`RuntimeError: Operator bpy.ops.* poll() failed, context is incorrect`** → operators need an
  active object, a mode or a 3D view that headless Blender does not have → use the data API
  (`bpy.data`, `mesh.transform`, `bmesh`); if an operator is unavoidable, set the active object
  and mode first or use `bpy.context.temp_override(...)`.
- **Second run duplicates everything (`Cube.001`)** → the script always creates → look up by
  name and reuse or delete first; see [bpy patterns](references/bpy-patterns.md).
- **Mesh is 100× too big or tiny in the engine** → unit scale not 1.0 or scale not applied →
  `apply_transforms.py`; never fix size in the engine.
- **Object lies on its back in Unity** → Blender Z-up vs Unity Y-up axis conversion not baked →
  export with `forjia export --engine unity`, which bakes the space transform.
- **Black or faceted shading** → flipped normals or no smoothing → recalculate outside, Smooth by
  Angle; check the sheet.
- **Geometry Nodes result missing in the engine** → exported an unrealised instance set or a
  modifier the exporter skipped → realise instances; `forjia export` applies modifiers.
- **Decimated LOD has holes** → collapse on thin or open parts → raise the ratio, or use
  `Planar`/`Un-Subdivide` decimation or a hand-made LOD for that level.
- **Open question "what should it look like?"** → a non-expert stalls → ask a card with concrete
  shape styles and a quick blockout, plus "Other".
- **Contact sheet is grey** → Workbench shows texture colour only with image textures linked to
  Base Color → check material links; for lit materials render in the engine (`forjia engine capture`).

## Explain to the user

"I built the model with a script, so we can change it and rebuild in seconds. It is at real
size, stands on the ground, and has cheaper versions for when it is far away. Here is a preview
from four sides; tell me if the shape or proportions should change."

## Resources

- [bpy patterns](references/bpy-patterns.md): read before writing any generator script
  (data API vs operators, idempotency, Geometry Nodes from Python, result line).
- [interactive and MCP](references/mcp-interactive.md): read when the user wants to watch or
  sculpt, or `tools.modeling.access` lists `mcp`.
- `scripts/apply_transforms.py`: step 5; bpy, runs through `forjia blender run`.
- `scripts/create_lod.py`: step 7; `--ratios`, `--style unity|unreal|godot`.
- `scripts/contact_sheet.py`: step 8; `--out`, `--size`, `--shading`.
- `assets/generator-template.py`: copy as the start of every generator script.

## Related skills

- `character-modeling`: proportions, silhouettes and topology for characters.
- `blender-rigging-anim`: armatures, weights and clips.
- `blender-uv-bake`: UVs, texel density, high-to-low bakes.
- `materials-procedural`, `texture-painting`: surfaces.
- `blender-to-engine`: export presets, collision and LOD naming per engine.
- `asset-conventions`: file names and folders.
- `verify`: the end-of-task loop.
- `decision-cards`: how every question here is asked.

## Sources

- Blender Python API, data access and operators (context, `temp_override`): https://docs.blender.org/api/current/info_gotcha.html
- Blender command line (`--background`, `--python`, `--python-exit-code`): https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html
- Decimate modifier: https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/decimate.html
- Geometry Nodes: https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/index.html
- glTF 2.0 units (metres) and +Y up: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- blender-mcp: https://github.com/ahujasid/blender-mcp; Blender Lab MCP server (needs Blender 5.1+): https://www.blender.org/?p=96198
- Last verified: 2026-12. Scripts tested with the bpy 5.0.1 module.
