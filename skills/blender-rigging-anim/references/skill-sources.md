# Sources of blender-rigging-anim

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Rigify manual: https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html
- NLA editor: https://docs.blender.org/manual/en/latest/editors/nla/index.html
- glTF exporter animation modes (Actions, NLA Tracks, Scene): https://docs.blender.org/manual/en/latest/addons/import_export/scene_gltf2.html
- glTF 2.0 skins (4 joints per set, normalised weights): https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- Godot loop naming (`loop`/`cycle` prefix or suffix): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html
- Unity root motion: https://docs.unity3d.com/Manual/RootMotion.html
- Unreal root motion: https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine
- Clip length and loops: a glTF animation is as long as its last key
  (https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#animations), and three.js takes the
  duration from there and wraps by it
  (https://github.com/mrdoob/three.js/blob/dev/src/animation/AnimationClip.js, `resetDuration`).
- Moving clips between skeletons and the seam check: retarget.py, loop_check.py and
  check_export.py of https://github.com/EL4CTEO/blender-skills (MIT), rewritten; read 2026-12-27.
- Kimodo: commands, memory, access to the text model, skeleton and `.bvh` export from its README and
  `docs/source` (https://github.com/nv-tlabs/kimodo), limits and licence from the model card
  (https://huggingface.co/nvidia/Kimodo-SOMA-RP-v1.2); read 2026-12-27, not run.
- Mesh2Motion clips leave out the repeated last frame: read in `manifest.json`
  (`frame_count` / `fps` against `duration`) and measured on `human/walk` with `clip_check.py`.
- `retarget_clips.py` and `clip_check.py` were run with the bpy 5.0.1 module on Mesh2Motion, Quaternius,
  SOMA (`.bvh`), Rigify deform-only and `make_model.py` skeletons, and on Godot `.glb` and Unity
  `.fbx` exports: 2026-12-27.
- Last verified: 2026-12. Muted NLA tracks exporting as separate named glTF animations tested
  with the bpy 5.0.1 module.
