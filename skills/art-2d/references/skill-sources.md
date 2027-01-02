# Sources of art-2d

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Inkscape 1.x command line: https://www.mankier.com/1/inkscape
- ImageMagick command line (`mogrify`, `montage`, `-remap`, `-filter point`): https://imagemagick.org/script/command-line-options.php
- PNG format (chunks, filter byte, RGBA colour type 6), used by `pixel_sprite.py`: https://www.w3.org/TR/png/
- Codixel (MIT): https://github.com/mankidev/codixel
- Hue-shifted ramps, coloured outlines, frames as functions of a pose, look and fix in rounds:
  also the practice of https://github.com/Gamezxz/pixel-art-studio (MIT); no code copied.
- Blob (47) and corner (16) autotile sets: https://www.redblobgames.com/articles/autotile/
- Rigby2D 0.6.2 (MIT or Apache-2.0): layers, AutoRig, command line, export and runtimes, read in its
  documentation and code on 2026-12-26, not run: https://github.com/jaisurya-dev-art/rigby2d
- agent-sprite-forge (MIT), read on 2026-12-27: the method of `cut_out.py` and `read_pixels.py`, and
  what its author saw image models do (`prompt-rules.md`, `pixel-looks.md`):
  https://github.com/0x0funky/agent-sprite-forge
- Wet Pixels (MIT), code read on 2027-01-02, not run: which mistakes of an animated sprite a script
  can find (loose pixels and holes, a part that changes, contacts of the feet) and keeping the
  artist's timing. No code copied: https://github.com/DeadInternetStudios/wet-pixels
- Aseprite file format, for `aseprite_timing.py`:
  https://github.com/aseprite/aseprite/blob/main/docs/ase-file-specs.md
- Godot `SpriteFrames`, the duration of a frame relative to the speed of its animation:
  https://docs.godotengine.org/en/stable/classes/class_spriteframes.html
- Last verified: 2027-01-02.
