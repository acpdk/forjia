# Pixel scenes

Contents: what it makes, the file, back kinds, front kinds, how to compose, the critique loop,
what makes pixel art look cheap.

`pixel_scene.py` draws a whole stage at its real pixel size: backdrop, play layer, props, light and
the sprites of `sprite_kit.py`, one transparent PNG per parallax layer. Use it for the style proof
(the first picture of the game), for the backdrops of the levels, and for menus and key art.
Playable terrain still comes from `pixel_tiles.py` and `tilemaps`; its colours come from this scene.

Two scenes ship as starting points: `sunset-keep` (low sun, ruins, castle) and `windmill-coast`
(bright day, sea, windmill). They show the format. A game's scene has its own place, landmark,
ramps and characters: a shipped scene with other colours is the same picture.

## The file

```json
{"name": "gate", "size": [384, 216], "seed": 1, "sun": [268, 112],
 "ramps": {"ink": "#120d22", "sky": "#1d1547 #57297a #c64c86 #fba860", "stone": ["#1b1838", "#544d80", "#b0aecd"]},
 "layers": [
  {"name": "sky", "scroll": 0.0, "draw": [{"kind": "sky", "stops": [60, 110, 150]}]},
  {"name": "play", "scroll": 1.0, "draw": [{"kind": "ground", "box": [0, 160, 384, 216], "shade": 1}]}]}
```

- `ramps`: colours dark to light, picked by hand, 3 to 9 each. `ink` is required: the outline.
  A pixel is a ramp and a shade number, so light and mist move it along its ramp and add no colour.
- `sun`: every kind lights its shapes from here.
- `scroll`: 0 is fixed to the camera, 1 moves with the play layer, above 1 is in front of it.
- X goes right and Y goes down, from the top left. A colour in a shape is `"ramp:shade"`.

## Back kinds

| Kind | Keys (default) |
|---|---|
| `sky` | `stops`: the rows where the next shade begins; `blend` rows of dither (9) |
| `sun` | `r`, `shade`, `halo` radii, `slices` (haze bands across the disc) |
| `stars` | `count`, `below`, `shade` |
| `cloud` | `at` (middle of the base), `width`, `shades` [dark, middle, light], `tall`, `seed` |
| `mountains` | `ramp` (4 shades), `peaks` [[x, y, slope]], `base`, `haze` |
| `hills` | `ramp`, `shade`, `base`, `rise`, `wave`, `trees`, `seed` |
| `forest` | `ramp`, `shade`, `base`, `heights`, `step`, `seed` |
| `sea` | `ramp` (6 shades), `top`, `sparkle` |
| `mist` | `rows` [top, low], `by`: lifts what its own layer already drew |

## Front kinds

| Kind | Keys (default) |
|---|---|
| `wall` | `box`, `ramp` ("wall", 4 close shades), `arches` [[middle, top, width]], `broken` |
| `ground` | `box` [left, top, right, bottom], `of` bricks, rocks or earth, `ramp`, `shade`, `dark` (rows per darker shade) |
| `grass` | `span`, `y`, `ramp` (5 shades), `cover`, `drop` |
| `tree` | `at`, `height`, `crown`, `ramp`, `bark` |
| `banner`, `lamp`, `gem` | `at`; `lamp` with `post` or `chain` length |
| `light` | `at`, `r`, `core`: a stepped pool over what its own layer already drew |
| `sprite` | `kit` (a spec path next to the scene, or a recipe name), `at` (its pivot), `clip`, `frame`, `flip` |
| `shape` | `parts` of `poly`, `rect`, `line`, `ball`, each with `c`; `at`, `size`, `outline`, `flip` |
| `leaves` | `at`, `spread` in degrees, `count`, `length`: a dark frame for a corner |

`shape` carries the identity: draw the landmark and the props of this game with it, each as a dark
silhouette first, then its lit side, then two or three details.

## Compose

1. **One landmark** a third of the way in, with the strongest contrast of the backdrop behind it
   (the sun, a bright cloud). The player stands on the other side and looks towards it.
2. **Depth by value**: far layers lie close to the sky's colour and near ones darken; each layer has
   its own ramp of three or four close shades. Squint: every layer is one tone.
3. **The play layer owns the contrast**: ink outline, full ramps, brightest top edges. A wall behind
   it has no ink and at most half of its contrast.
4. **One warm and one cool family**, and the accent (lamps, gems, the hero's trim) in small spots
   that lead the eye along the path.
5. **Quiet areas**: half of the sky stays empty, and ground darkens away from its edge.

## The critique loop

Build, open the preview at full size, and write one line for each: the weakest thing in the
picture, why, the fix. Fix it and build again. Stop when a round finds only matters of taste, or
after about six rounds. When the same item fails twice, change the technique, not the numbers: a
hand-drawn `shape` in place of a generated kind, or a free pack (`free-assets`) for that item.

## What makes pixel art look cheap

| Seen | Fix |
|---|---|
| A flat single-colour sky | Bands of one ramp, dither only where two bands meet |
| Clouds or trees like one lump | Lit rim that follows the outline, a few inner rims, a flat base |
| A stone wall that repeats like wallpaper | Stones of four sizes with soil between them (`ground` of `rocks` does it); a different `seed` per block; no two blocks side by side of the same height and material |
| Noise on every brick | Most blocks share one shade; about one in ten differs |
| Character of three equal parts | One huge part, one long part, small limbs; see the sprite kit spec |
| Colours made by darkening one hue | Hand-picked ramps: shadows go to blue or purple, lights to yellow |
| Glow as a smooth blur | `light`: whole steps along the ramp |
| The hero sinks into the backdrop | `"outline": "ink"` and a colour family no backdrop layer uses |
