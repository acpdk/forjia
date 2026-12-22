# Sources of destruction

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine documentation, "Chaos Destruction" and "Geometry Collections" (fracture,
  clusters, damage thresholds, caching).
- Blender manual, Cell Fracture add-on (Voronoi fracture with interior material).
- Erin Catto, "Physics for Game Programmers" talks (sleeping, islands), GDC.
- Chunk counts, lifetimes and body caps are common practice.
- Last verified: 2026-12-19. `destruction_budget.py` is tested on fixtures.
