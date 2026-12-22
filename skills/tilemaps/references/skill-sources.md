# Sources of tilemaps

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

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
