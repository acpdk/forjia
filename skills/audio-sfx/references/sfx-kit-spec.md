# Sound kit spec

Contents: commands · a spec · layers · shared fields · whole-sound fields · materials · spaces ·
finishes · making a recipe the game's own · checks.

`sfx_kit.py` builds a sound from layers, the way a designed effect is made: an attack, a body and
a tail, each from a source that behaves like the real thing. Nothing is installed or downloaded.

## Commands

```bash
python scripts/sfx_kit.py list
python scripts/sfx_kit.py recipe door_wood --out art-source/audio/sfx/vault_door.json
python scripts/sfx_kit.py build art-source/audio/sfx/vault_door.json --out audio/sfx/env \
    --name sfx_env_vault_door_open --variations 4 --finish realistic --size 1.8 --space cave
```

One spec gives a whole family: `--size` for a light or heavy version, `--distance` for near and
far, `--space` for each place, `--variations` for repeats.

## A spec

```json
{"space": "room", "space_mix": 0.2, "drive": 0.2,
 "layers": [
  {"type": "strike", "material": "hollow", "size": 1.4, "hardness": 0.5, "gain": 1},
  {"type": "noise", "color": "pink", "band": [200, 3000], "env": [0, 0.01, 0.12], "gain": 0.6},
  {"type": "grains", "rate": 120, "grain_ms": [4, 25], "band": [500, 4500],
   "env": [0.01, 0.1, 0.6], "gain": 0.5, "at": 0.03, "thin_out": true}]}
```

## Layers

| Type | Sounds like | Fields (required in bold) |
|---|---|---|
| `strike` | one object hit once | **`material`**, `size` (1 is hand-sized), `hardness` 0 to 1 (rubber to steel contact), `damp` 0 to 0.99 (held or blocked) |
| `noise` | air, friction, water, blasts | **`band`** [low, high] Hz, `band_end` (the band glides there), `color` white, pink or brown, `q` (above 1.2 whistles), **`env`** |
| `tone` | electronics, engines, magic, low thumps | **`freq`** [start, end] Hz, `wave` sine, triangle, saw or square, `voices` and `detune`, `vibrato` [depth, Hz], `fm` [ratio, index], **`env`** |
| `grains` | gravel, leaves, rain drops, sparks, debris | **`rate`** per second, `grain_ms` [short, long], **`band`**, `thin_out` (most come early), **`env`** |
| `bubbles` | water drops, liquid, slime | **`rate`**, **`band`**, **`env`** |
| `pulses` | engines, creaks, rattles | **`freq`** [start, end] firings per second, `rough` 0 to 1, **`band`**, **`env`** |

`env` is [attack, hold, decay] in seconds; the decay falls to -60 dB. A `strike` rings by its
material instead. In a loop, `env` is ignored.

## Shared fields

`at` (start in seconds), `gain` (layers are brought to one level first, so 1 is as loud as any
other 1), `swell` [depth 0 to 1, seconds] for gusts and waves, `tremolo` [depth, Hz].

## Whole-sound fields

`length` in seconds (required for a loop), `loop`, `stereo` (wide ambiences only), `space` and
`space_mix` 0 to 1, `drive` 0 to 1 (saturation: denser and louder), `about`, `group`.

## Materials

wood, hollow (boxes, barrels, floors), stone, metal, sheet (doors, grates, shields), blade, glass,
ceramic, coin, bell, plastic, flesh, earth.

## Spaces

room, hall, corridor, street, cave, outdoors. For a sound that plays in many places, build it dry
(`space_mix` 0) and let the engine's reverb zones place it (`spatial-audio`).

## Finishes

| Finish | What it does | For |
|---|---|---|
| `chip` | 12 kHz, 16 levels, dry, mono, shorter | small pixel art, 8-bit and 16-bit consoles |
| `retro` | 22 kHz, 256 levels, half the room, mono | 16-bit, early 3D |
| `designed` | full band, slightly saturated, less air | cartoon, low poly, toon, illustrated |
| `realistic` | full band, full room, stereo ambiences | realistic, noir, stylised realism |

`audio_route.py` (`audio-sourcing`) names the finish for the game's look. Use one finish for the
whole game.

## Making a recipe the game's own

An unchanged recipe is a stock sound. Change what the style bible's Sound section names: the
material and size of the objects, one signature layer that several effects share (for example a
small bell under every pickup), the space, the lengths.

## Checks

Measure with `forjia audio report`; for a loop, `seam_jump` in the output must be about 1 or less
and `loop_check.py` must pass. Compare variations side by side, then hear the sound in the game:
no script judges whether it is good.
