# Water recipes

Contents: Gerstner vertex stage · surface fragment (depth, fresnel, foam) · Godot 4 water ·
toon and flat water · floating objects · engine notes.

GLSL blocks compile with `glslangValidator` under `#version 330`. Wave parameters come from
`assets/waves.json`; `gerstner_check.py` prints each wave's speed, which the code below
recomputes from the wavelength so the two never disagree.

## Gerstner vertex stage

Each wave i has direction D (unit, on the xz plane), wave number k = 2π / L, amplitude A,
steepness Q (0-1, horizontal pinch) and angular speed ω = sqrt(g · k) (deep water).

```glsl
#version 330
const int MAX_WAVES = 6;
uniform int wave_count;
uniform vec4 waves[MAX_WAVES];   // xy = direction (unit), z = wavelength, w = amplitude
uniform float steepness[MAX_WAVES];
uniform float time;              // absolute seconds, wrapped by the engine
uniform mat4 model;
uniform mat4 view_projection;
in vec3 position;                // flat grid, y = 0
out vec3 world_pos;
out vec3 world_normal;
out float crest;                 // 0 calm .. 1 pinched crest, for foam
void main() {
    vec3 p = (model * vec4(position, 1.0)).xyz;
    vec3 offset = vec3(0.0);
    vec3 n = vec3(0.0, 1.0, 0.0);
    for (int i = 0; i < MAX_WAVES; i++) {
        if (i >= wave_count) break;
        vec2 d = waves[i].xy;
        float k = 6.28318530718 / waves[i].z;
        float a = waves[i].w;
        float q = steepness[i];
        float omega = sqrt(9.81 * k);
        float phase = k * dot(d, p.xz) - omega * time;
        float c = cos(phase);
        float s = sin(phase);
        offset += vec3(q * a * d.x * c, a * s, q * a * d.y * c);
        n += vec3(-d.x * k * a * c, -q * k * a * s, -d.y * k * a * c);
    }
    world_pos = p + offset;
    world_normal = normalize(n);
    crest = clamp(1.0 - n.y, 0.0, 1.0);   // n.y = 1 - sum(Q k A sin): falls on crests
    gl_Position = view_projection * vec4(world_pos, 1.0);
}
```

A branch on the uniform `wave_count` is cheap: every vertex takes the same path.

## Surface fragment

```glsl
#version 330
uniform sampler2D scene_depth;   // opaque depth before water, 0..1
uniform sampler2D normal_a;
uniform sampler2D normal_b;
uniform sampler2D foam_tex;
uniform vec2 screen_size;
uniform float near;
uniform float far;
uniform float time;
uniform vec3 camera_pos;
uniform vec3 shallow_color;      // e.g. (0.16, 0.56, 0.66)
uniform vec3 deep_color;         // e.g. (0.04, 0.24, 0.36)
uniform vec3 sky_color;
uniform vec3 sun_dir;            // surface -> sun, unit
uniform float depth_range;       // metres to reach deep_color, e.g. 4
uniform float shore_fade;        // metres of thickness to fade alpha, e.g. 0.5
uniform float foam_depth;        // metres of shoreline foam, e.g. 0.6
in vec3 world_pos;
in vec3 world_normal;
in float crest;
out vec4 frag;
float linear_depth(float d) {
    float z = d * 2.0 - 1.0;
    return 2.0 * near * far / (far + near - z * (far - near));
}
void main() {
    vec2 screen_uv = gl_FragCoord.xy / screen_size;
    float thickness = linear_depth(texture(scene_depth, screen_uv).r)
                    - linear_depth(gl_FragCoord.z);
    // Two normal maps at different scales and directions; fade them with distance.
    vec2 p = world_pos.xz;
    vec3 na = texture(normal_a, p / 8.0 + vec2(0.03, 0.01) * time).xzy * 2.0 - 1.0;
    vec3 nb = texture(normal_b, p / 3.0 + vec2(-0.02, 0.04) * time).xzy * 2.0 - 1.0;
    float dist = length(camera_pos - world_pos);
    float detail = 1.0 - smoothstep(30.0, 120.0, dist);
    vec3 n = normalize(world_normal + (na + nb) * 0.35 * detail);
    vec3 v = normalize(camera_pos - world_pos);
    float fresnel = 0.02 + 0.98 * pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 5.0);   // Schlick
    vec3 body = mix(shallow_color, deep_color, clamp(thickness / depth_range, 0.0, 1.0));
    vec3 color = mix(body, sky_color, fresnel);
    float spec = pow(clamp(dot(reflect(-sun_dir, n), v), 0.0, 1.0), 256.0);
    float foam_mask = texture(foam_tex, p / 2.0 + time * 0.02).r;
    float shore = 1.0 - smoothstep(0.0, foam_depth, thickness);
    float foam = step(0.5, foam_mask * max(shore, smoothstep(0.25, 0.6, crest)) * 1.6);
    color = mix(color + spec, vec3(1.0), foam);
    float alpha = clamp(thickness / shore_fade, 0.0, 1.0);
    frag = vec4(color, alpha);
}
```

Render it in the transparent queue with depth write off, after opaque geometry, so the scene
depth texture holds what lies under the water.

## Godot 4 water

```gdshader
shader_type spatial;
render_mode cull_disabled, depth_draw_never;

uniform vec4 waves[4];                 // xy direction, z wavelength, w amplitude
uniform float steepness[4];
uniform vec3 shallow_color : source_color = vec3(0.16, 0.56, 0.66);
uniform vec3 deep_color : source_color = vec3(0.04, 0.24, 0.36);
uniform float depth_range = 4.0;
uniform float shore_fade = 0.5;
uniform sampler2D depth_tex : hint_depth_texture, filter_linear;

varying float crest;

void vertex() {
    vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    vec3 offset = vec3(0.0);
    vec3 n = vec3(0.0, 1.0, 0.0);
    for (int i = 0; i < 4; i++) {
        vec2 d = waves[i].xy;
        float k = TAU / max(waves[i].z, 0.01);
        float a = waves[i].w;
        float phase = k * dot(d, p.xz) - sqrt(9.81 * k) * TIME;
        offset += vec3(steepness[i] * a * d.x * cos(phase), a * sin(phase),
                       steepness[i] * a * d.y * cos(phase));
        n += vec3(-d.x * k * a * cos(phase), -steepness[i] * k * a * sin(phase),
                  -d.y * k * a * cos(phase));
    }
    VERTEX += offset;
    NORMAL = normalize(n);
    crest = clamp(1.0 - n.y, 0.0, 1.0);
}

void fragment() {
    float scene = texture(depth_tex, SCREEN_UV).r;
    vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, scene, 1.0);
    float thickness = -view.z / view.w + VERTEX.z;   // both in view space, metres
    ALBEDO = mix(shallow_color, deep_color, clamp(thickness / depth_range, 0.0, 1.0));
    ROUGHNESS = 0.05;
    METALLIC = 0.0;
    ALPHA = clamp(thickness / shore_fade, 0.0, 1.0);
}
```

The `VERTEX += offset` assumes the mesh has no rotation or scale; with a transformed mesh,
apply the offset in world space and convert back. Godot 4 uses reverse-Z on Forward+ and Mobile
(depth 1 is near), which `INV_PROJECTION_MATRIX` accounts for; the Compatibility renderer maps
depth differently (`godot-shaders`).

## Toon and flat water

- Quantise the depth colour into 2 or 3 bands (`floor(t * bands) / bands`) and the fresnel
  into one step.
- Foam as a hard-edged ring: `step(0.5, foam_mask * shore)` with a drawn foam texture, plus
  an outline-coloured line at the shore.
- Skip reflections; a flat sky-coloured fresnel band reads as water in a stylised scene.
- Waves smaller and slower than in realistic water: one or two long swells, no chop.

## Two steps near a patent

Wave heights read from a table of profiles worked out before, and separate shadows for the surface and
for the volume under it, are near patents in force (`patent-check`, `references/techniques.md`). The sum in the shader and a
single shadow are the way here.

## Floating objects

Evaluate the same sum on the CPU at the object's xz (iterate twice: the Gerstner offset moves
points sideways, so sample at x minus the first pass's horizontal offset). Apply buoyancy at
3 or 4 points of the hull for pitch and roll (`physics-tuning`).

## Engine notes

| Engine | Depth behind water | Notes |
|---|---|---|
| Godot 4 | `hint_depth_texture` uniform | Transparent pass reads the opaque depth; `hint_screen_texture` for refraction. |
| Unity URP | Depth Texture and Opaque Texture on the URP asset; `SampleSceneDepth` | Shader Graph: Scene Depth node (Eye mode) minus the fragment's eye depth. |
| Unreal | `SceneDepth` minus `PixelDepth` in a translucent material | Single Layer Water shading model for lakes and seas; the Water plugin for rivers and oceans. |
| three.js | Render opaque depth to a `DepthTexture` first; with TSL `viewportDepthTexture()` | Addon `Water` objects exist for both renderers; check them against the wave rules. |
