# Clip export and engine import

Contents: exporter settings · per-engine import · loops · root motion · checks.

## Exporter settings for rigged assets

| Setting | glTF (Godot, O3DE, web) | FBX (Unity, Unreal) |
|---|---|---|
| Clips | `export_animation_mode="ACTIONS"` (each action) or `"NLA_TRACKS"` (each NLA track) | `bake_anim_use_all_actions=True` or `bake_anim_use_nla_strips=True` |
| Deform bones only | `export_def_bones=True` | `use_armature_deform_only=True` |
| Leaf bones | n/a | `add_leaf_bones=False` |
| Shape keys | `export_morph=True` (default) | exported by default |
| Sampling | `export_frame_step=1`; enable "Always Sample Animations" for constraints-driven rigs (Rigify) | `bake_anim=True`, `bake_anim_step=1.0` |

Rigify controls drive `DEF-` bones through constraints; both exporters sample the evaluated
pose, so constraints are baked into the clip. Check that the clip plays in the engine, not only
in Blender.

`forjia export` writes glTF with `export_animations=True` (default mode, each action) and FBX
with the default animation bake. Use the `rigged` presets in
`skills/blender-to-engine/assets/export-presets.json` when the rig has non-deform bones.

## Godot

1. Import the `.glb`. Each glTF animation becomes an Animation in the scene's AnimationPlayer.
2. Loops: names starting or ending with `loop` or `cycle` import with the loop flag; otherwise
   set Loop Mode per animation in the Advanced Import Settings dialog.
3. Root motion: AnimationTree `root_motion_track` = the root bone path; read the motion with
   `get_root_motion_position()` in the character script.
4. Check: `forjia engine capture` with the scene playing the clip mid-way.

## Unity

1. Import the `.fbx`. Rig tab: Animation Type = Humanoid for bipeds (Avatar from this model),
   Generic for everything else.
2. Animation tab: each take appears as a clip; rename `Armature|Hero_Run_loop` to `Hero_Run`.
   Tick Loop Time for loops; Loop Pose if the first and last poses match.
3. Root motion: Animator component Apply Root Motion; per clip, Root Transform Rotation / Position
   (Y) / Position (XZ) "Bake Into Pose" for in-place behaviour on that axis.
4. Check: clip preview in the Inspector shows the character moving, not a T-pose.

## Unreal

1. Import the `.fbx` as Skeletal Mesh with Import Animations on; pick an existing Skeleton when
   adding clips to a character that already exists.
2. Each take becomes an Animation Sequence named `<file>_<take>`; rename if needed.
3. Loops are decided where the clip is played (Sequence Player Loop Animation), not on import.
4. Root motion: open the Animation Sequence, enable Enable Root Motion; the root bone must be
   the skeleton's top bone and animated, not the armature object.
5. Check: Persona preview plays the clip; the import log shows no "bone not found" warnings.

## Loops

- The last key repeats the first pose (copy the keys) and stays in the exported range. A clip is as
  long as its last key, and the engine goes on from the first: two equal poses with no time between
  are not seen, a missing one is a jump of one frame.
- `clip_check.py --loops NAMES` finds bones that jump or change speed there.
- Cyclic F-curve modifiers in Blender do not export; bake the cycle into keys.
- Name loops `<Char>_<Clip>_loop`; Godot reads the suffix, others ignore it harmlessly.

## Root motion

| Clip | Default |
|---|---|
| Player locomotion (walk, run, strafe) | In place; code moves the capsule |
| Player attacks with lunges, rolls, climbs, vaults | Root motion, so feet do not slide |
| NPC locomotion | Either; root motion if the clip timing must match distance exactly |
| Cutscene performance | Root motion, or animate the object in the sequencer |

Root motion needs the root bone (not the armature object) to carry the movement. Animate the
armature object only for things that are not characters.

## Checks after export

- `forjia asset check export/godot/hero.glb`: `animations` equals the number of clips, `skins` ≥ 1.
- glTF clip names: open the `.gltf` (or `forjia asset check` data) and compare to the action names.
- `clip_check.py --exported FILE`: same clips, same length, and the skin within 0.5 % of the
  character's height at sampled frames.
- In engine: `forjia engine logs --since 10m` has no skeleton or bone warnings.
