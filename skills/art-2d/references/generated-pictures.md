# Generated pictures into sprites

An image model gives a picture, not a sprite: its background is almost flat, its edges are mixed with
that background, and its "pixels" are painted squares of uneven size. This page is about asking for a
picture that can be cleaned, and cleaning it. What the figure looks like comes from the style bible.

## Ask for a picture that can be cleaned

- **One figure per picture**, whole, with empty margin on every side. A limb cut by the edge cannot be
  recovered.
- **One flat background of a strong colour that the figure does not wear**: magenta `#FF00FF`, green
  `#00FF00` or blue `#0000FF`. A purple or pink figure needs green; a green one, magenta. White or grey
  hides the light edges and leaves the gaps between arm and body filled.
- **No shadow, ground, glow or see-through part** in the picture. The engine adds them, and a glow
  mixed with the background cannot be separated.
- **Do not ask for transparency** unless the tool has a real option for it: a model may paint a
  checkerboard.
- **Do not trust a size or a grid said in words.** The model does not place pixels; the grid is
  measured afterwards. A generator made for pixel art, which returns the real size, needs no reading
  (`account-services`).
- **Fix one flaw by editing, not by asking again.** Give the approved picture as the reference, say
  that everything stays, and name the one change. A new request changes the whole figure.
- **The same figure again** (another view, another pose) starts from the approved picture as the
  reference, never from the words alone.

## Clean it

| The picture is | Command | Gives |
|---|---|---|
| Painted, drawn, smooth | `uv run scripts/cut_out.py picture.png --out ID.png --trim --preview look.png` | The figure with soft edges and no background colour in them |
| Pixel art | `uv run scripts/read_pixels.py picture.png --out ID.png --preview look.png` | One pixel for each painted square, hard edges, at most 32 colours |

- Keep the generated picture in `art-source/`; both scripts refuse to write over it.
- `cut_out.py` keeps the canvas without `--trim`: use it so for frames that share a pivot.
- `read_pixels.py` takes `--palette docs/style-bible.md` to use only the game's colours, and
  `--colours N` for another limit: raise it when two dark materials come out as one. It also reads a picture that is already transparent.
- `read_pixels.py` reads a figure, not a whole scene (sky, ground, room): the sky would go as
  background. It refuses the picture with exit 2 when less than 80% of the border is one colour. For
  a figure that covers much of the border, give `--key` with the background colour. A scene is drawn
  in layers instead (`pixel_scene.py`), and generated figures are read one by one.
- The sprite's height is what the model painted. When it is not the height of the plan, generate
  again with bigger or smaller squares; resizing breaks the pixels.

## Read the answer

| Field | Meaning |
|---|---|
| `warnings` | Read them first: a figure that wears the background colour, that touches the edge, or a doubtful grid |
| `border_flat` | Share of the border that is background; under 0.98 something touches the edge or stains it |
| `figure_near_key` | Share of the figure close to the background colour; when it warns, generate on another colour |
| `cell`, `on_grid`, `purity` | Size of the painted squares, how well the lines fit the edges, how clean each square is |
| `doubtful` (exit 1) | The grid is probably wrong: count the squares across the figure, divide its width by them and give `--cell` |

Then look at the preview beside the generated picture. The numbers do not see a lost eye, a broken
outline or a missing finger. A rim shows on only one of the three grounds.
