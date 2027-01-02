# Motion checks and the artist's timing

`sprite_check.py` reads only the size of the files. `sprite_motion.py` looks at the pixels of every
frame. Run both on a sprite that moves. SHEET.json is the JSON of `sprite_kit.py`,
`pixel_sprite.py` or `aseprite_timing.py`; `specks` and `steady` also take a folder of frames or a
sheet with `--frame WxH`.

## Stray pixels: `specks`

`forjia run art-2d/sprite_motion.py specks SHEET.json [--clip CLIP]` lists the loose groups of one or
two pixels and the closed holes as small, with their place. They show as a flicker when they are in
some frames only. Look at each: a spark or a gap drawn on purpose stays, and `--allow N` says how many a
frame may have; fix the others in the source, not in the exported PNG.

## A part that must not change: `steady`

`forjia run art-2d/sprite_motion.py steady SHEET.json --clip CLIP --region X,Y,W,H --preview LOOK.png`
compares the region of the first frame with the same place in the others.

- Use it on what should stay the same drawing: a face, a badge, a body while only the arm moves.
  Choose a region that no moving part crosses.
- `--move N` lets the part travel up to N pixels as one piece, for a head that bobs: its path is in
  `moved`. Without it, any movement is a problem.
- `--budget N` accepts N different pixels, for a blink inside the region.
- The preview shows the first frame, the worst one and, in red, where they differ.

## Feet that do not slide: `feet`

`forjia run art-2d/sprite_motion.py feet SHEET.json --clip CLIP --speed PX_PER_S`. The speed is the one
in the game's code, in pixels of the sprite: metres per second times pixels per metre, or the
velocity divided by the scale of the sprite. Negative when the sprite faces left.

- `sprite_kit.py` writes where the feet are (`contacts`). For other art, look at the frames and give
  `--foot NAME=X,X,-,-` once per foot: its x in each frame, `-` in the air. Without it the script
  lists what touches the lowest row, as a help to read those places.
- A foot may slide one pixel, because each frame is drawn on whole pixels; for a smooth sprite built
  with `--scale N`, pass `--tolerance N`.
- It fails → `next` says what to do. `fits_speed` is the speed of the drawing: move at it, or play the
  clip at `fps_for_speed`. When no speed fits, the drawing is uneven: redraw the planted frames.
- When the speed changes in play, play the clip at `fps` × speed / `fits_speed`.
- It measures side views. In a view from the front or from above, look at the capture.

## Aseprite: `aseprite_timing.py`

A person's Aseprite file has a time for each frame and a tag for each action. Keep both.

- With the JSON that Aseprite exports beside the sheet (frames and tags):
  `forjia run art-2d/aseprite_timing.py EXPORT.json --out SHEET.json`.
- With the file and its sheet, every frame at full size in rows:
  `forjia run art-2d/aseprite_timing.py ART.aseprite --sheet SHEET.png --out SHEET.json`. It does not
  draw the layers: without an exported sheet, ask the person for one.

Each clip has `fps`, `holds` and `ms`. A frame is shown for hold / fps seconds.

| Engine | How to keep it |
|---|---|
| Godot | `SpriteFrames`: the clip's `fps` as the speed of the animation, and the hold as the `duration` of `add_frame` |
| ForjIA Engine | `cells` with each cell repeated as many times as its hold, and `ticks` for 1 / fps |
| Others | The time of each frame in `ms`, or repeat each frame as many times as its hold |
