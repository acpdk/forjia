# Sources of toon-shading

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Junya C. Motomura, "GuiltyGearXrd's Art Style: The X Factor Between 2D and 3D", GDC 2015
  (ramp lighting, vertex-colour outline control, edited normals).
- Godot documentation, Spatial shaders (`light()`, `DIFFUSE_LIGHT`, `ATTENUATION`):
  https://docs.godotengine.org/en/stable/tutorials/shaders/shader_reference/spatial_shader.html
- three.js documentation, MeshToonMaterial (`gradientMap` with NearestFilter):
  https://threejs.org/docs/#api/en/materials/MeshToonMaterial
- Band counts, widths and thresholds are common practice unless named above.
- Last verified: 2026-12-19. The GLSL in the reference compiles with glslangValidator 15.1.0;
  the Godot shader compiles headless in Godot 4.5.1.
