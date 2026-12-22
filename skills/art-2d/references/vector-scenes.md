# Vector scenes

Contents: what it makes, the file, kinds, drawing `art`, shape language, the critique loop, engines,
what makes vector art look cheap.

`vector_scene.py` draws a flat or illustrated stage as SVG, one file per parallax layer, and turns
them into PNG with an installed Chrome, Chromium or Edge. Use it for `vector-flat`, `cartoon` and
`illustrated-2d` games: the style proof, backdrops, menus and key art.

Two scenes ship as starting points, with opposite shape languages: `misty-grove` (round and soft)
and `dusk-canyon` (straight edges and triangles). Take the format from them, not the picture.

## The file

```json
{"name": "bay", "size": [1920, 1080], "seed": 1, "sun": [1200, 260],
 "colours": {"air": "#cfe3c0", "hill": "#63aca4", "deep": "#17566a"},
 "curves": {"path": [[0, 820], [600, 850], [1300, 790], [1920, 810]]},
 "layers": [
  {"name": "sky", "scroll": 0.0, "draw": [{"kind": "sky", "stops": [[0, "$hill"], [1, "$air"]]}]},
  {"name": "play", "scroll": 1.0, "draw": [
   {"kind": "ridge", "points": "@path", "colour": "$hill", "to": "$deep", "lip": "$air"},
   {"kind": "grass", "points": "@path", "span": [0, 1920], "colours": ["$hill", "$deep"]}]}]}
```

`$name` is a colour of the table and works inside `art` too; `@name` is a curve, so grass, props
and the ground share one line. Y goes down.

## Kinds

`vector_scene.py list` prints every kind with its keys and defaults.

| Kind | Draws |
|---|---|
| `sky`, `glow`, `disc`, `cloud`, `haze` | Air: gradient, light around the sun, clouds, mist between layers |
| `shafts`, `motes` | Beams from the sun's side of the top edge; floating dots or stars |
| `ridge` | Land under a curve, with `to` (its lower colour), `lip` (its lit edge) and `straight` |
| `trunks`, `foliage` | Trees that leave the frame; leaf masses, `hang` for a canopy |
| `grass`, `fern`, `mushroom` | Undergrowth |
| `art` | The game's own drawings: characters, buildings, landmarks |

## Drawing `art`

SVG elements as a list of lines, anchored at 0, 0 (feet or base), up is negative Y.

1. **Silhouette first**: 5 to 8 big closed shapes. The outline alone must tell what it is.
2. **Second tone**: on each big shape, one darker shape that follows the form on the side away from
   the light. It reuses the same outer points, so the edges match.
3. **Light tone or a second colour** on the belly, muzzle, tip or lit plane.
4. **Details last and few**: an eye with a spark, a strap, a buckle, window crosses.
5. **Rim**: one thin bright line on the edges that face the sun.

A character that moves goes to `sprite_kit.py --style vector` or `cartoon` with these shapes as
`poly` and `limb` parts, or as separate `art` layers on bones in the engine (cut-out animation).

## Shape language

Choose one and keep it in everything, trees, houses, clouds and buttons included:

| Language | Feels | How |
|---|---|---|
| Round | Kind, soft, young | Curves `C` with long handles, circles, no sharp corner but one accent (ears, a leaf) |
| Straight | Bold, tense, crafted | `L` only, facets lit by plane, `ridge` with `"straight": true` |
| Tall and thin | Elegant, sad, eerie | Heights 4 times the widths, small heads, long shadows |

Two styles of one game are two drawings. The same drawing with another fill or outline is a filter,
and it reads as one.

## The critique loop

As in [pixel scenes](pixel-scenes.md): build, look at full size, name the weakest thing, fix, build.
Look for joints that do not meet, light from two sides, a limb with a flat end, a shape that floats.

## Engines

Layers with `--png --scale 2` import with linear filtering; move each by its `scroll`. A layer is as
wide as `size`: for a long level draw a wider `size` (up to 4096) or several scenes. Browser games
can load the SVG files. Inkscape opens them for a person to retouch.

## What makes vector art look cheap

| Seen | Fix |
|---|---|
| Default shapes in primary colours | One hue family for the world, its opposite for the hero |
| Everything equally sharp and saturated | Far layers drift to the air's colour; `haze` between them |
| Flat single-tone shapes | A second tone on every big shape, a lit lip on land |
| Gradients everywhere | Only sky, land and glow; characters stay in flat tones |
| An empty stage | A near frame (`foliage`, `fern`, dark), a middle with the story, a far landmark |
