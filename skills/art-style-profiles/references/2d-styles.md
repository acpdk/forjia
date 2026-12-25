# 2D styles: pixel art, illustrated 2D, vector and flat, faithful 8 and 16-bit console

Contents: pixel art · illustrated 2D · vector and flat · faithful 8 and 16-bit console.

How each stage of the pipeline changes for the 2D families. Budgets and capture checks are in
`assets/profiles.json`; this file says how to build the look.

## Pixel art

The look holds only while every pixel of the art lands on one screen pixel block. Everything
below protects that.

| Stage | What to do |
|---|---|
| Art | Prove the look in one composed scene first (`art-2d`, `pixel_scene.py`). Follow `art-2d` and its Codixel method: reference first, then pixelate, rig, animate. One base resolution and one tile size for the whole game. |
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
| Art | Draw at 2x the display size, or as vectors exported per resolution (`art-2d`: Inkscape, or its generators with `--style illustrated`, `cartoon`, `papercraft` or `noir`). One line weight per depth layer, written in the art direction. |
| Palette | 4 to 8 key colours from the style bible plus their tints; the material (paper grain, ink bleed) is a shared texture overlay, not repainted per asset. |
| Import | Linear filtering with mipmaps for scaled art; premultiplied alpha on soft edges to avoid dark halos. |
| Shaders | Only what the art direction asks for. A paper or brush overlay sits in screen space; when lines are meant to wobble, 8 to 12 changes a second (common practice). Neither is part of the family by default. |
| Lighting | Mostly drawn. A multiply layer for shadow areas and one additive layer for highlights keep it consistent. |
| Animation | Cut-out rigs (bones on drawn parts) or frame-by-frame on twos (12 drawings a second); squash and stretch on soft shapes. |
| UI | Drawn in the same material and line weight as the world, so menus look like part of the game. |
| Post | Light: a vignette or paper tint at most; no realistic bloom or depth of field. |
| Review | Value spread on captures; line weight read at the smallest supported screen. |

Mobile: thicken lines by about a third and simplify interior detail so shapes read on a small
screen (common practice).

## Vector and flat

Clean geometric shapes and flat fills: the look of many mobile, puzzle and casual games. It
reads instantly and scales to any screen, and it shows every sloppy curve and odd colour.

| Stage | What to do |
|---|---|
| Art | Prove the look in one composed scene first (`art-2d`, `vector_scene.py`), with one shape language: round, straight or tall. Build from primitives (circle, rounded rectangle, triangle) in a vector tool (`art-2d`: Inkscape, or its generators with `--style vector`). One corner radius scale and one stroke rule (one weight or none) for the whole game, written in the art direction. |
| Palette | 4 to 8 colours per screen from a game palette of 12 to 24; one colour reserved for what the player can touch (common practice). Shade with a second flat tone, never a gradient across a whole shape unless the art direction allows one. |
| Import | Vectors rasterised per resolution or kept as meshes; linear filtering, premultiplied alpha. Snap shapes to whole pixels at the base resolution so edges stay sharp. |
| Shaders | Few: flat colour, a soft drop shadow as an offset shape, a dissolve or wipe for transitions. |
| Lighting | None or flat: depth comes from overlap, offset shadows and value, not from lights. |
| Animation | Tweens with easing (ease out on entry, overshoot on pops), squash and stretch on soft shapes, short and snappy (0.15 to 0.3 s for UI motion, common practice). |
| UI | The same shapes and palette as the world; the UI is part of the look. |
| Post | None, or a subtle vignette. No bloom, grain or depth of field. |
| Review | Value spread; a grayscale capture where every interactive shape still reads; corner radius and stroke weight checked on a 200 % crop. |

## Faithful 8 and 16-bit console

Pixel art that keeps the real limits of one console generation, not only its feel. Pick one
machine profile in the art direction and keep every limit below; free pixel art is the
`pixel-art` family.

| Profile (traits, not a brand) | Screen | Colours | Sprites |
|---|---|---|---|
| 8-bit home console, mid-1980s | 256x240 (top and bottom rows often hidden) | 54 in the master palette; 4 background palettes and 4 sprite palettes of 3 colours plus a shared backdrop, 25 on screen; colour set per 16x16 area | 8x8 or 8x16, 64 in all, 8 per line |
| 8-bit handheld, monochrome | 160x144 | 4 shades of one tint | 8x8 or 8x16, 40 in all, 10 per line |
| 16-bit console with a 512-colour palette | 320x224 | 4 palettes of 16 (one transparent), 61 on screen | up to 32x32, 80 in all, 20 per line |
| 16-bit console with a 32,768-colour palette | 256x224 | 8 palettes of 16 for sprites, up to 256 on screen | 8x8 to 64x64, 128 in all, 32 per line |

| Stage | What to do |
|---|---|
| Art | Everything on 8x8 tiles; backgrounds as tile maps with reuse, metatiles of 16x16. Each sprite tile uses one palette. Plan sprites as tile assemblies, not free images (`art-2d`). |
| Palette | The profile's master palette only, split into the per-tile palettes above; write them in `docs/palettes/`. No colour outside them, ever. |
| Import and camera | As pixel art: nearest filtering, integer scale, pixel snapping, the profile's resolution as the base. |
| Shaders | Palette swaps and cycling, flashes by palette change, raster effects per line (wavy water, parallax strips). No alpha blending on 8-bit profiles: transparency by flicker or dithering. |
| Lighting | Painted; time of day by palette swap. |
| Animation | The era's counts: walk 2 to 4 frames on 8-bit, 6 to 8 on 16-bit; sprites flip instead of drawing both directions (common practice). |
| Code limits | A check in the game's debug build counts sprites per line and colours per tile against the profile; flicker on overflow is a choice written in the art direction. |
| UI | A tile font of 8x8, HUD on a fixed strip or window layer. |
| Post | None; a CRT or scanline filter as a player option only. |
| Review | `style_profile.py check` (grid and colour count; the art direction lowers the colour limit to the profile's); a capture at 1x beside the palette file. |

Mobile: the profile's resolution with whole-number scale and borders; never stretch.
