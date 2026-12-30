# Sources of vegetation-foliage

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Tiago Sousa, "Vegetation Procedural Animation and Shading in Crysis", *GPU Gems 3*, ch. 16,
  2007.
- Unreal Engine documentation, "Foliage Mode", "Procedural Content Generation Framework" and
  "Hierarchical Instanced Static Mesh".
- Unity manual, "Grass and other details" and "Trees" on terrains.
- Godot documentation, "Using MultiMeshInstance3D".
- Wojciech Palubicki et al., "Self-organizing tree models for image synthesis", *ACM Transactions
  on Graphics* 28(3), 2009: `tree_growth.py` follows it, with a grid of shade.
- Kichiro Shinozaki et al., "A quantitative analysis of plant form: the pipe model theory",
  *Japanese Journal of Ecology* 14, 1964: thickness of the branches.
- Ignacio Castaño, "Computing alpha mipmaps", 2010: coverage of leaves from far.
- Times and triangles in `growing-trees.md` were measured on 2026-12-30 with the pictures it names.
- `place_plants.py`: Oliver Deussen and others, "Realistic modeling and rendering of plant
  ecosystems", SIGGRAPH 1998 (plants that compete for the ground by the size of their circles).
- Densities and distances are common practice.
- Last verified: 2026-12-30. The scripts are tested on fixtures.
