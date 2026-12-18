# Voxel and retro 3D

How each stage of the pipeline changes for voxel and late-1990s retro 3D. Budgets and capture
checks are in `assets/profiles.json`.

## Voxel

| Stage | What to do |
|---|---|
| Modelling | One voxel size for the whole game; characters and props built on the same grid (MagicaVoxel or a script), exported as meshes. Characters as rigid parts per limb. |
| World | Chunks of 16 or 32 voxels a side, meshed with greedy meshing and culled hidden faces; rebuild only the chunk that changed (`procedural-gen`, `performance-optimization`). |
| Textures | A palette of 32 to 64 colours; per-voxel colour or a tiny atlas with nearest filtering. |
| Shaders | Per-vertex ambient occlusion in voxel corners: it gives the look its depth. Optional slight per-face tint by normal (top lighter, sides darker). |
| Lighting | A directional sun plus sky ambient; flood-fill light levels for torches when the world is editable. |
| Animation | Rigid limb rotation, squash by swapping models; no skinned deformation, which breaks the grid. |
| UI | Square, chunky, pixel or blocky type. |
| Post | FXAA or MSAA, distance fog; avoid heavy bloom that blurs the cube edges. |
| Review | Value spread; a capture showing AO in corners; frame time while chunks rebuild. |

## Retro 3D (late-1990s lo-fi)

| Stage | What to do |
|---|---|
| Modelling | Very low triangle counts with hard angles; detail lives in the small textures. |
| Textures | 64 to 256 px, nearest filtering, no mipmaps or with a coarse bias; a reduced colour depth applied in the shader. |
| Shaders | Vertex positions snapped to a coarse screen grid (the wobble), optional affine texture warping, ordered (Bayer) dithering before the colour reduction, per-vertex lighting. Godot: shading mode per-vertex in the material and a custom vertex shader. |
| Resolution | Render to 320x240 or 640x480 (or a short side of 240 on phones) and scale up with nearest filtering. |
| Lighting | Per-vertex, few lights, strong distance fog that also hides the short draw distance. |
| Animation | Low keyframe counts, linear interpolation or stepped keys; vertex animation for simple loops. |
| UI | Bitmap fonts and boxy panels at the internal resolution. |
| Post | None of the modern stack: no TAA, no SSAO, no bloom; a CRT filter only as an option. |
| Accessibility | Offer an option to turn off the wobble and warping: they cause discomfort for some players (`accessibility`). |
| Review | Captures at the internal resolution; value spread; the wobble option tested. |
