# ArmorPaint guided steps

ArmorPaint has no documented command line or batch export, so a person performs these steps.
Give them one at a time and wait for the check. Menu labels follow the ArmorPaint manual; if a
label on screen differs in the user's version, ask the user to read the nearest label aloud and
adapt.

## Setup (once)

1. Install ArmorPaint 1.0: buy the prebuilt binary from armorpaint.org, or build from source
   (zlib licence) following the repository README. Check: the app starts and shows a default
   cube.
2. Open Preferences and set the default texture resolution to the asset plan value (2048 for
   heroes). Check: the setting shows 2048.

## Import

1. File > Import Mesh, choose `art/paint/<asset>.glb`. Check: the model appears; rotate the view
   and confirm it is not a cube anymore.
2. Import the bakes: drag `<asset>_normal.png` and `<asset>_ao.png` into the Textures panel (or
   File > Import Textures). Check: both thumbnails appear in the Textures panel.
3. If ArmorPaint offers to bake its own maps (curvature, AO), bake curvature at the project
   resolution. Check: a curvature texture appears; edges look light, cavities dark.

## Layers

Work from broad to specific. One layer per idea, named for what it does.

1. **Base**: a fill layer with the base material (e.g. painted steel: base colour, metallic 1
   under the paint, roughness 0.4). Check: the whole model shows the base material.
2. **Per-part materials**: new fill layers masked by face or UV island selection (wood handle,
   leather grip). Check: each part shows its material and nothing else changed.
3. **Edge wear**: fill layer with the bare material (metal, metallic 1, roughness 0.3), mask from
   the curvature map, levels tightened so only edges show. Check: thin bright edges, 1–5 cm at
   the character's scale.
4. **Dirt**: fill layer with a dark, rough material, mask from AO (cavities) plus a noise.
   Check: crevices darker; flat areas mostly clean.
5. **Decals and unique detail**: paint layers with brushes or decals (logos, numbers, scratches).
   Check: each decal is where the reference shows it, not mirrored by accident.
6. **Neural nodes** (optional, only with ≥ 6 GB VRAM): use them for variation, then review the
   result like any other layer. Check: the result follows the style guide.

Save the project (`.arm`) to `art/source/<asset>/<asset>.arm` after each group of steps.
Check: the file exists and its size changes after saving.

## Export

1. Open the export textures dialog (File > Export Textures).
2. Choose the preset: generic PBR (separate maps) for Godot and glTF; Unreal preset (ORM packed)
   for Unreal; Unity preset for Unity. Check: the preset name matches the engine in `game.yaml`.
3. Set format PNG, 8-bit, resolution as the asset plan. Check: the dialog shows PNG and the size.
4. Set the destination `art/textures/<asset>/` and the file prefix `<asset>`. Check: the path is
   inside the game repository.
5. Export. Check: the folder lists one PNG per map with the prefix.
6. Tell the agent; it runs `map_set_check.py` and reports problems in plain words.

## Custom presets

ArmorPaint supports custom JSON export presets with channel swizzles (which channel of which map
goes into each output channel). Use one when the engine needs a layout the built-in presets do
not cover, e.g. Unity HDRP mask map (R metallic, G AO, B detail mask, A smoothness). Save the
preset with the project so every asset exports the same way. Otherwise pack afterwards with
`textures-to-engine`.

## Live link

ArmorPaint 1.0 lists live-link integrations for Blender, Unity and Unreal. Use them only for
previewing; the exported PNG set in the repository stays the source of truth for the build.
