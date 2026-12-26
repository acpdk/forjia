# Layered pictures on bones (Rigby2D)

Contents: when to use it, install, the picture, commands, check the result, play it in the engine,
limits.

[Rigby2D](https://github.com/jaisurya-dev-art/rigby2d) rigs a drawn character from its layers and
animates it with bones, bending meshes, IK and physics, by command and with no window. The program is
MIT or Apache-2.0, at the user's choice; its demo characters have their own licence, so never ship
them. It is a young project in public beta (0.6.2 on 2026-12-24): pin the version and keep the layers.

## When to use it

| The character is | Use |
|---|---|
| Pixel art, or a drawing that changes shape in every frame | Frames: `sprite_kit.py` or `pixel_sprite.py`. Bones rotate pixels and break the grid |
| Made of simple shapes written as a spec | `sprite_kit.py`: one tool, no runtime in the game |
| Painted or vector art at high resolution, with many clips, clothes that change or blends between clips | Rigby2D: one set of images for every clip, and movement at the screen's frame rate |
| A door, a sign, a machine part | The engine's own nodes and tween |

Many frames of a big character fill video memory; bones keep one atlas. The price is a runtime in the
game and a look of cut paper when the drawing never changes. Swap drawings for hands, mouths and strong
poses, and redraw the pose that the bones cannot reach.

## Install

Needs Git and Node.js 20 or newer. The npm package called `rigby` is another program: clone the
repository. Ask before installing, as with any tool (`allowed.install_tools`).

```text
git clone --depth 1 --branch v0.6.2 https://github.com/jaisurya-dev-art/rigby2d <tools>/rigby2d
cd <tools>/rigby2d && npm install
npx rigby --help
```

Without Node, the file `rigby_file.py` among the scripts of its `rigby2d` skill packs, unpacks and
checks the project files; it does not rig.

## The picture

One flat picture cannot be rigged: the parts behind others do not exist. Write or paint the character
in layers from the start (an SVG with one `id` per part exports each one as PNG; see the Inkscape
commands in the tools reference).

- One transparent PNG per part that moves, all with the same canvas size, each part in its place.
  The character stands on the bottom edge, centred.
- Parts overlap at the joints with round ends: the upper arm goes on under the shoulder and the
  forearm under the elbow. Without that, a gap opens when the joint bends.
- Hidden parts are drawn whole: the body behind the arm, the eye behind the lid.
- Names say part and side: `upperarm_l`, `forearm_l`, `hand_l`, `thigh_r`, `shin_r`, `foot_r`,
  `torso`, `head`. Left and right are the character's own, so in a front view its left is on the right
  of the picture. Number files from back to front (`01_`, `02_`).
- Each leg on its own layer, or both move as one. Other drawings of a part (`mouth_a`, `mouth_o`) are
  separate layers.

## Commands

| Step | Command |
|---|---|
| Layers to a project | `python <rigby2d skill scripts>/rigby_file.py layers <layers> hero.rigby`, or `npx rigby import-psd` for a PSD |
| See what it recognised | `npx rigby autorig hero.rigby --dry-run`; correct a part with `--role`, a side with `--side`, the view with `--facing` |
| Make the rig | `npx rigby autorig hero.rigby --out hero-rig.rigby` |
| Animate | `npx rigby call batch_edit --args-file edits.json`, or a Python script with `npx rigby run`; `npx rigby call <tool> --help` gives the arguments |
| Look at a pose in numbers | `npx rigby pose` |
| Check | `npx rigby validate`, `npx rigby call lint_animations` |
| Export | `npx rigby export`, with `--format skel`, `spritesheet` or `defold` |

`--json` gives output for scripts; exit 1 is a failed check and 2 bad input. Nothing is overwritten
without `--force`. The `.rigby` file is the source: keep it with the layers in `art-source/`, commit
the script that makes the clips, and export again instead of editing the export.

Its keys are changes from the rest pose, not absolute values, and degrees above 0 turn
counter-clockwise. Timing, arcs and frame data come from the `animation` skill: the tool makes the
movement smooth, not good.

## Check the result

1. The dry run gives every layer the right part and side. Read the log: it lists the layers that found
   no part and the ones to split.
2. Bend each joint to the limit of its clips and look: no gap, no dent, knees and elbows to the
   right side.
3. Render each clip and look at it: `npx rigby render hero-rig.rigby -a <clip> --out <clip>.gif`. It
   needs the Rigby2D desktop app or a browser with a graphics card; on a server, `--allow-software`
   renders slowly.
4. The first and last pose of a loop match, and the feet do not slide on the ground.
5. `forjia engine capture` in the game, at its real zoom.

## Play it in the engine

| Engine | How |
|---|---|
| Godot 4.3+ | Add-on zip of the release (a compiled extension for Windows x64, macOS and Linux x64), node `RigbySkeleton2D`. It is not signed: Windows or macOS can block it. A web or phone export needs a build of the extension for it |
| Unity 2021.3+ | Package by Git URL, `?path=/runtimes/unity/com.rigby2d.unity#v0.6.2`, component `RigbySkeleton` |
| three.js | The JavaScript core (`src/core`) gives positions, UVs and indices to draw as a mesh; there is no ready three.js object. Phaser and PixiJS have one |
| Unreal, O3DE, CRYENGINE | No runtime of its own: export a sprite sheet |
| Any | `--format spritesheet`: frames in a sheet, then as any sprite (`sprite_check.py`). It loses the blends between clips and the small memory |

Pin the runtime and the editor to the same version. Prove the runtime with one small clip on every
platform of the game before rigging the whole cast; if one fails, use the sprite sheet there.
