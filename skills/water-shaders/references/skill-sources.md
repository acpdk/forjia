# Sources of water-shaders

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Mark Finch, "Effective Water Simulation from Physical Models", GPU Gems 1, chapter 1 (NVIDIA,
  2004): Gerstner waves, the Q steepness limit, normals from derivatives.
- Jerry Tessendorf, "Simulating Ocean Water" (SIGGRAPH course notes, 2001): dispersion
  relation, FFT oceans.
- Stokes limiting wave steepness H/L ≈ 0.142 (Michell, 1893).
- Christophe Schlick, "An Inexpensive BRDF Model for Physically-based Rendering" (1994):
  fresnel approximation.
- Mesh density, fade lengths and tiling are common practice.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0;
  the Godot shader compiles headless in Godot 4.5.1.
