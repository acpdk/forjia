# Sources of terrain-systems

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine documentation, "Landscape Technical Guide" (recommended sizes, components,
  height range at Z scale 100):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/landscape-technical-guide-in-unreal-engine
- Unity manual, "Terrain settings" (heightmap resolution 33 to 4097).
- Terrain3D for Godot documentation: https://terrain3d.readthedocs.io/
- Gaea and World Machine documentation (erosion, export formats).
- `shape_land.py`: Jean Braun and Sean Willett, "A very efficient O(n), implicit and parallel
  method to solve the stream power equation governing fluvial incision and landscape evolution",
  *Geomorphology* 180, 2013 (rivers); Richard Barnes and others, "Priority-flood", *Computers &
  Geosciences* 62, 2014 (hollows); Keith Beven and Michael Kirkby, "A physically based, variable
  contributing area model of basin hydrology", 1979 (wetness). Its times were measured on
  2026-12-30 on one cloud core.
- Last verified: 2026-12-19. `terrain_plan.py` is tested on fixtures.
