---
name: art-2d
description: >
  Produces 2D game art with no editor window, all by command: whole layered scenes and parallax
  backgrounds in pixel art and vector, animated characters built from parts on bones, autotile
  terrain and effects in pixel art or ten more styles (cartoon, painterly, papercraft, noir, 8 and
  16-bit...), SVG icons and UI, batch edits, CC0 packs and optional image generation through an
  API, with generated pictures cut out and read on their real pixel grid; pixel art follows the
  reference-first Codixel method. Use when the user asks for sprites, a
  background, a character sheet, tiles, icons, a HUD or menu art. Not for laying out levels from
  tiles (use tilemaps) or 3D textures (use texture-painting).
---

# 2D art

Deliver 2D assets that are consistent with the art direction, exported at exact sizes with real
transparency, named per `asset-conventions`, and checked by script before they reach the
engine. Exports are always scripted so a change in the source file rebuilds every PNG.

## When to use

- The first picture of a 2D game (style proof), backgrounds, parallax layers, menu and key art.
- Character and enemy sprites, animation frames and sheets, effects frames.
- Tilesets for platformers, top-down and isometric games.
- UI art: buttons, panels, frames, icons, HUD elements, fonts as images.
- Pixel art of any kind.

**Not this skill:** placing tiles into levels (`tilemaps`), UI layout and flow (`ui-hud-design`,
`ui-hud-design`), 3D painting (`texture-painting`), the art direction itself
(`character-design`, style guide in `asset-production-plan`).

## Inputs

- `game.yaml`: `game.dims`, `game.art_style`, `engine.name`, `targets`, `host.gpu`
  (VRAM for local AI generation).
- Target display: base resolution (e.g. 320×180, 640×360, 1920×1080), pixels per unit, camera
  zoom. Read them from `.forjia/decisions.json` first; if missing, ask the pixel-size card.
- The asset plan list (names, frame counts, sizes), style guide, references.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open; for pixel art the reference card always comes first (Codixel method).
- The style family's profile for this stage: `docs/art-direction.md`, or `forjia run
  art-style-profiles/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which picture should the pixel art start from? | A reference you give me (keeps your idea exact) / One I find or generate for you to approve / Draw straight away without one (fastest, least control) | *Always*, before step 4, for pixel art |
| How big should the pixels look? | 320×180 screen with 16 px tiles (big, chunky pixels) / 640×360 screen with 32 px tiles (finer detail, more drawing work) / HD painted sprites, no visible pixels (like *Hollow Knight*) | *Taste.* *Always*, before step 1, when not set in `game.yaml`; show a small mock-up of each |
| Which colours? | One small fixed palette for the whole game (most consistent) / A palette per area or world / Free colours per asset (most freedom, harder to keep consistent) | *Taste.* Before step 1; show the palettes as swatches |
| Who makes the art? | Drawn by the agent as pixel grids or SVG (original, consistent, no cost) / Free CC0 packs plus a few custom sprites (fastest, less unique) / Generated through an image API from an approved reference (needs a key and a budget, asked at kickoff) | Before step 3 |
| How smooth should animations be? | Fewer frames: idle 4, walk 6, attack 4 (snappy, quicker to make) / More frames: idle 8, run 8, attack 6 (smoother, more drawing work) | *Taste.* Before step 5, when sprites animate; show a test loop when cheap |

## Workflow

1. **Fix the technical frame**: ask the pixel-size and colours cards (Decision points), then set
   base resolution, tile or sprite size, pixels per unit, palette, filtering (nearest for pixel art,
   linear otherwise). Write it in the style guide.
2. **Prove the style in one scene before making the set**: compose one full frame with the hero, an
   enemy, the ground, a landmark and the backdrop, with `pixel_scene.py` ([pixel
   scenes](references/pixel-scenes.md)) or `vector_scene.py` ([vector
   scenes](references/vector-scenes.md)). Look at it at full size, write the weakest thing and its
   fix, build again, up to about six rounds. What the image shows decides the technique for each
   kind of asset: generated, drawn by hand as shapes, or a free pack. The scene's colours and shape
   language go into the style guide, and every later asset is compared with it.
3. **Choose the tool**: ask the who-makes-the-art card, then pick with
   [tools and commands](references/tools-and-commands.md): `sprite_kit.py` for anything that moves
   and for shaded icons, `pixel_tiles.py` for terrain, `pixel_fx.py` for effects,
   `pixel_sprite.py` for small sprites drawn pixel by pixel and for retouching; Rigby2D for
   painted or vector characters drawn in layers, with many clips ([layered
   rigs](references/layered-rigs.md)); SVG written by the agent and exported with Inkscape for icons, UI shapes and
   flat vector characters; ImageMagick for batch fixes on many files; `free-assets` for CC0
   packs. Every tool runs without a window, so a one-shot run never waits on a person.
   The generators draw pixel art by default; for any other look pass `--style` with the game's
   `style_family` ([art styles](references/sprite-kit-spec.md)) on characters, terrain and effects.
4. **Pixel art → Codixel method** ([pixel art](references/pixel-art-codixel.md)): ask the reference
   card first, pixelate, rig, animate, preview in context before writing game files, measure instead
   of eyeballing. Use the Codixel skill if installed.
5. **Author with export in mind**: one source file per asset family (a sprite spec `.json` with
   its palette and frames, or an `.svg` with one `id` per part), kept under `art-source/`, sprites
   on a fixed canvas with the pivot at the same pixel in every frame (feet at the bottom centre).
   Set frame counts from the animation-smoothness card.
6. **Export by command, never by hand**:
   - Characters, creatures, icons: `forjia run art-2d/sprite_kit.py recipe biped --out
     art-source/hero.kit.json` (a grey base with the right joints, no design), draw the game's own shapes on it with [the spec
     format](references/sprite-kit-spec.md), then `sprite_kit.py build art-source/hero.kit.json
     --out art/sprites/hero --palette docs/style-bible.md --preview hero.png`. Look at the
     preview, fix the spec, repeat two or three rounds. `--grid` gives text grids to retouch.
   - Scenes: `forjia run art-2d/pixel_scene.py build art-source/level1.scene.json --out
     art/scenes/level1 --preview level1.png`, or `vector_scene.py build ... --png`: one image per
     parallax layer and a `scene.json` with their scroll factors.
   - Terrain: `forjia run art-2d/pixel_tiles.py grass --view side --body dirt --out
     art/tiles/ground --palette docs/style-bible.md --preview map.png` (47 autotiles and a JSON
     with their masks).
   - Effects: `forjia run art-2d/pixel_fx.py explosion --size 48 --out art/fx/explosion
     --preview fx.png`; ten kinds, `list` shows them.
   - Pixel sprites and sheets: `forjia run art-2d/pixel_sprite.py art-source/hero.json
     --out art/sprites/hero --scale 1` (frames, plus `hero.png` and `hero.json` when the spec has
     a `sheet`).
   - Inkscape icons: `forjia run art-2d/export_icons.py ui/icons/*.svg --sizes 32,64 --out art/ui/icons`.
   - Generated pictures ([generated pictures](references/generated-pictures.md)): `forjia run
     art-2d/cut_out.py picture.png --out art/sprites/ID.png --trim --preview look.png`
     for painted art, `read_pixels.py picture.png --out art/sprites/ID.png --preview look.png` for
     pixel art. Look at the preview, on its three grounds.
   - Batch edits: `magick mogrify -path out -resize 50% -filter point *.png` (nearest for pixel
     art); sheets from loose frames: `magick montage frames/*.png -tile 8x -geometry +0+0
     -background none sheet.png`.
7. **Check** every output:
   `forjia run art-2d/sprite_check.py art/sprites/hero/run --expect-count 8` for
   frames, `... sheet.png --frame 32x32` for sheets, `... tiles.png --frame 16x16 --tileset --opaque`
   for ground tiles. Then `forjia asset check art/sprites --strict`.
   An animated sprite also passes `sprite_motion.py` ([motion
   checks](references/motion-checks.md)): `specks` (stray pixels), `steady` (a part that must not
   change) and `feet` (planted feet against the speed of the game).
8. **Preview in context** before calling it done: import (`forjia engine asset.import`) and
   `forjia engine capture` a test scene at the real camera zoom, or compose a mock-up over a
   game background. Describe the PNG: readable silhouette, correct scale against the player.
9. **Hand off**: tiles to `tilemaps`, animations to the engine skill, UI to the UI skill; `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Pixel art base resolution | 320×180 or 640×360, integer-scaled to 1920×1080 (×6 / ×3) | arithmetic: integer scale avoids uneven pixels |
| Pixel art tile size | 16×16 (or 32×32 for more detail) | common practice |
| Pixel art character | 16–32 px tall at 16 px tiles | common practice |
| HD sprite size | Authored at 2× the on-screen size, exported at 1× and 2× | common practice |
| Filtering | Nearest for pixel art; linear with mipmaps off for UI | engine import settings |
| Icon sizes | 32, 64, 128 px square | common practice |
| Frame counts | Idle 4–8, walk/run 6–8, attack 4–6, hit 2–3 at 8–12 fps | common practice |
| Transparency | Real alpha channel, straight (not premultiplied), no checkerboard | `sprite_check.py` |
| Sheet layout | Uniform grid, no spacing, frames left to right; JSON data next to it | `pixel_sprite.py` output |
| Image generation | Only through an API whose key and budget were given at kickoff, or a recommended service the person connected (`account-services`); from the approved reference; result cleaned with `cut_out.py` or `read_pixels.py` and brought to the palette | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | CC0 packs plus a few custom sprites; one palette; check sizes with `sprite_check.py`. |
| indie | Style guide, palette and one approved hero sprite before the set; scripted exports; preview in context. |
| aa | Source files under Git LFS, export pipeline in CI, animation review at game speed, UI kit with states (normal, hover, pressed, disabled) and scale variants. |
| aaa | Art bible, outsourcing specs per asset type, automated sheet and atlas builds, per-platform resolutions, localisation-ready UI art (no text baked into images), second reviewer. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Frames consistent | `sprite_check.py DIR --expect-count N` | exit 0 |
| No stray pixels | `sprite_motion.py specks SHEET.json` | exit 0, with `--allow` only for specks drawn on purpose |
| Feet do not slide | `sprite_motion.py feet SHEET.json --clip CLIP --speed PX_PER_S` for each walk and run in side view | exit 0 at the speed in the game's code |
| Sheets and tilesets divide | `sprite_check.py SHEET --frame WxH [--spacing --margin]` | exit 0 |
| Icons at exact size | `export_icons.py ...` | exit 0, no problems |
| One frame proves the style | `pixel_scene.py build` or `vector_scene.py build` with `--preview` | exit 0; the last critique round found no broken shape, light or depth |
| Files valid | `forjia asset check DIR --strict` | exit 0 |
| Reads in game | `forjia engine capture` at gameplay zoom | silhouette readable against the background; scale right next to the player |
| Licence | asset plan entry | source and licence (and AI tool, if any) recorded |

## Gotchas

- **A grey doll in the game** → a base was built with its placeholder masses → draw every part from the
  character sheet: silhouette, proportions, palette and gear.
- **Every style looks like the same drawing with a filter** → one spec built with several `--style`
  → draw new shapes and proportions for the style; `--style` only sets line, tones and texture.
- **Good sprites, poor screen** → assets made one by one on a flat colour → step 2: one composed
  scene first, then the set.
- **A jump or a hop goes too high** → height in the clip and in the physics → `sprite_kit.py` jump
  frames stay in place; the game moves the body.
- **Terrain, hero and effects look like three games** → different `--style` or `--scale` → one of
  each for the whole game, written in the style guide.
- **Sprite jitters while animating** → pivot or canvas size changes between frames → fixed
  canvas, same pivot pixel; `sprite_check.py` flags different frame sizes.
- **Feet slide on the ground** → the speed in the code and the stride of the drawing were chosen
  apart → `sprite_motion.py feet` gives the speed that the drawing fits; change one of the two.
- **The artist's animation lost its rhythm** → its frames were played at one even speed →
  `aseprite_timing.py` keeps the time of each frame and the tags.
- **Blurry pixel art** → linear filtering, mipmaps or non-integer scale → nearest filtering,
  integer scale, no mipmaps (engine import).
- **Grey/white fringe around sprites** → colour under transparent pixels bleeds with filtering
  → export with straight alpha and fill transparent RGB with the edge colour (ImageMagick
  `-alpha extract` and dilation in the tools reference), or use nearest filtering.
- **"Transparent" background is a checkerboard** → generated or screenshotted image →
  `sprite_check.py` reports no alpha; generate it again on one flat strong colour and use
  `cut_out.py`, or redraw it as a sprite spec.
- **A rim of the background colour around a generated figure** → a colour was made transparent and
  the mixed edge pixels stayed → `cut_out.py`, which takes the background out of each edge pixel.
- **Generated pixel art turns to mud when resized** → its squares are uneven and on no exact grid →
  `read_pixels.py`, never a resize.
- **Tiles show lines between them** → tile bleeding with filtering or atlas without padding →
  add 1–2 px extruded padding (`--spacing`/`--margin` in Tiled) or nearest filtering.
- **A flat picture cannot be rigged** → the parts behind others were never drawn → make the character
  in layers from the start, with overlap at the joints ([layered
  rigs](references/layered-rigs.md)).
- **Text baked into UI art** → cannot be localised → keep text in the engine's UI labels.
- **Open questions like "what look do you want?"** → a non-expert stalls → ask a card with concrete
  sizes, palettes or example games, plus "Other" for their own idea.
- **AI generation drifts in style** → unrelated prompts → generate from the approved reference
  (image-to-image) and quantise to the palette (`magick in.png -remap palette.png out.png`).
- **A tool opens a window and the run stalls** → a GUI editor was chosen → use only the
  commands in the tools reference; none needs a screen.

## Resources

- [tools and commands](references/tools-and-commands.md): read at steps 3 and 6 (sprite specs,
  SVG for Inkscape, ImageMagick recipes, image APIs).
- [pixel art](references/pixel-art-codixel.md): read for any pixel art (Codixel method, how
  to fetch it, palette and scale rules).
- [pixel scenes](references/pixel-scenes.md) and [vector scenes](references/vector-scenes.md): read
  at step 2, the one that matches the style. Formats, composition, the critique loop.
- `scripts/pixel_scene.py`, `scripts/vector_scene.py`: `list`, `recipe`, `build`; a grey depth
  plan each, with no place in it. The vector PNG files need a browser.
- `scripts/pixel_canvas.py`, `scene_back.py`, `scene_front.py`, `vector_shapes.py`: their drawing
  code; not run alone.
- `scripts/sprite_check.py`: frames, sheets and tilesets; header-only, instant.
- [motion checks](references/motion-checks.md): read at step 7 for a sprite that moves, and when the
  person brings an Aseprite file. `scripts/sprite_motion.py` (needs Pillow) and
  `scripts/aseprite_timing.py`.
- `scripts/export_icons.py`: SVG to PNG at several sizes through Inkscape, with size check.
- `scripts/sprite_kit.py`: animated characters, creatures and icons from parts and bones, with a
  neutral base per rig in `assets/recipes/`; `list`, `recipe`, `build`.
- [sprite kit spec](references/sprite-kit-spec.md): shapes, shading, bones, clips and the look
  checklist. Read before writing or changing a kit spec.
- [layered rigs](references/layered-rigs.md): bones, meshes and IK on layered pictures with Rigby2D,
  and its runtimes per engine. Read before animating a painted or vector character.
- `scripts/sprite_styles.py`: the art styles behind `--style`; not run alone.
- `scripts/pixel_tiles.py`: nine terrains as 47-tile blob, 16-tile corner or plain sets.
- `scripts/pixel_fx.py`: ten effects as frames and a sheet.
- `scripts/pixel_sprite.py`: text grids and a palette to PNG frames and a sheet with its JSON.
- [generated pictures](references/generated-pictures.md): read before generating a sprite with an
  image model, or when the person brings one.
- `scripts/cut_out.py`, `scripts/read_pixels.py`: generated picture to clean sprite; need Pillow
  (`uv run` installs it).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `animation`: timing and posing of the frames.
- Engine skills: sprite import, filtering, atlases.
