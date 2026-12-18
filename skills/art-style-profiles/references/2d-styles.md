# 2D styles: pixel art and illustrated 2D

How each stage of the pipeline changes for the two 2D families. Budgets and capture checks are in
`assets/profiles.json`; this file says how to build the look.

## Pixel art

The look holds only while every pixel of the art lands on one screen pixel block. Everything
below protects that.

| Stage | What to do |
|---|---|
| Art | Follow `art-2d` and its Codixel method: reference first, then pixelate, rig, animate. One base resolution and one tile size for the whole game. |
| Palette | One palette file for the game, 16 to 32 colours; every sprite, tile and UI piece uses only it. Shade by stepping hue as well as value (shadows cooler, lights warmer), not by darkening alone. |
| Outlines | Pick one rule and keep it: dark coloured outline, black outline, or none (selective outline). |
| Import | Nearest filtering, no mipmaps, no lossy compression. Godot: project `rendering/textures/canvas_textures/default_texture_filter` = Nearest. Unity: Filter Mode Point, Compression None. |
| Camera and scale | Render at the base resolution and scale by a whole number. Godot: stretch mode `viewport`, scale mode `integer`. Unity: Pixel Perfect Camera. Snap the camera and sprites to whole pixels. |
| Shaders | Keep effects on the pixel grid: palette swaps, flashes, dithered fades. A smooth blur, rotation or free scaling of a sprite breaks the grid; rotate by redrawing frames. |
| Lighting | Painted into the sprites. Dynamic 2D lights only with a stepped (banded) falloff quantised to the palette. |
| Animation | Few frames held for longer: idle 2 to 4 frames, walk or run 6 to 8, attacks with a held anticipation frame (common practice). No tweened rotation or scale on the sprite itself. |
| UI | A bitmap or pixel font at its native size or a whole multiple; panels as 9-slice sprites with margins on whole pixels (`ui-art-direction`). |
| Post | No anti-aliasing, no smooth bloom or film grain. A scanline or CRT filter only as a player option. |
| Review | `style_profile.py check` on captures (grid and colour count); a zoomed 400 % crop of the player and one tile. |

Mobile: choose the base resolution from the phone's short side so the scale stays whole on the
common screens, and letterbox the rest; never fall back to non-integer scaling.

## Illustrated 2D

Vector art, hand-drawn lines, cut paper, ink and paint: full-resolution drawings whose charm is
a visible material and a steady hand.

| Stage | What to do |
|---|---|
| Art | Draw at 2x the display size, or as vectors exported per resolution (`art-2d`, Inkscape). One line weight per depth layer, written in the art direction. |
| Palette | 4 to 8 key colours from the style bible plus their tints; the material (paper grain, ink bleed) is a shared texture overlay, not repainted per asset. |
| Import | Linear filtering with mipmaps for scaled art; premultiplied alpha on soft edges to avoid dark halos. |
| Shaders | Paper grain or brush overlay in screen space, a wobble ("boil") on lines at 8 to 12 changes a second for a hand-drawn feel (common practice). |
| Lighting | Mostly drawn. A multiply layer for shadow areas and one additive layer for highlights keep it consistent. |
| Animation | Cut-out rigs (bones on drawn parts) or frame-by-frame on twos (12 drawings a second); squash and stretch on soft shapes. |
| UI | Drawn in the same material and line weight as the world, so menus look like part of the game. |
| Post | Light: a vignette or paper tint at most; no realistic bloom or depth of field. |
| Review | Value spread on captures; line weight read at the smallest supported screen. |

Mobile: thicken lines by about a third and simplify interior detail so shapes read on a small
screen (common practice).
