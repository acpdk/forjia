# 2D tools and commands

Contents: generators, sprite specs, SVG and Inkscape, ImageMagick recipes, image APIs, what not to use.

Every tool here runs from the command line with no window, so an agent can make, export and fix
2D art alone, on a server too.

## Generators

| Need | Command | Then |
|---|---|---|
| A whole frame or parallax backdrop | `pixel_scene.py recipe NAME --out SPEC` or `vector_scene.py recipe ...`, edit, `build SPEC --out DIR --preview P.png` | Formats in the pixel scenes and vector scenes references |
| A character, creature or icon | `sprite_kit.py recipe NAME --out SPEC`, edit, `sprite_kit.py build SPEC --out DIR --preview P.png` | Format in the sprite kit spec reference |
| Ground, walls, water | `pixel_tiles.py KIND --out DIR --preview MAP.png` (`--set corners` for a dual grid, `--view side` for platforms) | `sprite_check.py DIR/KIND.png --frame 16x16 --tileset` |
| An explosion, slash, fire, smoke | `pixel_fx.py KIND --out DIR --preview P.png` | `--seed` for another one, `--colour` to match the element |

The last three take `--style vector|cartoon|illustrated|painterly|papercraft|silhouette|noir|16-bit|8-bit|handheld`
(or a style family of `art-style-profiles`) and `--scale` for the smooth ones; the default is pixel
art. The table of styles is in the sprite kit spec reference. A smooth tile set at `--scale 4` has
64 px tiles: `sprite_check.py ... --frame 64x64 --tileset`.

The last three take `--palette docs/style-bible.md`, which snaps every shade to the bible's colours; with
fewer than about 12 colours in the bible, leave it out and check with `forjia review palette`.

## Sprite specs (`pixel_sprite.py`)

One JSON file per sprite family under `art-source/`:

```json
{"palette": {".": null, "o": "#1a1c2c", "s": "#f4b41b", "w": "#f4f4f4"},
 "max_colours": 16,
 "frames": {"lantern_idle_0": ["..oo..", ".osso.", "oswwso", ".osso.", "..oo.."],
            "lantern_idle_1": ["..oo..", ".osso.", "osssso", ".osso.", "..oo.."]},
 "sheet": {"name": "lantern", "columns": 4}}
```

- One character per pixel; `null` is transparent. Keep the palette in one shared file and copy
  it into each spec, so every sprite uses the same colours.
- Draw the reference silhouette first (Codixel step 1), then frames as small edits of it, so the
  pivot and the outline stay put.
- `forjia run art-2d/pixel_sprite.py art-source/lantern.json --out art/sprites/lantern` writes each
  frame, `lantern.png` and `lantern.json` (frame rectangles); `--scale` only for previews, since
  the engine scales with nearest filtering.

## SVG and Inkscape

Write icons, UI frames and flat vector characters as SVG (a square `viewBox`, one `id` per
part, no text that needs translating). Export:

```text
forjia run art-2d/export_icons.py ui/icons/*.svg --sizes 32,64,128 --out art/ui/icons
inkscape in.svg --export-type=png --export-filename=out.png -w 512 -h 512
inkscape in.svg --export-id=hand --export-id-only --export-type=png --export-filename=hand.png
```

## ImageMagick recipes

| Task | Command |
|---|---|
| Resize pixel art without blur | `magick in.png -filter point -resize 400% out.png` |
| Batch resize into a folder | `magick mogrify -path out -resize 50% *.png` |
| Frames to a sheet | `magick montage f_*.png -tile 8x -geometry +0+0 -background none sheet.png` |
| Sheet to frames | `magick sheet.png -crop 32x32 +repage f_%02d.png` |
| Force the game palette | `magick in.png -dither None -remap palette.png out.png` |
| Count colours | `magick in.png -unique-colors -format %w info:` |
| Remove a flat background | not with ImageMagick: it leaves a rim; `forjia run art-2d/cut_out.py in.png --out out.png` |
| Fill colour under transparent pixels | `magick in.png -background "#3a2a1a" -alpha background out.png` |

## Image generation through an API

Only when the kickoff gave a key and a budget (`allowed` in the brief). Generate from the
approved reference, one image first; clean it with `cut_out.py` (painted) or `read_pixels.py`
(pixel art, `--palette docs/style-bible.md` for the game's colours), and record the tool and model in the
asset ledger (`ai_tool`). Never paste a person's or a studio's style name into a prompt.

## What not to use

Painting programs that need their own window (Krita, GIMP, Aseprite, LibreSprite's editor) and
add-ons that drive an open editor: an agent cannot use them without a person. Their files
(`.kra`, `.xcf`, `.ase`) from a person are fine as input; export them once and keep the PNG and
a sprite spec as the source of truth. For an Aseprite animation, `aseprite_timing.py` keeps the time
of each frame and the tags.
