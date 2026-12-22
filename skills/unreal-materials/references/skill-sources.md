# Sources of unreal-materials

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Epic Games, Unreal Engine documentation: Instanced Materials, Material Functions, Material
  Parameter Collections, Layered Materials, Custom Expressions, Single Layer Water, PSO
  caching: https://dev.epicgames.com/documentation/unreal-engine
- Sampler limit: the Shader Model 5 limit of 16 samplers per shader stage, reported by the
  material compiler as "Shader is using too many samplers"; lifted by shared sampler
  sources (Unreal Engine forum threads on the error).
- Epic Games, Python API `MaterialEditingLibrary.get_statistics` and `MaterialStatistics`:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MaterialStatistics
- Instruction budgets and switch counts are common practice.
- Last verified: 2026-12-19. `material_budget.py` is tested on fixtures; the numbers come
  from the editor's Stats panel.
