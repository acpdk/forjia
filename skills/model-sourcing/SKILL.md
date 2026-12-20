---
name: model-sourcing
description: >
  Gives every character, creature and key object of a 3D game a real model, never an engine
  capsule, cube or sphere: a model map (docs/model-map.json), one fixed source order (CC0 bank,
  Blender generator script, make_model.py with no tools, primitive only as a placeholder), a
  generator that writes rigged, animated low-poly characters and shaped props as .glb with
  nothing installed, and a checker that fails the build while a primitive stands in. Use for
  "the game uses boxes and capsules", "real models", "3D characters", placeholders or a 3D
  one-shot run. Not for modelling craft in Blender (use blender-modeling or character-modeling)
  or engine import (use blender-to-engine).
---

# Model sourcing

Every thing the player looks at in a 3D game is a model made for it or picked for it, never the
engine's default shape. This skill decides where each model comes from, in one order that works
with any agent, any host and no installed tools, records it in `docs/model-map.json`, and proves
with a script that the game shows those models: the map is complete, every model is a real mesh
(rigged and animated for anything alive), and no scene or script still builds a character or a
key object from an engine primitive.

## When to use

- A 3D or 2.5D game needs its player, characters, creatures and key objects (pickups, doors,
  levers, weapons, vehicles, landmarks) as models.
- A build shows capsules, cubes, spheres or cylinders where a character or an object should be.
- A one-shot run reaches the `model-map`, `characters`, `environment-art`, `integration` or
  `final-review` task of a 3D plan.

**Not this skill:** how to model well in Blender (`blender-modeling`, `character-modeling`),
rigs and clips in Blender (`blender-rigging-anim`), finding textures and sounds (`free-assets`),
import presets and collision (`blender-to-engine`), 2D sprites (`art-2d`).

## Inputs

- `docs/asset-list.md` or `docs/assets.csv` (`asset-production-plan`): what the game needs.
- `docs/style-bible.md` (`game-soul`): Palette and the art Cohesion rows; `docs/art-direction.md`.
- `.forjia/brief.json` `allowed` (`install_tools`, `network`) and `forjia env detect`: whether a
  bank can be reached and whether Blender is there.
- `.forjia/decisions.json`. Decide yourself: file layout, generator options, triangle counts
  inside the budgets.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option
the brief or the pillars imply, else the recommended one, and record it with `"auto": true`. The
look is judged by a fresh reviewer and the soul guardian from captures, not by the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Where may the characters come from? | A CC0 base reworked to the bible when one fits (fastest; recoloured and reshaped so it is not a stock look) / Made for this game (Blender script or make_model.py, much more work) | Before step 2, when the kickoff did not settle it (`free-assets` card); made for the game when the person asked for it |
| How stylised are the characters? | Chunky low-poly with a big head (reads at game distance, cheap) / Realistic proportions (needs Blender and more review) | Before step 3, when the art direction does not say |

## Workflow

1. **List what must be real.** Write `docs/model-map.json` (format in the script's help and
   [the map format](assets/model-map-format.md)): the player first, then every character,
   creature and key object of the asset list. Scenery that is plainly architecture (walls,
   floors) may stay simple shapes; list such files in `allowed_primitives` with the bible rule
   that allows it.
2. **Take each model from the first source that works**, and record in `tried` why the earlier
   ones did not:
   1. **CC0 bank** (`cc0`): `python <skills>/free-assets/scripts/fetch_free_assets.py search
      polyhaven "<thing>" --type models`, then `get polyhaven <id> --res 1k --out art-source/free`
      (props, nature, furniture; models come as glTF), and `search registry "<thing>"` (CC0 GLB
      props and scenery). Kenney and Quaternius packs (characters, animals, kits) by their
      direct downloads when the network allows them (`free-assets`, sources reference). A CC0
      character with no clips gets CC0 clips from the Mesh2Motion library, retargeted in Blender
      (`blender-rigging-anim`) or made by `make_model.py` when Blender is missing.
      Rework it to the palette (`free-assets` step 5). Characters too, unless the card or the
      person asked for them made for the game.
   2. **Blender script** (`blender`): one generator per asset (`blender-modeling` step 4;
      characters with `character-modeling` and `blender-rigging-anim`), run with
      `forjia blender run`, exported with `forjia export`.
   3. **No tools** (`generated`): `python scripts/make_model.py humanoid|quadruped|barrel|
      lantern|bottle|mushroom|tree|rock --out <path>.glb --bible docs/style-bible.md` with
      `--height`, `--build`, `--head`, `--top` and `--seed` set from the character sheet. It
      writes a rigged character with idle, walk and run, or a shaped prop, in the bible's
      palette, with nothing installed. A missing Blender or network is never a reason to keep a
      primitive.
   4. **Primitive** (`primitive`): only in the prototype, with `"placeholder": true`, and only
      until step 2 gives the real model. No task that delivers art is done while one remains.
3. **Shape it to the game.** Characters follow `character-design` (silhouette, proportions);
   every model uses only the bible's palette and passes `forjia review mesh` and
   `forjia review palette` on its capture.
4. **Put it in the game.** The scene or code that showed the placeholder loads the model
   instead (Godot: instance the imported `.glb`; three.js: `GLTFLoader`; Unity and Unreal: the
   imported asset), plays its `idle` and `walk` clips, and keeps its collision shape (a capsule
   *collider* is fine; only the visible mesh must be the model).
5. **Check.** `python scripts/check_model_map.py plan docs/model-map.json`, then `files
   docs/model-map.json --final`, then `scenes docs/model-map.json --root .`; capture each model
   in the engine (`forjia engine capture`).

## Defaults

| Item | Default | Source |
|---|---|---|
| Source order | CC0 bank, Blender script, make_model.py, primitive placeholder | ForjIA rule: reuse a free model before making one, unless the person asks for it made |
| Model format | `.glb` (glTF 2.0), Y up, metres, front +Z, origin at the feet | Khronos glTF 2.0 specification |
| Fewest triangles | player and characters 200, creatures 150, objects 12 | common practice |
| Shape tolerance | 4 % of the extent, before a mesh counts as a box, sphere, cylinder, capsule or cone | common practice |
| Characters | rig and at least one clip; make_model.py gives idle, walk and run | common practice |
| Generated colours | the bible's `## Palette`, in the order main, accent, skin, dark, hair, light | ForjIA convention |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | A CC0 base for every model that has one; make_model.py for the rest. |
| indie | CC0 bases for props and for characters that fit the bible; Blender scripts, else make_model.py, for what has no base or the person wants made. |
| aa | Every character from Blender (`character-modeling`); make_model.py only as a stand-in that a later task replaces. |
| aaa | Every hero model original; CC0 only for background props; the checker in CI on every asset change. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Map complete | `python scripts/check_model_map.py plan docs/model-map.json --final` | exit 0: a player, every source with what it needs, no primitive |
| Real models | `python scripts/check_model_map.py files docs/model-map.json --root . --final` | exit 0: every file there, enough triangles, not only primitive shapes, characters rigged and animated |
| Used in the game | `python scripts/check_model_map.py scenes docs/model-map.json --root .` | exit 0: no engine primitive outside `allowed_primitives`, every model referenced |
| Game-ready | `forjia review mesh <model>.glb` | exit 0 |
| Seen in the game | `forjia engine capture` of each model | the reviewer and the guardian accept |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| The finished game shows capsules and cubes | The prototype's greybox was never replaced; nothing checked it | The map lists every model; `scenes` fails while a primitive stands in |
| A worker reports "Blender missing, kept placeholders" | Primitive treated as the fallback | The fallback is `make_model.py`, which needs nothing |
| A character is a capsule body with a sphere head | Built from engine shapes in code | `files` fails a model made only of primitive shapes; use a real mesh |
| The model exists but the game shows the old shape | The scene still builds the primitive | `scenes` lists the line; load the `.glb` there |
| A CC0 character looks like a stock demo | Taken as it was downloaded | Recolour to the palette and change the proportions, or generate one from the sheet |
| The character slides without moving its legs | Model loaded without its clips | Play `walk` while moving and `idle` while still |
| Walls fail `scenes` | Architecture made of boxes on purpose | List the file in `allowed_primitives` with the bible's rule |

## Explain to the user

"Every character and important object in your game is a real 3D model, not the engine's default
boxes and capsules. I took each one from a free CC0 library when one fitted, made it with a
Blender script, or built it with ForjIA's own generator when no tool was available, and a check
refuses the build while any placeholder shape is still on screen."

## Resources

- `scripts/check_model_map.py`: `plan`, `files` and `scenes`; `--help` for the map format.
  Run at step 5 and in the review tasks.
- `scripts/make_model.py`: rigged characters and shaped props as `.glb` with the standard library
  only; `--list` shows kinds and options. Run at step 2.3.
- [model map format](assets/model-map-format.md): every field with an example. Read at step 1.

## Related skills

- `free-assets`: searching and downloading CC0 models, and the ledger.
- `blender-modeling`, `character-modeling`, `blender-rigging-anim`: models from Blender scripts.
- `blender-to-engine`: export, import and collision.
- `character-design`: the silhouette and proportions the model follows.
- `game-soul`: the palette and shapes every model keeps.
- `game-orchestrator`: the `model-map` task and the checks in the art and review tasks.

## Sources

- Khronos glTF 2.0 specification (skins, inverse bind matrices, animations, Y up, metres, +Z
  front): https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- Godot `PrimitiveMesh` classes (BoxMesh, CapsuleMesh, SphereMesh, CylinderMesh, PrismMesh,
  TorusMesh): https://docs.godotengine.org/en/stable/classes/class_primitivemesh.html
- three.js geometries (BoxGeometry, CapsuleGeometry, SphereGeometry, ...):
  https://threejs.org/docs/#api/en/geometries/BoxGeometry
- Unity `GameObject.CreatePrimitive`:
  https://docs.unity3d.com/ScriptReference/GameObject.CreatePrimitive.html
- Last verified: 2026-12-19 (documentation only; make_model.py output checked by importing it
  into Blender 5.3 and with `forjia review mesh`).
