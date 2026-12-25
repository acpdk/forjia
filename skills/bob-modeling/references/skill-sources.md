# Sources of bob-modeling

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Bob, MIT licence, project page and documentation: https://github.com/bndrwe/bob
- FBX export and what each program reads: https://github.com/bndrwe/bob/blob/main/docs/FBX.md
- Pinned programs and their checksums: `SHA256SUMS` and `SHA256SUMS-fbx` of
  https://github.com/bndrwe/bob/releases/tag/v1.3
- Tried by hand with Bob 1.3 on Linux x64, Blender's bpy 5.3.1 module and Godot 4.7.1: a prop with
  cuts and bolt holes, a tree and a rigged character, each made with Bob, Blender and
  `model_kit.py`. Facts taken from it: patterns are not exported, pictures are with `unwrap()`,
  a missing picture is not an error, `load()` drops UVs and pictures, every surface is a solid, and
  `.glb` and `.fbx` with skin and clips import in Godot.
- Not tried: Windows and macOS programs (Bob calls them experimental), Unity, Unreal and O3DE.
- Last verified: 2026-12.
