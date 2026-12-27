# Models from a picture on this computer

Contents: when, what the computer needs, picture to mesh, shape only, automatic rig, from the result to the game,
what to declare.

Open models that turn one picture into a textured mesh, and a mesh into a rigged one. They run on the
person's own computer, with no account and no fee. They are optional: nothing in ForjIA needs them.

## When

- The person agreed to AI models on this computer (the card in `SKILL.md`), and `forjia env detect`
  shows a graphics card with enough memory for the row used below.
- The thing has an organic or odd shape that no free pack has and that a script draws badly: a
  sculpture, a creature, a carved prop. For exact shapes (buildings, kit parts, machines) a script is
  better: it gives clean edges and exact sizes.
- There is an approved picture of it: one object, whole, three-quarter view, flat light, plain
  background. The mesh copies the picture's design and its faults, so approve the picture first. Never
  start from a picture whose rights the person does not have.

The card: with no answer, and in a one-shot run whose brief says nothing, the answer is no. Do not ask
it when the computer or the asset does not fit the points above. Tell the person the size of the
download and that the store page must say it.

Not enough memory, no answer or a failed install: go on with the next source of `SKILL.md`. A one-shot
run never waits for a download the brief did not allow.

## What the computer needs

| Job | Program | Graphics memory | Licence |
|---|---|---|---|
| Picture to textured `.glb` | [trellis.cpp](https://github.com/pwilkin/trellis.cpp): TRELLIS.2 without Python | 16 GB for its 1024 detail, as its authors report; they give no lowest figure for 512. NVIDIA, AMD, Intel (Vulkan) or an Apple computer | MIT |
| The same, original program | [TRELLIS.2](https://github.com/microsoft/TRELLIS.2) | 24 GB, NVIDIA, tested on Linux | MIT; two of its rendering libraries have their own licences: read them |
| Picture, or a sketch with a sentence, to a shape with no colour | [TripoSG](https://github.com/VAST-AI-Research/TripoSG) | 8 GB, NVIDIA | MIT; two parts it can use are not free for a game: see below |
| Skeleton and skin weights | [UniRig](https://github.com/VAST-AI-Research/UniRig) | 8 GB, NVIDIA | MIT |
| The same, newer and more exact | [SkinTokens](https://github.com/VAST-AI-Research/SkinTokens) | 14 GB, NVIDIA | MIT |

The figures are the authors' own. Below them a run stops with an out-of-memory error or takes many
minutes: make one test model before planning the cast around it. Close the game engine and Blender
first, since they use the same memory.

## Picture to mesh

trellis.cpp has ready programs for Windows and Linux in its releases. Its weights are about 16.5 GB,
from the `ilintar/trellis2-gguf` repository on Hugging Face: tell the person the size before
downloading.

```text
trellis-cli art-source/<id>/<id>.png art-source/<id>/<id>-raw.glb --models <weights> --res 512 --seed 1 --require-gpu
```

- Start with `--res 512`; go up only when the detail is seen in the game. Without `--faces` it writes
  150,000 triangles at 512 and 300,000 above: far over a game's budget. Set it from the budget of the
  asset (1,000 at least) and the texture size with `--atlas`.
- More pictures of the same object remove guesses about the sides that one does not show:
  `--view <file>:180` adds the back, `:90` its right side, `:270` its left.
- `--seed` gives another try. When three seeds fail the same way, the picture is the problem.
- Its textures are WebP inside the `.glb` (`EXT_texture_webp`). If the engine does not read them, open
  the model in Blender and export it again with PNG.

## Shape only

TripoSG makes the form and no texture. It suits a thing that gets its materials in Blender anyway
(`materials-procedural`), and a card too small for the rows above it. From a clone of its
repository, installed as its page says; the weights download on the first run:

```text
python -m scripts.inference_triposg --image-input <id>.png --faces <budget> --output-path <id>-raw.glb
python -m scripts.inference_triposg_scribble --image-input <id>-sketch.png --prompt "<what it is>" --scribble-conf 0.3 --output-path <id>-raw.glb
```

- Give it a PNG with a transparent background (`art-2d`, `cut_out.py`). With any other picture it cuts
  the background with RMBG-1.4, whose licence forbids commercial use. The script downloads and loads
  that model even when it does not use it: take `rmbg_net` out of the script for a game that is sold.
- Leave its fast decoder off, as it comes (`use_flash_decoder`). Its licence leaves out the European
  Union, the United Kingdom and South Korea, and it needs `diso`, which is not for commercial use.
- `--faces` is the number of triangles you want; without it the mesh keeps all of them. `--seed`
  gives another try.
- The sketch version is a smaller model for quick trials of a shape. It has no `--faces`, so reduce its
  mesh in Blender. A higher `--scribble-conf` follows the drawing more.

## Automatic rig

Clips need a skeleton that fits. For a person, first try the rigs that ForjIA makes
(`human_model.py`, `creature_model.py`): they bring their clips. Use these for a body none of them has.

UniRig, from a clone of its repository, installed as its page says:

```text
bash launch/inference/generate_skeleton.sh --input <id>.glb --output <id>_skeleton.fbx
bash launch/inference/generate_skin.sh --input <id>_skeleton.fbx --output <id>_skin.fbx
bash launch/inference/merge.sh --source <id>_skin.fbx --target <id>.glb --output <id>_rigged.glb
```

Look at the skeleton in Blender before the second command and add the bones it missed (a tail, a wing):
the skin is only as good as the skeleton. Merge the skin file, not the skeleton file, or the model has
no weights.

SkinTokens does both at once: `python demo.py --input <id>.glb --output <id>_rigged.glb
--use_transfer`; `--use_skeleton` keeps a skeleton that is already there.

Neither names the bones as an engine expects. Rename them or map them before sharing clips
(`blender-rigging-anim`).

## From the result to the game

The raw mesh is a start, not an asset:

1. Look at it from every side, below and behind too: `forjia run model-sourcing/model_preview.py <id>-raw.glb
   --out <id>.png`. The side the picture did not show is invented.
2. In Blender (`blender-modeling`): real size in metres, origin at the feet, loose pieces removed,
   normals out. A thing that bends needs new topology with loops at the joints
   (`character-modeling`), and the texture baked onto it.
3. Light and shadow painted into the colour texture make it look wrong under the game's light: clean
   them, and bring the colours to the palette.
4. With a rig, bend every joint to its limit and correct the weights where it collapses.
5. `forjia review mesh`, a capture in the game, and the map: `"source": "generated"`, with the program,
   the resolution and the seed in `tool`.

## What to declare

The person must know that stores ask about AI content made before release: Steam's Content Survey does
(`steam-publish`). Write the program and the model in `ai_tool` of the asset list for every model made
this way, also after it was reworked.
