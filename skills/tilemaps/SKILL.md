---
name: tilemaps
description: >
  Builds 2D tile-based levels in Tiled (or LDtk) and gets them into the engine: tile size,
  layers, autotiling with terrain sets, collision on tiles and object layers, chunked rooms,
  scripted export from the command line (headless with Xvfb on Linux) including the Godot 4
  scene format. Use when the user asks for a tilemap, a 2D level, a dungeon map, platformer
  rooms, "the tiles have gaps" or "collision is wrong". Not for level design decisions (use
  level-design) or drawing the tiles (use art-2d).
---

# Tilemaps

Deliver tile maps that open cleanly in the engine: right tile size, named layers, collision
that matches the art, entities placed as objects, rooms sized to load fast, all exported by
command from source files kept in the repository.

## When to use

- Platformer, top-down, metroidvania, roguelike and puzzle levels built from tiles.
- Setting up a tileset with terrains (autotiling), animated tiles and collision shapes.
- Exporting maps to Godot 4, JSON for Unity or custom engines, or Lua.
- Fixing gaps between tiles, wrong collision or slow loading of big maps.

**Not this skill:** what the level should contain and how it plays (`level-design`), drawing
tiles (`art-2d`), procedural generation algorithms (`procedural-gen` upstream), engine code that
reads the map (engine skills, `godot-tilemap`, `unity-tilemap-2d` upstream).

## Inputs

- `game.yaml`: `game.dims` (2d), `engine.name`, `game.scope`, base resolution in the style guide.
- The tileset PNG(s) from `art-2d`, checked with `sprite_check.py --tileset`.
- The level layout from `level-design` (paper map, beats, gates). Pick the editor and settings
  from the Defaults; ask nothing technical.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the world be split? | Rooms of one to a few screens, with a transition between them (like *Celeste*) / One connected world loaded in chunks, scrolling freely (like *Terraria*) / One small single map (fine for a jam) | *Always*, before step 3, when `level-design` has not decided it |
| What kinds of ground does the game need? | Solid ground and walls only (simplest) / Plus one-way platforms and slopes / Plus special surfaces such as ice or damaging tiles | Before step 2 |
| How many maps in this pass? | One test room to check the tiles and collision / The rooms of the first area / Every room on the layout | Before step 3 |

## Workflow

1. **Pick the editor.** Tiled by default (scriptable, CLI export, Godot 4 exporter built in).
   LDtk when the user prefers its auto-layer rules or a world view of linked rooms; see
   [editors](references/editors.md).
2. **Set up the tileset** once in a `.tsx` file next to its PNG: tile size, spacing/margin to match
   the PNG (`sprite_check.py TILESET.png --frame 16x16 --tileset --spacing N --margin N` passes),
   terrain sets for autotiling, collision shapes per tile in the Tile Collision Editor, tile
   properties the game needs (`damage`, `surface: ice`) from the kinds-of-ground card.
3. **Create maps** per room or area as the split and count cards say
   (`levels/<area>_<room>.tmx`), fixed size, with the layer stack from Defaults. Draw ground with
   the terrain brush, not tile by tile.
4. **Place entities** (player start, enemies, pickups, doors, triggers) as objects in an object
   layer with a `type`/class and properties, never as tiles.
5. **Check the map.** `python skills/tilemaps/scripts/tmx_check.py levels/*.tmx` (tile sizes,
   missing tilesets or images, unknown tile ids, collision present, size). Add
   `--require-layers ground,collision,entities` to enforce the project's stack.
6. **Export.**
   `python skills/tilemaps/scripts/tiled_export.py levels/*.tmx --out game/levels --format tscn`
   for Godot 4 (the map's folder tree must sit inside the Godot project so `res://` paths
   resolve); `--format json` for Unity or custom loaders. Headless Linux uses `xvfb-run`
   automatically.
7. **Import and look.** `forjia engine asset.import` (if the engine needs it), then
   `forjia engine capture --scene <level scene>`; check tiles line up, no gaps, collision layer
   matches walls (enable collision debug drawing in the engine), entities are where placed.
8. **Hand off** to `level-design` for playtests and to the engine skill for loading rooms; `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Tile size | 16×16 pixel art, 32×32 detailed pixel art, 64–128 HD | common practice; match `art-2d` |
| Map format in the repo | `.tmx` (XML) with external `.tsx` tilesets | readable diffs; `tmx_check.py` reads it |
| Layer stack (bottom to top) | `background`, `ground`, `decor`, `collision` (tile or object layer), `entities` (objects), `foreground` | common practice |
| Collision | Per-tile shapes in the tileset; extra object shapes for slopes and one-way platforms | Tiled Tile Collision Editor |
| Room size | One screen to a few screens (e.g. 40×23 tiles at 16 px for 640×360) | common practice |
| Split threshold | Over 65,536 cells (256×256) per map → split into rooms or chunks | `tmx_check.py` default, common practice |
| Autotiling | Terrain sets (corner or edge sets, "Wang" in Tiled's file format) | Tiled manual |
| Tile padding in atlases | 1–2 px extruded margin when the engine filters linearly | common practice |
| Godot 4 export | `tiled --export-map tscn`; TileSet saved to `.tres` via map property `tilesetResPath` when shared | Tiled manual, Godot 4 export |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One tileset, a few maps, collision by tile; export by command. |
| indie | Terrain sets, object layers with typed entities, `tmx_check.py` on every map, rooms with transitions. |
| aa | Custom types shared via a Tiled project file, JS extensions for project-specific checks or exports, world files linking rooms, export in CI. |
| aaa | Tilemaps are rare at this tier; when used: streaming chunks, localisation of map text, automated playable checks per room (reachability), editor tooling maintained by tools programmers. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Tileset divides cleanly | `sprite_check.py TILESET.png --frame WxH --tileset ...` | exit 0 |
| Maps valid | `tmx_check.py levels/*.tmx [--require-layers ...]` | exit 0 |
| Export written | `tiled_export.py ... --out DIR` | exit 0, every file listed |
| In engine | `forjia engine capture` | tiles aligned, no seams, entities in place (describe the PNG) |
| Collision | engine run with collision debug, or a test that walks the player across | player stands on ground, stops at walls, no snagging on tile edges |

## Gotchas

- **Thin lines between tiles** → linear filtering or sub-pixel camera position samples the
  neighbour tile → nearest filtering for pixel art, pixel-snapped camera, extruded tile margins.
- **Player snags on flat ground** → one collision box per tile creates internal edges → merge
  collision into larger shapes (Godot TileMap physics merges per quadrant; or draw object
  rectangles for long floors).
- **Export works on desktop, fails on CI** → Tiled needs an X server even headless → the script
  wraps it in `xvfb-run -a`; install `xvfb` on the CI image.
- **Godot export has wrong `res://` paths** → the map or tileset image is outside the Godot
  project tree → keep `levels/` and tileset PNGs inside the project; the exporter looks for the
  `project.godot` folder up to two levels above.
- **Flipped or rotated tiles wrong in Godot 4.0/4.1** → those versions need alternates → use
  Godot 4.2+, or set `exportAlternates` on the tileset (deprecated since Tiled 1.11).
- **Enemies drawn as tiles** → no data, cannot be scripted → objects with a type in an object layer.
- **Open question "how should levels be built?"** → a non-expert stalls → ask the split card with
  concrete options and example games, plus "Other".
- **Huge single map loads slowly** → everything in one file → split into rooms; `tmx_check.py` warns.
- **Tile ids belong to no tileset** → a tileset was removed or reordered → re-add it or use
  Map > Replace Tileset; `tmx_check.py` lists the ids.

## Explain to the user

"I built the level from tiles in Tiled, a free map editor, with the walls marked as solid and
the enemies and pickups placed as objects the game can read. A checker confirmed the map has
no broken tiles, and the export command turns it into a scene the engine loads directly. Here
is a screenshot from the game."

## Resources

- [editors](references/editors.md): read at steps 1–4 (Tiled terrain sets, collision, object
  types, JS extensions and the Godot 4 exporter's properties; LDtk as alternative).
- `scripts/tmx_check.py`: step 5; `--require-layers`, `--max-tiles`, `--json`.
- `scripts/tiled_export.py`: step 6; `--format`, `--tileset`, `--embed-tilesets`, `--dry-run`.

## Related skills

- `level-design`: layout, pacing, guidance, gating.
- `art-2d`: tilesets and their checks.
- Engine skills: TileMap/Tilemap nodes, loading rooms, physics layers.
- `verify`: captures and runs.
- `decision-cards`: how every question here is asked.

## Sources

- Tiled export and command line (`--export-map [format] <source> <target>`, `--export-tileset`,
  `--embed-tilesets`, `--export-formats`; X server required on Linux, Xvfb suggested):
  https://doc.mapeditor.org/en/stable/manual/export/ and `src/tiledapp/main.cpp` in https://github.com/mapeditor/tiled
- Tiled Godot 4 export (short name `tscn`, `tilesetResPath`, `noExport`, `resPath`, limitations):
  https://doc.mapeditor.org/en/stable/manual/export-tscn/
- Tiled terrain sets: https://doc.mapeditor.org/en/stable/manual/terrain/
- Tiled scripting: https://doc.mapeditor.org/en/stable/reference/scripting/
- TMX format (tile flip flags): https://doc.mapeditor.org/en/stable/reference/tmx-map-format/
- LDtk: https://ldtk.io/docs/
- Last verified: 2026-12.
