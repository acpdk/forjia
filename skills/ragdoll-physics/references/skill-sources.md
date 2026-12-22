# Sources of ragdoll-physics

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- David A. Winter, *Biomechanics and Motor Control of Human Movement*, 4th ed., Wiley, 2009,
  Table 4.1 (segment masses from Dempster).
- Unreal Engine documentation, "Physics Asset Editor" and "Physical Animation Component".
- Unity manual, "Ragdoll Wizard" and "Character Joint"; Godot documentation, "Ragdoll system"
  (`PhysicalBoneSimulator3D` and `PhysicalBone3D`).
- Joint ranges, ratios and iteration counts are common practice.
- Last verified: 2026-12-19. `ragdoll_check.py` is tested on fixtures.
