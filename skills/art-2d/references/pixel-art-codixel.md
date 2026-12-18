# Pixel art with the Codixel method

Codixel (MIT, https://github.com/mankidev/codixel) is an Agent Skill that changes how an AI
makes pixel art: instead of inventing pixels, it starts from a reference image, pixelates it,
rigs it, animates it and checks each step with the user. ForjIA routes all pixel art through
this method and does not copy its code.

## The method

1. **Reference image first.** Ask the user for a reference they own or may use (photo, drawing,
   licensed asset, approved concept). No reference → ask for one before drawing anything.
2. **Pixelate.** Convert the reference to the target sprite size and palette. With a single
   image, pixelate before adding bones.
3. **Rig.** Split into parts and add bones so parts can move (arms, legs, head, tail).
4. **Animate.** Ask for the motion and the look ("realistic", "snappy"); build frames from the
   rig.
5. **Preview before game files.** Review frames one by one, then place the sprite in the scene
   next to everything else and check scale and readability. Only then write files into the
   game.
6. **Measure, do not eyeball.** Check sizes, palette counts, pivot positions and frame counts
   with tools (`sprite_check.py`, the palette rules below), not by looking.

## Fetching Codixel

Codixel is installed as a skill folder; its README gives:

```bash
git clone https://github.com/mankidev/codixel ~/.claude/skills/codixel
```

For other agents, clone it into that agent's skills folder instead (the folder `forjia install`
uses for ForjIA's skills). The repository has a `SKILL.md` and a `core/` folder; read its
`SKILL.md` before using it. Keep it as a separate clone so its MIT licence and updates stay
with it; do not vendor its files into the game or into ForjIA.

If Codixel is not installed, follow the six steps above with `pixel_sprite.py` sprite specs
(text grids and a fixed palette) and the checks below.

## Rules that keep pixel art clean

| Rule | Value |
|---|---|
| Scale | Integer only (×2, ×3, ×4...) from the base resolution |
| Palette | Fixed per game or per area; 16–32 colours for a cohesive look (common practice) |
| Outlines | One style per game (none, dark, coloured); same thickness everywhere |
| Anti-aliasing | Manual only, inside shapes; none against transparency |
| Pivot | Same pixel in every frame (feet at bottom centre) |
| Sub-pixel motion | Move whole pixels per frame unless the camera is pixel-snapped |
| Mixels | Never mix pixel sizes (a 2× sprite next to 1× tiles) |

## Measuring palette and size

- `sprite_check.py FRAMES_DIR --expect-count N` for sizes, transparency and counts.
- Palette count: `pixel_sprite.py` refuses a spec over its `max_colours`; for any other PNG,
  `magick in.png -unique-colors -format %w info:` prints the colour count, which must not
  exceed the style guide.
