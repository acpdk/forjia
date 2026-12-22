# Toon recipes

Contents: ramp lighting (GLSL) · inverted hull outline (GLSL) · depth and normal edges (GLSL) ·
Godot · Unity URP · Unreal · three.js · tuning table.

The GLSL blocks compile with `glslangValidator` under `#version 330` (save as `.frag` or
`.vert`). Port to HLSL with `shader-programming`'s table.

## Ramp lighting (fragment)

```glsl
#version 330
uniform sampler2D albedo_tex;
uniform sampler2D ramp_tex;      // 256x1, nearest, clamp, linear data
uniform vec3 light_dir;          // world space, surface -> light, normalized
uniform vec3 light_color;
uniform vec3 shadow_tint;        // per material, e.g. (0.55, 0.5, 0.7)
uniform vec3 ambient;            // flat fill, no gradient
uniform float rim_threshold;     // 0.65
uniform float spec_threshold;    // 0.97
in vec3 world_normal;
in vec3 view_dir;                // surface -> camera, world space
in vec2 uv;
in float shadow;                 // 1 lit, 0 in a cast shadow
out vec4 frag;
void main() {
    vec3 n = normalize(world_normal);
    vec3 v = normalize(view_dir);
    float ndl = clamp(dot(n, light_dir), 0.0, 1.0) * shadow;
    float band = texture(ramp_tex, vec2(ndl, 0.5)).r;       // hard steps live in the ramp
    vec3 base = texture(albedo_tex, uv).rgb;
    vec3 lit = mix(shadow_tint, vec3(1.0), band) * light_color;
    float rim = step(rim_threshold, 1.0 - clamp(dot(n, v), 0.0, 1.0)) * step(0.5, band);
    vec3 h = normalize(light_dir + v);
    float spec = step(spec_threshold, clamp(dot(n, h), 0.0, 1.0)) * band;
    frag = vec4(base * (lit + ambient) + (rim * 0.35 + spec) * light_color, 1.0);
}
```

The ramp keeps the thresholds editable by artists without touching code. For a
two-band look without a texture: `float band = step(0.3, ndl);` and, for a narrow
anti-aliased edge, `smoothstep(0.3 - fwidth(ndl), 0.3 + fwidth(ndl), ndl)`.

## Inverted hull outline (vertex, second pass)

Draw the mesh again with front faces culled. `outline_normal` is the smoothed normal baked into
a vertex colour or spare UV channel; `outline_scale` (vertex colour alpha) thins the line where
it should vanish.

```glsl
#version 330
uniform mat4 model_view;
uniform mat4 projection;
uniform mat3 normal_matrix;
uniform vec2 viewport;           // render target size in pixels
uniform float outline_px;        // 2.0 at 1080p; scale with viewport.y / 1080
in vec3 position;
in vec3 outline_normal;
in float outline_scale;
void main() {
    vec4 clip = projection * model_view * vec4(position, 1.0);
    vec3 n_view = normalize(normal_matrix * outline_normal);
    vec2 n_clip = normalize((projection * vec4(n_view, 0.0)).xy);
    // Offset in NDC is pixels * 2 / viewport; multiplying by w undoes the perspective divide,
    // so the line keeps its width in pixels at every distance.
    clip.xy += n_clip * outline_px * outline_scale * 2.0 / viewport * clip.w;
    gl_Position = clip;
}
```

The fragment shader of this pass returns the outline colour: a darker, more saturated
version of the base colour reads as drawn ink better than pure black (common practice).

## Depth and normal edges (full-screen fragment)

```glsl
#version 330
uniform sampler2D color_tex;
uniform sampler2D depth_tex;     // hardware depth 0..1
uniform sampler2D normal_tex;    // view-space normals packed 0..1
uniform vec2 texel;              // 1 / resolution
uniform float near;
uniform float far;
uniform float depth_threshold;   // 0.1 = 10 % jump in linear depth
uniform float normal_threshold;  // 0.4
uniform vec3 line_color;
in vec2 uv;
out vec4 frag;
float linear_depth(vec2 p) {
    float z = texture(depth_tex, p).r * 2.0 - 1.0;
    return 2.0 * near * far / (far + near - z * (far - near));
}
vec3 normal_at(vec2 p) { return texture(normal_tex, p).xyz * 2.0 - 1.0; }
void main() {
    vec2 a = uv + texel * vec2(-1.0, -1.0);
    vec2 b = uv + texel * vec2( 1.0,  1.0);
    vec2 c = uv + texel * vec2( 1.0, -1.0);
    vec2 d = uv + texel * vec2(-1.0,  1.0);
    float center = linear_depth(uv);
    // Roberts cross; depth difference relative to distance so far edges do not vanish.
    float dd = (abs(linear_depth(a) - linear_depth(b)) + abs(linear_depth(c) - linear_depth(d)))
               / center;
    float nd = length(normal_at(a) - normal_at(b)) + length(normal_at(c) - normal_at(d));
    float edge = max(step(depth_threshold, dd), step(normal_threshold, nd));
    vec3 color = texture(color_tex, uv).rgb;
    frag = vec4(mix(color, line_color, edge), 1.0);
}
```

Run it before UI and before any blur. Grazing surfaces (a floor far away) trip the depth test;
raise `depth_threshold` with the angle (`1 - dot(n, v)`) if the floor fills with lines.

## Godot 4

```gdshader
shader_type spatial;

uniform vec3 base_color : source_color = vec3(0.9, 0.55, 0.35);
uniform sampler2D ramp : filter_nearest, repeat_disable;
uniform float rim_threshold : hint_range(0.0, 1.0) = 0.65;

void fragment() {
    ALBEDO = base_color;
}

void light() {
    float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * ATTENUATION;
    float band = texture(ramp, vec2(ndl, 0.5)).r;
    DIFFUSE_LIGHT += band * LIGHT_COLOR / PI;
    float rim = step(rim_threshold, 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0)) * band;
    SPECULAR_LIGHT += rim * 0.35 * LIGHT_COLOR / PI;
}
```

The shadow colour comes from the environment's ambient light, tinted in the
`WorldEnvironment`. For outlines add a `next_pass` material with `render_mode cull_front,
unshaded;` that moves `VERTEX` along a smoothed normal stored in `COLOR` or `UV2`. With no
custom shader, `BaseMaterial3D` diffuse mode Toon and specular mode Toon give a two-band
start.

## Unity URP

- A hand-written lit pass: `unity-shaders`' `assets/ToonLit.shader` samples a point-clamped
  ramp with the main light's `shadowAttenuation`. Additional lights: loop
  `GetAdditionalLightsCount()` and step each through the ramp.
- Shader Graph: a Custom Function node returns the main light direction, colour and shadow
  attenuation; feed N·L into a Sample Texture 2D on the ramp with a point sampler state.
- Outline hull: a second material on the renderer, or a Render Objects renderer feature with
  an override material and front-face culling.

## Unreal Engine

- Toon on the deferred renderer: a post-process material reads `SceneTexture:
  DiffuseColor` and the lit `PostProcessInput0`, derives a light level and steps it through a
  ramp. It affects every lit pixel, so mask characters with Custom Depth and a stencil value.
- Per-material: an unlit material that computes N·L from a light vector in a Material
  Parameter Collection (written by Blueprint from the sun's rotation), stepped through a ramp
  texture with a shared point sampler.
- Outline hull: the mesh component's Overlay Material (UE 5.1 and later) or a duplicate mesh,
  with a Masked, Two Sided material that pushes World Position Offset along a baked normal and
  clips front faces with `TwoSidedSign` in Opacity Mask.

## three.js

- `MeshToonMaterial({ gradientMap })` with the ramp's `minFilter` and `magFilter` set to
  `NearestFilter` and `generateMipmaps = false`.
- With `WebGPURenderer`: `MeshToonNodeMaterial`, or a TSL `colorNode` that steps N·L
  (`threejs-tsl`'s `assets/toon-water.js`).
- Outlines on the whole frame, steady in pixels: `inkRenderer` of `art-style-profiles`'
  `assets/threejs/ink-outline.js` (`WebGLRenderer`).
- Outlines per object: `OutlineEffect` from the addons for `WebGLRenderer`, or a hull mesh with
  `side: BackSide` and a `positionNode` that offsets along the normal.

## Tuning table

| Symptom | Change |
|---|---|
| Bands too busy on small props | Fewer bands on props than characters (2 vs 3) |
| Face shadow looks dirty | Transfer normals; or a face shadow map driven by light angle |
| Outline too heavy in crowds | Scale `outline_px` down with distance after a threshold |
| Lines on every floor tile | Raise the depth threshold; skip edges where normal and depth agree |
| Characters melt into the background | Rim light on, or a slightly darker world palette |
