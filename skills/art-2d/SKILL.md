---
name: art-2d
description: >
  Produces 2D game art with open tools and scripted exports: sprites and animation frames,
  tilesets, UI art and icons, using Krita (Python API, Batch Exporter, optional local AI
  diffusion), GIMP 3 batch processing, Inkscape for vector icons and LibreSprite for pixel
  animation; pixel art follows the reference-first Codixel method. Use when the user asks for
  sprites, a character sheet, tiles, icons, a HUD or menu art. Not for laying out levels from
  tiles (use tilemaps) or 3D textures (use texture-painting).
---

# 2D art

Deliver 2D assets that are consistent with the art direction, exported at exact sizes with real
transparency, named per `asset-conventions`, and checked by script before they reach the
engine. Exports are always scripted so a change in the source file rebuilds every PNG.

## When to use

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

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which picture should the pixel art start from? | A reference you give me (keeps your idea exact) / One I find or generate for you to approve / Draw straight away without one (fastest, least control) | *Always*, before step 3, for pixel art |
| How big should the pixels look? | 320×180 screen with 16 px tiles (big, chunky pixels) / 640×360 screen with 32 px tiles (finer detail, more drawing work) / HD painted sprites, no visible pixels (like *Hollow Knight*) | *Always*, before step 1, when not set in `game.yaml`; show a small mock-up of each |
| Which colours? | One small fixed palette for the whole game (most consistent) / A palette per area or world / Free colours per asset (most freedom, harder to keep consistent) | Before step 1; show the palettes as swatches |
| Who makes the art? | Drawn here by hand in Krita or LibreSprite (full control) / Free CC0 packs plus a few custom sprites (fastest, less unique) / Local AI generation from an approved reference (needs an NVIDIA GPU with ≥ 6 GB VRAM, or its cloud option) | Before step 2 |
| How smooth should animations be? | Fewer frames: idle 4, walk 6, attack 4 (snappy, quicker to make) / More frames: idle 8, run 8, attack 6 (smoother, more drawing work) | Before step 4, when sprites animate; show a test loop when cheap |

## Workflow

1. **Fix the technical frame**: ask the pixel-size and colours cards (Decision points), then set
   base resolution, tile or sprite size, pixels per unit, palette, filtering (nearest for pixel art,
   linear otherwise). Write it in the style guide.
2. **Choose the tool**: ask the who-makes-the-art card, then pick with
   [tools and commands](references/tools-and-commands.md): Krita for painted sprites, illustrations,
   UI art; Inkscape for vector icons and UI shapes; LibreSprite for frame-by-frame pixel animation;
   GIMP 3 for batch fixes on many files.
3. **Pixel art → Codixel method** ([pixel art](references/pixel-art-codixel.md)): ask the reference
   card first, pixelate, rig, animate, preview in context before writing game files, measure instead
   of eyeballing. Use the Codixel skill if installed.
4. **Author with export in mind**: one source file per asset family (`.kra`, `.svg`, `.ase`),
   layers named for export (Krita Batch Exporter tags such as `Hero_idle e=png s=100`), sprites
   on a fixed canvas with the pivot at the same pixel in every frame (feet at the bottom centre).
   Set frame counts from the animation-smoothness card.
5. **Export by command, never by hand**:
   - Krita single image: `krita --export --export-filename out.png in.kra`; animation frames:
     `krita --export-sequence --export-filename frames/run_.png run.kra`.
   - Inkscape icons: `python skills/art-2d/scripts/export_icons.py ui/icons/*.svg --sizes 32,64 --out art/ui/icons`.
   - LibreSprite sheet: `libresprite -b run.ase --sheet run_sheet.png --data run_sheet.json --sheet-pack`.
   - GIMP batch (resize, convert many files): Batcher command in the tools reference.
6. **Check** every output:
   `python skills/art-2d/scripts/sprite_check.py art/sprites/hero/run --expect-count 8` for
   frames, `... sheet.png --frame 32x32` for sheets, `... tiles.png --frame 16x16 --tileset --opaque`
   for ground tiles. Then `forjia asset check art/sprites --strict`.
7. **Preview in context** before calling it done: import (`forjia engine asset.import`) and
   `forjia engine capture` a test scene at the real camera zoom, or compose a mock-up over a
   game background. Describe the PNG: readable silhouette, correct scale against the player.
8. **Hand off**: tiles to `tilemaps`, animations to the engine skill, UI to the UI skill; `verify`.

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
| Sheet layout | Uniform grid, no spacing, frames left to right; JSON data next to it | LibreSprite/Krita exports |
| Local AI generation | krita-ai-diffusion, NVIDIA GPU with ≥ 6 GB VRAM recommended; otherwise its cloud option | krita-ai-diffusion README |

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
| Sheets and tilesets divide | `sprite_check.py SHEET --frame WxH [--spacing --margin]` | exit 0 |
| Icons at exact size | `export_icons.py ...` | exit 0, no problems |
| Files valid | `forjia asset check DIR --strict` | exit 0 |
| Reads in game | `forjia engine capture` at gameplay zoom | silhouette readable against the background; scale right next to the player |
| Licence | asset plan entry | source and licence (and AI tool, if any) recorded |

## Gotchas

- **Sprite jitters while animating** → pivot or canvas size changes between frames → fixed
  canvas, same pivot pixel; `sprite_check.py` flags different frame sizes.
- **Blurry pixel art** → linear filtering, mipmaps or non-integer scale → nearest filtering,
  integer scale, no mipmaps (engine import).
- **Grey/white fringe around sprites** → colour under transparent pixels bleeds with filtering
  → export with straight alpha and fill transparent RGB with the edge colour (Krita/GIMP
  "remove colour from alpha" or dilation), or use nearest filtering.
- **"Transparent" background is a checkerboard** → generated or screenshotted image →
  `sprite_check.py` reports no alpha; remove the background in Krita/GIMP and re-export.
- **Tiles show lines between them** → tile bleeding with filtering or atlas without padding →
  add 1–2 px extruded padding (`--spacing`/`--margin` in Tiled) or nearest filtering.
- **Text baked into UI art** → cannot be localised → keep text in the engine's UI labels.
- **Open questions like "what look do you want?"** → a non-expert stalls → ask a card with concrete
  sizes, palettes or example games, plus "Other" for their own idea.
- **AI generation drifts in style** → unrelated prompts → generate from the approved reference
  (img2img/ControlNet in krita-ai-diffusion) and keep the palette fixed.

## Explain to the user

"I set the exact pixel sizes first, then drew or generated the art in that frame, and exported
everything with commands so we can change a source file and rebuild all images at once. A
checker confirmed every frame has the same size and real transparency, and here is how it
looks in the game at its real size."

## Resources

- [tools and commands](references/tools-and-commands.md): read at steps 2 and 5 (Krita CLI and
  Python, Batch Exporter tags, krita-ai-diffusion, GIMP 3 + Batcher, Inkscape, LibreSprite).
- [pixel art](references/pixel-art-codixel.md): read for any pixel art (Codixel method, how
  to fetch it, palette and scale rules).
- `scripts/sprite_check.py`: frames, sheets and tilesets; header-only, instant.
- `scripts/export_icons.py`: SVG to PNG at several sizes through Inkscape, with size check.

## Related skills

- `tilemaps`: tile size, collision and building levels from these tilesets.
- `animation`: timing and posing of the frames.
- `character-design`: silhouettes and shape language.
- `asset-conventions`: names and folders. `asset-production-plan`: the list and the style guide.
- Engine skills: sprite import, filtering, atlases.
- `decision-cards`: how every question here is asked.

## Sources

- Krita command line (`--export`, `--export-sequence`, `--export-filename`): `KisApplicationArguments.cpp` in https://github.com/KDE/krita
- Krita Batch Exporter (layer tags `e=`, `s=`, `p=`, `m=`, `t=`; pre-installed since Krita 4.4.0): https://github.com/GDQuest/krita-batch-exporter
- krita-ai-diffusion (GPL-3.0, ComfyUI backend, ≥ 6 GB VRAM recommended locally, cloud option): https://github.com/Acly/krita-ai-diffusion
- GIMP 3 batch with Batcher: https://kamilburda.github.io/batcher/docs/running-via-command-line
- Inkscape 1.x command line: https://www.mankier.com/1/inkscape
- LibreSprite (GPL-2.0; CLI options `--batch`, `--sheet`, `--data`, `--sheet-pack`, `--frame-tag`, `--scale`): `src/app/app_options.cpp` in https://github.com/LibreSprite/LibreSprite
- Codixel (MIT): https://github.com/mankidev/codixel
- Last verified: 2026-12.
