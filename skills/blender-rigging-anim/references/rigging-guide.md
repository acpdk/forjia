# Rigging guide

Contents: choosing a rig · Rigify headless · deform-only hierarchy · Unreal mannequin
compatibility · props and mechanical rigs · weight painting fixes.

## Choosing a rig

| Subject | Rig | Why |
|---|---|---|
| Biped, gameplay camera | Rigify "Basic Human" metarig (35 deform bones) | IK/FK controls for the animator, a light deform skeleton for the engine |
| Biped, close-up dialogue or cinematics | Rigify "Human" metarig (160 deform bones with the face rig) | Full face and fingers; delete face bones you will not animate |
| Biped reusing Unreal or marketplace animations | Skeleton matching the UE mannequin (bone names and hierarchy), e.g. via UE to Rigify | Retargeting is simplest when names and rest pose match |
| Unity Humanoid | Any rig with the 15 required humanoid bones (hips, spine, chest, neck, head, upper/lower arm, hand, upper/lower leg, foot per side) | Unity's Avatar maps them; Rigify `DEF-` bones map cleanly |
| Quadruped | Rigify animal metarigs (horse, cat, wolf, bird, shark samples) | Same workflow as biped |
| Prop (door, chest, turret) | 1–10 hand-placed bones, or no bones and object animation | Fewer bones, simpler export |
| Tail, rope, tentacle | Bone chain, 6–16 bones; physics in the engine if possible | Engine physics is cheaper to author |
| Face | Jaw, eyes, eyelids as bones; mouth shapes as shape keys | Engines import shape keys as blend shapes / morph targets |

## Rigify headless

```python
import bpy
bpy.ops.preferences.addon_enable(module="rigify")
bpy.ops.object.armature_basic_human_metarig_add()  # or armature_human_metarig_add (face, fingers)
metarig = bpy.context.active_object
# ... move bones in edit mode to fit the mesh (from measured joint positions)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.objects.active = metarig
metarig.select_set(True)
bpy.ops.pose.rigify_generate()                      # creates "rig" (or metarig.data.rigify_target_rig)
```

`armature_human_metarig_add` and `rigify_generate` are Rigify operators; they exist only after
the add-on is enabled. Other metarigs: `armature_basic_quadruped_metarig_add`,
`armature_horse_metarig_add`, `armature_cat_metarig_add`, `armature_wolf_metarig_add`,
`armature_bird_metarig_add`, `armature_shark_metarig_add`. Bone counts above were measured on
the bpy 5.0.1 module in factory settings (Rigify enabled from Python, no user preferences). Fitting bones automatically from a mesh is unreliable; when a person is
available, fitting is the one step worth doing by hand:

1. Open the file, select the metarig, Tab into Edit Mode. Check: bones show as editable octahedra.
2. Move each joint (shoulder, elbow, wrist, hip, knee, ankle, neck, head) into the centre of the
   mesh volume, seen from front and side. Check: no joint sticks out of the mesh.
3. Bend elbows and knees slightly forward. Check: from the side, knees point forward.
4. Tab out, Armature properties > Rigify > Generate Rig. Check: a new object named `rig` appears.
5. Save. Then the agent reruns `anim_report.py`.

## Deform-only hierarchy

Rigify parents `DEF-` bones under `ORG-` and `MCH-` bones. Engines need a deform hierarchy
alone. Exporters can drop non-deform bones:

- glTF: `export_def_bones=True` ("Deformation Bones Only"). A deform bone
  whose parents are all control bones becomes a root of its own: with Rigify Basic Human the
  spine, each arm and each leg come out as separate pieces (seen with bpy 5.0.1). The skin still
  moves well, but an engine that wants one root needs them parented to the spine first.
- FBX: `use_armature_deform_only=True` ("Only Deform Bones"), `add_leaf_bones=False`.

`forjia export` does not set these flags. For Rigify rigs, export with a script that does, or
use the preset in `skills/blender-to-engine/assets/export-presets.json` (`rigged` entries). Check
in the engine that the skeleton has a single root and the expected bone count.

## Unreal mannequin compatibility

To reuse Epic's animations, the skeleton must be retargetable. Options:

1. Rig with Rigify, export deform-only, and use Unreal's IK Retargeter to map to the mannequin
   (works across different bone names; needs a matching rest pose, ideally A-pose for UE5).
2. Use UE to Rigify (EpicGamesExt BlenderTools) to drive a mannequin-named skeleton with
   Rigify controls. Its published releases were tested with Blender 3.x; check it loads in the
   user's Blender before relying on it.

Unreal expects the skeleton's root bone at the origin; name it `root` for root motion.

## Props and mechanical rigs

- One bone per rigid moving part; parent parts with Ctrl+P > Bone (rigid, no weights) or 100 %
  weight to one bone.
- Keep the pivot of each moving part on its bone head (hinges, turret yaw and pitch).
- Object animation without bones exports to glTF as node animation; for FBX into Unity and
  Unreal a skeletal setup is more predictable for multiple moving parts.

## Weight painting fixes

| Symptom | Fix |
|---|---|
| Vertices stay behind | Assign them: Weight Paint mode, select bone, paint, or Edit Mode > assign to the nearest `DEF-` group at 1.0 |
| Elbow or knee collapses | Add an edge loop on each side of the joint (topology), smooth weights across 2–3 loops |
| Shoulder pinches when arm is raised | Smooth weights between upper arm and chest; consider a twist bone (`DEF-upper_arm.L.001` in Rigify) |
| More than 4 influences | Weights > Limit Total (limit 4), then Normalize All |
| Weights do not sum to 1 | Weights > Normalize All (lock the bones you trust first) |
| Mirror side wrong | Use symmetric `.L`/`.R` names; Weights > Mirror with topology mirror |
