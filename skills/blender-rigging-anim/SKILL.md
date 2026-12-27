---
name: blender-rigging-anim
description: >
  Rigs and animates game characters and props in Blender: Rigify for humanoids, simple bone
  chains for props, weight checks, one action per clip, free or captured clips moved from another
  skeleton (retargeting), NLA tracks, root motion decisions, loop and export checks. Use when the
  user asks to rig a character, "make it walk", add idle, run or attack animations, reuse a
  Mixamo, BVH or library clip, fix "the mesh stretches" or "the animations are missing in the engine". Not for what the motion should feel like (use animation) or model
  topology (use blender-modeling or character-modeling).
---

# Blender rigging and animation

Deliver a rig whose deform bones export cleanly to the engine, weights without stray
vertices, and one named, correctly ranged clip per animation that the engine imports with the
right loop flag. The timing and acting of each clip come from `animation`; this skill makes
them real in Blender and gets them out intact.

## When to use

- Rigging a humanoid, creature or mechanical prop (doors, turrets, chests).
- Weight painting checks and fixes; "vertices stay behind", "the elbow collapses".
- Authoring or cleaning clips: idle, walk, run, jump, attack, hit, death; loops.
- Putting a ready-made clip (free library, motion capture, another character) on this character.
- Getting clips into the engine with the right names, loops and root motion.

**Not this skill:** the motion design, timing charts and game feel (`animation`), modeling the
body (`character-modeling`), engine state machines and blend trees (engine skills),
cutscene staging (`cinematics-and-camera`).

## Inputs

- `game.yaml`: `engine.name`, `game.scope`, `game.dims`, `conventions`.
- The clip list from `animation` (names, frame counts, loop or one-shot, root motion or in place).
  If missing, ask the clip-list card.
- The model `.blend` with applied transforms (`blender-modeling` step 5).
- `.forjia/decisions.json`: choices already made (including the feel from `animation`). Ask only
  the cards in Decision points that are still open.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the motion look? | Follow the feel chosen in `animation` (keeps the game consistent) / Snappy and cartoony / Grounded and realistic | *Taste.* *Always*, before step 7, when `animation` has not decided it; show one test clip when cheap |
| How detailed should the skeleton be? | Body rig, about 35 bones (lighter, enough for gameplay) / Body plus face, about 160 bones (for close-up cameras and talking) / A few bones for a prop (doors, chests, turrets) | Before step 2 |
| Which animations first? | Starter set: idle, walk, run, jump, attack, hit, death / Only 3–5 core clips (fastest, fine for a jam) | *Always*, before step 7, when `animation` gave no clip list |
| May I make movements from a sentence with a free AI model on this computer? | No: free clips and keyed ones (recommended) / Yes: realistic human moves no library has; many GB, a free Hugging Face account, declared to the store | Before step 7, only when [generated motion](references/generated-motion.md) fits |
| Reuse Unreal's ready-made animations? | Yes, match the Unreal mannequin skeleton (Epic's animations work as they are) / No, own Rigify rig (more freedom, every clip made here) | Before step 2, for Unreal humanoids |

## Workflow

1. **Prepare the mesh.** Transforms applied, character facing −Y, feet on Z = 0, origin between
   the feet: `forjia blender run skills/blender-modeling/scripts/apply_transforms.py --blend FILE.blend`.
2. **Choose the rig**: ask the skeleton card (and the Unreal card for Unreal humanoids), then use
   the table in [rigging guide](references/rigging-guide.md): Rigify Basic Human metarig for bipeds,
   Rigify animal metarigs for quadrupeds, a hand-made chain for props. For Unreal-targeted humanoids
   that will reuse Epic animations, match the UE mannequin skeleton instead (see the guide).
3. **Fit and generate.** Scale the metarig bones to the mesh joints (elbows and knees slightly
   bent forward so IK knows the bend direction), then generate. Headless:
   `bpy.ops.preferences.addon_enable(module="rigify")`, `bpy.ops.object.armature_basic_human_metarig_add()`,
   fit, then with the metarig active in object mode `bpy.ops.pose.rigify_generate()` (works in
   factory mode; no `--user-prefs` needed).
4. **Bind.** Parent the mesh with automatic weights (in Blender: select mesh, then rig,
   Ctrl+P > With Automatic Weights). Only `DEF-` bones of a Rigify rig deform.
5. **Check weights.** `forjia blender run skills/blender-rigging-anim/scripts/anim_report.py --blend FILE.blend`.
   Fix every `unweighted_vertices` problem; limit influences to 4 and normalise if warned
   (Weight Paint mode > Weights > Limit Total = 4, then Normalize All).
6. **Pose test.** Key an extreme pose (arms up, deep squat, twist) on a scratch action, render
   it with `skills/blender-modeling/scripts/contact_sheet.py`, look for collapsing joints. Delete the
   scratch action.
7. **Animate: one action per clip.** Ask the motion and first-animations cards if still open. A
   clip that already exists is moved from its skeleton with `scripts/retarget_clips.py`
   ([clips from another skeleton](references/reuse-clips.md)); key the ones no source has. Name
   actions `<Character>_<Clip>`; loops end in `_loop`. Set each action's frame range to the clip
   only. The last key of a loop is the first pose again, and it stays in the range: engines go from
   the last key to the first in no time, so without it one frame of the motion is lost.
8. **Push to NLA.** `forjia blender run skills/blender-rigging-anim/scripts/actions_to_nla.py --blend FILE.blend -- --loop Hero_Run,Hero_Idle`.
   Each action gets its own muted NLA track and a fake user, so no clip is lost or merged.
9. **Root motion decision** (table in Defaults). In-place clips keep the root bone at the
   origin; root-motion clips move the root bone, never the armature object.
10. **Export and check.** `forjia export FILE.blend --engine ENGINE` (see `blender-to-engine` for
    deform-only and clip settings), then `forjia asset check export/ENGINE/FILE.glb`: the
    envelope's `animations` count must equal the number of clips. Then `forjia blender run
    skills/blender-rigging-anim/scripts/clip_check.py --blend FILE.blend -- --loops NAMES --exported
    export/ENGINE/FILE.glb`: loops join up and the exported skin moves like the original.
11. **Engine import.** `forjia engine asset.import --file ...`; set loop and root motion per clip
    with the per-engine steps in [clip export](references/clip-export.md). Then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Authoring frame rate | 30 fps for gameplay clips; keep one rate per project | common practice; engines resample |
| Influences per vertex | 4 | glTF `JOINTS_0`/`WEIGHTS_0` hold 4 per set ([glTF 2.0 spec](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)); Unity default skin weights 4 |
| Weight sum | 1.0 ± 0.01 per vertex | glTF requires normalised weights |
| Humanoid rig | Rigify Basic Human (35 deform bones); Human (160 with face) only for close-ups | measured on Blender 5.0.1; Rigify manual |
| Deform bones on screen at once | Mobile ≤ 75 per skinned mesh, PC/console as `game.yaml` budgets say | common practice, not an engine limit; skinning cost grows with bones and vertices |
| Starter clip list (action game) | idle_loop 2–4 s, walk_loop and run_loop 1 cycle (≈ 0.8–1.2 s), jump start/loop/land, attack 0.4–0.8 s, hit 0.3–0.5 s, death 1–2 s | common practice; adjust with `animation` |
| Root motion | Player: in place (code drives movement, responsive). NPCs, attacks with lunges, climbing, cutscene moves: root motion | common practice |
| Bone names | ASCII, no spaces; left/right as `.L`/`.R` in Blender (Rigify uses them for symmetry) | Blender naming conventions |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Rigify basic human or a 3–10 bone chain; 3–5 clips; in place only; check weights with the report once. |
| indie | Full Rigify; weight report clean; clip list from `animation`; NLA clips; loops checked in engine. |
| aa | Shared skeleton across characters for retargeting; facial bones or shape keys; root motion where gameplay needs it; clip naming enforced by the report in CI. |
| aaa | Skeleton spec per character class, retargeting pipeline, mocap clean-up, additive and partial-body clips, corrective shape keys, per-platform bone and influence limits; animation review with a second reviewer. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Weights | `anim_report.py` | exit 0 (no unweighted vertices); no influence or normalisation warnings |
| Armature scale | `anim_report.py` | `scale_applied: true` for every rig |
| Clips named and kept | `anim_report.py` | every action `safe_name: true`, has a fake user or NLA track |
| Clips exported | `forjia asset check export/...glb` | `animations` equals the clip count |
| Loops join | `clip_check.py --loops ...` | no `pops`; each hitch is meant |
| Export moves the same | `clip_check.py --exported ...` | every clip `same: true` |
| Deformation | contact sheet of extreme poses | no collapsed elbows, knees, shoulders (describe the PNG) |
| In engine | `forjia engine capture` mid-clip | the character is posed, not in T-pose |

## Gotchas

- **Only one animation arrives in the engine** → the other actions had no users and were not
  saved, or the exporter wrote only the active action → `actions_to_nla.py`, then export again.
- **Unity shows clips called `Armature|Run`** → FBX takes are named object|action → rename the
  clips in the Animation import tab, or keep the armature object named after the character.
- **Character is 100× too small or lying down in Unreal/Unity** → armature object scale or
  rotation not applied → apply on the armature too, re-export with `forjia export`.
- **Extra bones (`ORG-`, `MCH-`, widgets) in the engine** → control bones exported → deform-only
  export (`blender-to-engine`).
- **Loop pops when it starts again** → the last key is not the first pose → copy the first pose to
  the end and keep it in the range; `clip_check.py --loops` names the bones.
- **Clip does not loop in Godot** → name lacks `loop`/`cycle` at the start or end → rename with
  `--loop` in `actions_to_nla.py`, or set the loop mode in the import dock.
- **Character slides or snaps back** → root motion clip played in place, or vice versa →
  match the clip to the engine setting in [clip export](references/clip-export.md).
- **Open question "what style of animation?"** → a non-expert stalls → ask the motion card with
  concrete options and a test clip, plus "Other".
- **`rigify_generate` poll fails headless** → metarig not active or not in object mode → set
  `view_layer.objects.active = metarig` and `mode_set(mode="OBJECT")` first.

## Resources

- [rigging guide](references/rigging-guide.md): read at step 2–5 (rig choice, Rigify headless,
  deform-only hierarchy, UE mannequin compatibility, props).
- [clip export](references/clip-export.md): read at steps 10–11 (glTF and FBX clip settings,
  loop and root motion per engine).
- [clips from another skeleton](references/reuse-clips.md): read at step 7 when a clip comes from a
  library, a capture or another character.
- [generated motion](references/generated-motion.md): read only after a yes to the AI card.
- `scripts/retarget_clips.py`: moves clips to this character; `--show-map` first.
- `scripts/clip_check.py`: loop seam, and the exported file against the original.
- `scripts/anim_report.py`: weights, clips, NLA; run at steps 5 and before export.
- `scripts/actions_to_nla.py`: one NLA track per action; `--loop`, `--prefix`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `facial-animation`: the expressions and mouth shapes the face rig must reach.
- Engine skills: animation state machines and retargeting in the engine.
