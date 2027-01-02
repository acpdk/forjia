# Sprite kit spec

Contents: a small example, the file, parts, art styles, bones and rigs, clips, output and engines,
before a sprite is done.

`sprite_kit.py` draws parts on bones at the sprite's real pixel size. X points right, Y up, and
0, 0 is the pivot: between the feet, on the ground. A character in side view faces right; the
game flips it.

## A small example

```json
{"name": "thing", "size": [16, 24], "pivot": [8, 22],
 "palette": {"frame": "#6e6e78", "light": "#b4b4bc"},
 "bones": {"root": [0, 0], "core": {"at": [0, 7], "parent": "root"}},
 "parts": [
  {"note": "part that moves", "shape": "ellipse", "bone": "core", "colour": "light", "at": [0, 7], "r": [4, 5], "z": 1},
  {"note": "foot", "shape": "poly", "bone": "root", "colour": "frame", "points": [[-4, 0], [4, 0], [3, 3], [-3, 3]], "z": 2},
  {"note": "top", "shape": "poly", "bone": "root", "colour": "frame", "points": [[-4, 12], [4, 12], [0, 16]], "z": 2}],
 "clips": {"pulse": {"frames": 4, "fps": 6, "loop": true, "scale": {"core": [[0, 1, 1], [0.5, 1.12, 1.05], [1, 1, 1]]}}}}
```

## The file

| Key | Meaning |
|---|---|
| `size`, `pivot` | Canvas in pixels; the pivot pixel counted from the top left. An odd width around the pivot is symmetric. |
| `palette` | Names to `#rrggbb`. Each name becomes a ramp of five shades, with cool shadows and warm lights. A list of five colours, dark to light, is a ramp picked by hand: better for the hero and for a scene whose colours it shares. |
| `light` | Where light comes from, default `[-1, 1]` (upper left). The same for the whole game. |
| `outline` | `colour` (dark shade of the colour it borders, default), `dark` (one colour), `ink` (the darkest colour, also between overlapping parts: the reading of 8-bit heroes) or `none`. |
| `style`, `accent` | An art style (see below); the colours that stay in `noir`. |
| `rig`, `bones` | See below. |
| `parts`, `clips` | See below. |

## Parts

| Shape | Keys | Good for |
|---|---|---|
| `ellipse` | `at`, `r` `[rx, ry]`, `rot` | Heads, bodies, balls |
| `limb` | `path` of `[x, y, radius]` | Arms, legs, tails, torsos, handles |
| `poly` | `points` around the outline, `bevel` (pixels of rounded edge) | Hair, capes, blades, wings, boxes |
| `pixels` | `at` (its top left), `rows` of `"name:shade"` or `null` | Eyes, mouths, shines: exact pixels that move but never turn or stretch |

Common keys: `bone`, `colour`, `z` (higher is in front), `group` (parts of one group have no line
between them: give an arm's two halves one group), `shade` (-2 to 2; -1 on the far arm and leg),
`flat` (no shading: belts, bands, facets), `dither`, `only` (clips the part appears in), `note`.

A part under about 1.2 pixels of radius breaks up when it turns. Two pixels is the thinnest limb
that stays clean.

## Art styles

`--style NAME` on `sprite_kit.py`, `pixel_tiles.py` and `pixel_fx.py` draws the same spec, terrain
or effect in another style; use one style for the whole game.

| Style | Look | `art-style-profiles` families |
|---|---|---|
| `pixel` | Shaded pixel art (default) | `pixel-art`, `hd-2d`, `voxel`, `retro-3d` |
| `vector` | Flat shapes, one soft shadow shape, no line | `vector-flat`, `low-poly` |
| `cartoon` | Thick ink line, two hard tones | `cartoon`, `toon`, `anime-3d` |
| `illustrated` | Thin line, soft shading, paper grain | `illustrated-2d` |
| `painterly` | Brush strokes, no line | `hand-painted`, `painterly-3d`, `stylized-realism`, `realistic` |
| `papercraft` | Cut paper layers, light edges, drop shadows | `papercraft` |
| `silhouette` | Dark shape with a rim of light | `silhouette` |
| `noir` | Black, white and hatching, one accent colour | `noir` |
| `16-bit` | At most 15 colours a sheet from 512 | `retro-console` |
| `8-bit` | About 50 fixed colours, 3 per 8x8 tile, 4 palettes | none: name it |
| `handheld` | Three greens and transparent | none: name it |

- A family name works as a style. The seven smooth ones are drawn from the shapes, not enlarged:
  `--scale 4` makes a 48x48 spec 192x192. Import them with linear filtering; the pixel and console
  ones with nearest.
- `--smooth 2` draws twice the frames at twice the speed; smooth styles need it more than pixels.
- `--palette` snaps the base colours; strokes, grain and soft edges add shades between them.
- For `8-bit`, make characters from few big areas: a tile holds three colours, so small details
  of another colour vanish. Retouch with `--grid`.
- A 2D "realistic" game is painted here, not photographic: for photo realism render 3D models
  (`model-sourcing`) or use free photo textures.

## Bones and rigs

A bone is `[x, y]` or `{"at": [x, y], "parent": "name"}`; the first is the root. A joint sits
where the part turns: the shoulder, not the middle of the arm.

| Rig | Bones it needs | Clips |
|---|---|---|
| `biped` (side view) | hips, chest, head, and with `_N` (near) and `_F` (far): upperarm, forearm, thigh, shin | idle, walk, run, jump, attack, hit, death |
| `front` (top-down, facing or back) | body, head, arm_L, arm_R, leg_L, leg_R | idle, walk, run, attack, hit, death |
| `quadruped` (side view) | body, head, and front and hind `_upper_`, `_lower_` with N and F; optional tail | idle, walk, run, attack, hit, death |
| `flyer` | body, wing_L, wing_R | idle, fly, attack, hit, death |
| `blob` | one bone on the ground | idle, walk (hops), attack, hit, death |
| `float` | one bone in the middle | idle, attack, hit, death |
| `spin` | one bone in the middle | spin |

`recipe NAME` copies a base for each rig (and `still`, with no bones): grey masses on the right joints,
with every ready clip and no design. Draw the game's own shapes in place of the masses, and move the
joints to fit them.

A top-down character needs three specs with one palette: `front`, the same without a face for the back,
and `biped` for the side, flipped for the fourth direction.

## Clips

`{"frames": 6, "fps": 12, "loop": false, "ground": "feet", "rot": {...}, "move": {...}, "scale":
{...}, "lift": [...]}`. Keys: `[time 0-1, degrees]` in `rot`, `[time, x, y]` in pixels in `move`,
`[time, x, y]` factors in `scale`, `[time, pixels]` in `lift`. Degrees above 0 turn
counter-clockwise: a hanging leg swings forwards. `ground` keeps the feet on the pivot line. A clip
with a ready clip's name replaces it; `null` removes it.

## Output and engines

- `<name>_<clip>_<n>.png` per frame, `<name>.png` with one clip per row, and `<name>.json`:
  `frames` (rectangles), `clips` (`frames`, `fps`, `loop`) and `meta.pivot`. A loop on the ground
  also has `contacts`: the x of each foot in every frame, null in the air.
- The ready side-view walks and runs take each planted foot back at one speed, measured on the legs you
  draw. `sprite_motion.py feet` gives that speed: move the body at it, or change `fps`.
- Godot: one `SpriteFrames` animation per clip with its `fps` and `loop`; offset from the pivot.
  Unity: slice by the frame size, custom pivot. three.js and Phaser: read the JSON.
- `--grid file.json` writes the frames as a `pixel_sprite.py` spec. Retouch pixels there (a face,
  a highlight), export with `pixel_sprite.py`, and from then on that file is the source.
- `pixel_tiles.py` writes `mask` per tile in its JSON; `tilemaps` uses it to set up the terrain.
  In Godot, a blob set is a terrain set in "Match Corners and Sides" mode.

## Before a sprite is done

1. At its real size in the scene, not enlarged, it reads against the background.
2. The silhouette alone tells what it is and which way it looks.
3. Head, hands and weapon are a little too big; at 16 to 32 pixels real proportions vanish.
4. Neighbouring parts differ in colour or by one shade; at most 32 colours, fewer on small sprites.
5. Every clip loops without a jump and the feet stay on one line.
6. One part dominates, one line sweeps and the limbs are small. Three parts of equal size read
   as a doll.
7. Big areas are `flat` polygons in two or three shades placed by hand; automatic shading is for
   balls (a glove, a shoulder).
8. None of the base's grey masses is left: shapes, proportions, colours and gear are the game's own.
