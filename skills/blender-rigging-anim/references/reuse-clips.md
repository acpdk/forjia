# Clips from another skeleton

Contents: when · where clips come from · what the two skeletons need · moving a clip · which way
the body travels · loops · check · when it goes wrong.

## When

A clip that already moves well (a free library, motion capture, a generated motion, another
character of the game) goes on the game's own character without keying it again. The motion still
has to serve the clip list and timing of `animation`: a moved clip is a starting point, trimmed
and re-timed like any other.

## Where clips come from

- `python <skills>/free-assets/scripts/fetch_free_assets.py search mesh2motion "<move>"`: CC0
  clips for people, foxes, horses, birds and other bodies, with their skeleton, length, `loop` and
  `root_motion`. `get mesh2motion <id> --out art-source/free` downloads one and records it.
- Rigged CC0 characters with clips (`free-assets`): their clips move to another character too.
- Any `.glb`, `.gltf`, `.fbx` or `.bvh` file whose licence allows it: record it in the ledger.
  Motion capture usually comes as `.bvh`.
- A sentence, with a model on the person's own computer, only after a yes to its card:
  [generated motion](generated-motion.md).

## What the two skeletons need

- **Two legs:** the bones are paired by body part, so names, spine length and missing fingers may
  differ. Unreal, Mixamo, Rigify, Quaternius and SOMA names are read as they are.
- **Animals and other bodies:** bones named alike are paired, so clips move well between bodies of
  one library. For the rest write a `--map`; a clip made for another kind of body never fits.
- **The target is a plain skeleton.** Constraints win over keys, so a generated Rigify rig is
  refused. Export the character with deform bones only (`rigged` preset of `blender-to-engine`)
  and pass that file as `--target-file`.

## Moving a clip

1. `forjia blender run skills/blender-rigging-anim/scripts/retarget_clips.py -- --source CLIP.glb
   --target-file HERO.glb --show-map` prints the pairs and the clip names, and changes nothing.
2. Wrong or missing pair: write `{"target bone": "source bone"}` in a JSON file, pass `--map`.
3. Run it again without `--show-map`, with `--prefix Hero_` and `--out HERO_ANIM.glb` (or a
   `.blend` to keep working on it). `--source` can be repeated. `--fps` sets the clip rate.
4. Read `limb_error_deg` (how far an arm or leg points from the source's; the script fails above
   5), `ankle_below_rest_m` (a foot that goes under its standing height) and `hips_scale`.

How it works, to judge a result: every bone receives the source bone's turn away from its rest
pose, not its absolute pose, because two skeletons point their bones differently. Limbs are first
laid along the source's rest limbs, or a T-pose clip would leave arms-down characters with the
arms inside the body. The hips move in proportion to leg length, or short legs would float.

## Which way the body travels

| `--travel` | Result | For |
|---|---|---|
| `keep` | the hips walk away as in the source | in-place clips, cutscenes |
| `strip` | the way is taken out, the sway stays | locomotion moved by code |
| `root` | the way goes on the bone above the hips | root motion in the engine |

`strip` takes out an even speed. A lunge that starts and stops keeps the difference as sway: use
`root` or `keep` for it.

## Loops

Many library clips end one frame before the first pose returns. An engine jumps from the last key
to the first in no time, so that frame is lost at every turn. Name repeating clips in `--loops`: the
missing key is added.

A capture or a generated motion is a long take with no exact cycle in it. `clip_check.py --file TAKE
--fps 30 --find-loop TAKE_NAME` lists the stretches whose end is closest to their start in pose and
speed; pass one to `retarget_clips.py --cut first:last --loops TAKE_NAME` at the same `--fps`. The
difference that is left (`gap`, a share of the body's height) is spread over the whole clip.

## Check

1. `forjia blender run skills/blender-rigging-anim/scripts/clip_check.py -- --file HERO_ANIM.glb
   --loops Hero_Walk` (add `--root-motion root` for clips that travel).
2. After the engine export: the same script with `--blend FILE.blend -- --exported EXPORTED_FILE`
   plays both and measures the distance between their skins.
3. Look at a contact sheet: numbers do not see a hand that enters a wide body. Bodies of other
   proportions need the arms moved out, or their own key poses.

## When it goes wrong

| Seen | Cause | Fix |
|---|---|---|
| Refused: no pair for a limb | Names the script does not know | `--show-map`, then `--map` |
| Refused: constraints drive the bones | A control rig | The deform-only export as target |
| Feet slide | Leg length or speed of the game differs from the clip | Match the move speed to the clip: way of one cycle divided by its length |
| Hands do not meet the weapon or each other | Another arm length or shoulder width | Inverse kinematics on the hands in the engine (`inverse-kinematics`) |
| Fingers stay straight | The source has no finger bones | Key a hand pose |
