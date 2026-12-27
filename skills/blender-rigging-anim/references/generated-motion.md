# Motion made from words on this computer

Contents: when · what the computer needs · install · make a take · keep the feet where the game
needs them · from the take to a clip · what to declare.

[Kimodo](https://github.com/nv-tlabs/kimodo) turns a sentence into the motion of a person, as a
`.bvh` file on a 77-joint skeleton (SOMA). It is optional: nothing in ForjIA needs it.

## When

- The person agreed to it (the card in `SKILL.md`), and `forjia env detect` shows what the table asks.
- The clip is a realistic movement of one human body that no free library has. Search first
  (`fetch_free_assets.py search mesh2motion`): a finished clip beats a take that needs work.
- Not for animals, for cartoon timing, for two bodies that touch or for a hand that closes on a
  thing: the model knows nothing of objects or other people.

With no answer, and in a one-shot run whose brief says nothing, the answer is no: key the clip. A run
never waits for a download the brief did not allow.

## What the computer needs

| | |
|---|---|
| Graphics card | NVIDIA. About 17 GB of its memory, or under 3 GB with `TEXT_ENCODER_DEVICE=cpu`, which reads the sentence on the processor and is slower (authors' figures) |
| System | Developed on Linux; its authors expect Windows to work, best through Docker |
| Account | A free Hugging Face account with access granted to `meta-llama/Meta-Llama-3-8B-Instruct`, which reads the sentence. The person asks for the access and signs in with `hf auth login`; the key never goes in a file of the game |
| Licence | Program: Apache-2.0. Model `Kimodo-SOMA-RP-v1.2`: NVIDIA Open Model License, which allows selling what is made. Do not use the `SMPLX` model: research only |

## Install

In a Python environment of its own, outside the game, with the PyTorch build of the graphics card:

```text
pip install git+https://github.com/nv-tlabs/kimodo.git
```

The first run downloads the models: tell the person before it starts.

## Make a take

```text
kimodo_gen "<what the body does>" --model Kimodo-SOMA-RP-v1.2 --duration 5 --num_samples 4 --seed 1 --bvh --bvh_standard_tpose --output art-source/motion/<clip>
```

- One plain sentence about the body: who is not needed, what moves, how fast, which side, how it
  ends. Mood words work when a body can show them.
- Up to 10 s for a sentence. Longer or joined actions: sentences with a full stop between, and
  one duration for each (`--duration "3 2"`).
- `--num_samples` writes `<clip>/<clip>_00.bvh` and so on. Compare the takes on the game's own
  character, not on the SOMA skeleton.
- `kimodo_textencoder`, left running in another terminal, saves the slow start of every call.

## Keep the feet where the game needs them

`--constraints FILE.json` fixes the path over the ground, a whole pose, a hand or a foot at chosen
frames: positions in metres, Y up, frames counted at 30 per second from 0. Use it when the clip must
start and end in the game's idle pose, reach a given height or cover a given distance. The fields of
each kind are in the project's `docs/source/user_guide/constraints.md`.

## From the take to a clip

1. A cycle: `forjia blender run skills/blender-rigging-anim/scripts/clip_check.py -- --file TAKE.bvh
   --fps 30 --find-loop TAKE` names the stretches that repeat best, as `first:last`. Ask for a take
   of several steps, so that the start and the stop can be left out.
2. `retarget_clips.py --source TAKE.bvh --target-file HERO.glb --fps 30 --cut first:last --loops TAKE
   --travel ... --out ...` ([clips from another skeleton](reuse-clips.md)). An action that is not a
   cycle only needs `--cut`.
3. Look at it in a contact sheet and in the game: feet that slide, hands inside the body, a dull
   start. Then re-time it to the frame data of `animation`: a take has the pace of real life, and
   attacks and jumps of a game are quicker.
4. Run the checks of `reuse-clips.md`.

## What to declare

Stores ask about content made with AI (`steam-publish`). Write the program and the model in `ai_tool`
of the clip's row in the asset list, also after it was edited by hand.
