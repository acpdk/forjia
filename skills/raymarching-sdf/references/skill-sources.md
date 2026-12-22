# Sources of raymarching-sdf

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- John C. Hart, "Sphere Tracing: A Geometric Method for the Antialiased Ray Tracing of
  Implicit Surfaces", The Visual Computer (1996).
- Inigo Quilez, articles "distance functions", "smooth minimum", "normals for an SDF" and
  "soft shadows in raymarched SDFs": https://iquilezles.org/articles/
- Sébastien Hillaire, "Physically Based Sky, Atmosphere and Cloud Rendering in Frostbite"
  (SIGGRAPH 2016 course): jittered volume marching and temporal filtering.
- Step counts, render scales and the evaluation budgets are common practice.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0.
