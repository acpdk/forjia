# Tile editors: Tiled and LDtk

Contents: Tiled set-up · terrain sets · collision · objects and custom types · JS extensions ·
Godot 4 exporter · LDtk · chunking and rooms.

## Tiled set-up

- Create a Tiled project file (`.tiled-project`) at the repository root of the levels; it holds
  custom types (classes and enums) shared by every map and the extensions folder path.
- Tilesets: Based on Tileset Image, tile size, margin and spacing matching the PNG. Save as
  external `.tsx` beside the PNG so several maps share it.
- Maps: Orthogonal (platformer, top-down), Isometric or Hexagonal as the design needs; tile
  layer format CSV or Base64 (zlib) so `tmx_check.py` can read it.

## Terrain sets (autotiling)

1. In the tileset, add a Terrain Set (Corner set for blob-style ground, Edge set for paths and
   walls, Mixed for both).
2. Add terrains (grass, dirt, water) and mark each tile's corners/edges with them.
3. Paint with the Terrain Brush; Tiled picks matching tiles.

Check: draw a 5×5 blob with the brush; no mismatched corners appear. Missing combinations show
as gaps; add the tiles or accept the simplified set.

## Collision

- Tile Collision Editor: select a tile, draw rectangles or polygons. They are stored as an
  object group inside the tile (`tmx_check.py` reports `tile_collision_shapes`).
- Slopes: polygon shapes on slope tiles.
- One-way platforms: a tile property (`one_way: true`) the engine-side loader reads.
- Long floors: prefer large object rectangles in a `collision` object layer; one box per tile
  causes snagging in some physics engines.

## Objects and custom types

- Object layer `entities`; each object has a Class (custom type) such as `Enemy`, `Pickup`,
  `Door`, `PlayerStart`, with typed properties (enum `kind`, int `hp`, object reference
  `target_door`).
- Templates (`.tx`) for repeated objects; `--detach-templates` on export when the target cannot
  read templates.

## JS extensions

Tiled loads JavaScript files from the project's extensions folder. Uses:
- Project checks (every door has a target, every room has a `PlayerStart`) run with
  `tiled --evaluate script.js` or from the editor.
- Custom export formats registered with `tiled.registerMapFormat(shortName, {name, extension,
  write(map, fileName)})`, then usable as `--export-map <shortName>`.

API reference: https://doc.mapeditor.org/en/stable/reference/scripting/

## Godot 4 exporter (format `tscn`)

- Output: a `.tscn` scene with TileMap layers and an embedded or external TileSet.
- Map property `tilesetResPath` (string, `res://...tres`): save the TileSet externally and share
  it between maps; every map sharing it must use the same tilesets (use a layer with
  `tilesetOnly` to force export of unused ones).
- Layer properties: `ySortEnabled`, `zIndex`, `noExport` (annotation layers), `tilesetOnly`.
- Tile properties become Custom Data Layers of the TileSet.
- Object property `resPath` (`res://...tscn`) replaces the object with that scene instance;
  objects without it are not exported.
- Limitations: no image-collection tilesets or image layers; hex side length must be half the
  tile height; animation frames must run left to right, top to bottom without gaps.
- Alternative: the YATI add-on imports `.tmx`/`.tmj` directly inside Godot.

Collision shapes from the Tile Collision Editor: check after export that the TileSet has a
physics layer with the shapes (open the `.tscn` in Godot, TileSet > Physics). If not, add the
physics layer in Godot or use object rectangles.

## LDtk

LDtk (free, open source) is a level editor focused on 2D games with:
- IntGrid layers plus auto-layer rules (rules paint tiles from an integer grid: good for fast
  terrain), entity definitions with typed fields, and a world view of linked levels.
- Output: one `.ldtk` JSON project (optionally one file per level), plus optional PNG/CSV
  "super simple export".
- Engine import: community importers exist for Godot, Unity and others; check that one is
  maintained for the engine version in `game.yaml` before choosing LDtk.
- Automation: LDtk has no documented headless export command; the `.ldtk` JSON is the
  deliverable that importers read, so "export" means saving the project.

## Chunking and rooms

- Rooms of one to a few screens; transitions by doors or camera limits.
- Open worlds: grid of equal chunks (e.g. 64×64 tiles), loaded around the player.
- Tiled World files (`.world`) place maps side by side for overview and adjacency checks.
