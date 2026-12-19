# SDF recipes

Contents: primitives and operators · sphere tracing · normals · soft shadow and AO · volume
march · depth output · engine notes.

All GLSL compiles with `glslangValidator` under `#version 330` as one fragment shader. Distance
functions follow Inigo Quilez's articles (see the skill's Sources).

## Primitives, operators and the march

```glsl
#version 330
uniform vec3 camera_pos;
uniform mat4 inv_view_projection;
uniform mat4 view_projection;
uniform vec2 screen_size;
uniform vec3 light_dir;          // surface -> light, unit
uniform int max_steps;           // from raymarch.json
uniform float max_distance;
uniform float epsilon;           // relative: hit when d < epsilon * t
uniform float step_scale;        // 1.0 for exact SDFs
uniform int shadow_steps;
uniform float time;
out vec4 frag;

float sd_sphere(vec3 p, float r) { return length(p) - r; }
float sd_box(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}
float sd_torus(vec3 p, vec2 t) { return length(vec2(length(p.xz) - t.x, p.y)) - t.y; }

// Polynomial smooth minimum: blends two shapes over a band of width k.
float smin(float a, float b, float k) {
    float h = max(k - abs(a - b), 0.0) / k;
    return min(a, b) - h * h * k * 0.25;
}

// Infinite repetition every `cell` units (exact only while shapes fit in their cell).
vec3 repeat_domain(vec3 p, vec3 cell) { return p - cell * round(p / cell); }

float scene(vec3 p) {
    float blob = smin(sd_sphere(p - vec3(sin(time) * 0.8, 0.0, 0.0), 0.6),
                      sd_sphere(p + vec3(sin(time) * 0.8, 0.0, 0.0), 0.5), 0.4);
    float ring = sd_torus(p - vec3(0.0, -0.9, 0.0), vec2(1.2, 0.08));
    return min(blob, ring);
}

vec3 normal_at(vec3 p, float t) {
    // Tetrahedron technique: 4 samples instead of 6; epsilon grows with distance.
    float h = 0.0005 * max(t, 1.0);
    const vec2 k = vec2(1.0, -1.0);
    return normalize(k.xyy * scene(p + k.xyy * h) + k.yyx * scene(p + k.yyx * h)
                   + k.yxy * scene(p + k.yxy * h) + k.xxx * scene(p + k.xxx * h));
}

float soft_shadow(vec3 ro, vec3 rd, float k) {
    float result = 1.0;
    float t = 0.02;
    for (int i = 0; i < 64; i++) {
        if (i >= shadow_steps || t > max_distance) break;
        float h = scene(ro + rd * t);
        result = min(result, k * h / t);   // penumbra from the closest miss
        if (result < 0.001) break;
        t += clamp(h, 0.01, 0.5);
    }
    return clamp(result, 0.0, 1.0);
}

float ambient_occlusion(vec3 p, vec3 n) {
    float occ = 0.0;
    float weight = 1.0;
    for (int i = 1; i <= 5; i++) {
        float h = 0.03 * float(i);
        occ += (h - scene(p + n * h)) * weight;
        weight *= 0.7;
    }
    return clamp(1.0 - 3.0 * occ, 0.0, 1.0);
}

void main() {
    vec2 ndc = gl_FragCoord.xy / screen_size * 2.0 - 1.0;
    vec4 far_point = inv_view_projection * vec4(ndc, 1.0, 1.0);
    vec3 rd = normalize(far_point.xyz / far_point.w - camera_pos);
    float t = 0.0;
    bool hit = false;
    for (int i = 0; i < 512; i++) {          // constant bound; the uniform cap breaks earlier
        if (i >= max_steps) break;
        float d = scene(camera_pos + rd * t);
        if (d < epsilon * t) { hit = true; break; }
        t += d * step_scale;
        if (t > max_distance) break;
    }
    if (!hit) discard;                       // on_exhaust "miss": the sky shows through
    vec3 p = camera_pos + rd * t;
    vec3 n = normal_at(p, t);
    float diffuse = clamp(dot(n, light_dir), 0.0, 1.0) * soft_shadow(p + n * 0.01, light_dir, 12.0);
    vec3 color = vec3(0.9, 0.6, 0.4) * (diffuse + 0.25 * ambient_occlusion(p, n));
    vec4 clip = view_projection * vec4(p, 1.0);
    gl_FragDepth = clip.z / clip.w * 0.5 + 0.5;   // OpenGL depth range; composite with scene
    frag = vec4(color, 1.0);
}
```

Writing `gl_FragDepth` disables early depth testing for this draw: keep the raymarched draw
to its bounding proxy so few pixels pay for it. On APIs with a 0..1 clip depth (D3D, Vulkan,
Metal, WebGPU) the depth is `clip.z / clip.w` without the remap; with reverse-Z it is the
same value from the engine's own projection.

## Volume march

```glsl
#version 330
uniform sampler2D scene_depth_linear;  // metres from the camera, filled by the engine
uniform sampler2D blue_noise;          // 64x64 tiled, for the start offset
uniform vec3 camera_pos;
uniform mat4 inv_view_projection;
uniform vec2 screen_size;
uniform vec3 box_min;                  // bounding proxy of the volume
uniform vec3 box_max;
uniform int steps;                     // 32-64
uniform float density_scale;
uniform vec3 fog_color;
uniform float frame;                   // frame index, animates the jitter
out vec4 frag;

float density(vec3 p) {
    // Replace with layered noise; a soft height falloff alone already reads as ground fog.
    return clamp(1.0 - (p.y - box_min.y) / (box_max.y - box_min.y), 0.0, 1.0);
}

vec2 ray_box(vec3 ro, vec3 rd) {
    vec3 inv = 1.0 / rd;
    vec3 t0 = (box_min - ro) * inv;
    vec3 t1 = (box_max - ro) * inv;
    vec3 tmin = min(t0, t1);
    vec3 tmax = max(t0, t1);
    return vec2(max(max(tmin.x, tmin.y), max(tmin.z, 0.0)), min(min(tmax.x, tmax.y), tmax.z));
}

void main() {
    vec2 uv = gl_FragCoord.xy / screen_size;
    vec4 far_point = inv_view_projection * vec4(uv * 2.0 - 1.0, 1.0, 1.0);
    vec3 rd = normalize(far_point.xyz / far_point.w - camera_pos);
    vec2 span = ray_box(camera_pos, rd);
    // Linear depth is distance along the view axis; this treats it as ray length, which is
    // close enough near the screen centre. Divide by dot(rd, camera_forward) to be exact.
    span.y = min(span.y, texture(scene_depth_linear, uv).r);   // stop at scene geometry
    if (span.x >= span.y) discard;
    float dt = (span.y - span.x) / float(steps);
    float jitter = fract(texture(blue_noise, gl_FragCoord.xy / 64.0).r + frame * 0.618034);
    float transmittance = 1.0;
    float t = span.x + dt * jitter;
    for (int i = 0; i < 128; i++) {
        if (i >= steps) break;
        float sigma = density(camera_pos + rd * t) * density_scale;
        transmittance *= exp(-sigma * dt);     // Beer-Lambert
        if (transmittance < 0.01) break;
        t += dt;
    }
    frag = vec4(fog_color, 1.0 - transmittance);   // blend: src alpha, one minus src alpha
}
```

## Engine notes

| Engine | Where it runs | Notes |
|---|---|---|
| Godot 4 | `spatial` shader on a box `MeshInstance3D` with `cull_front` and `depth_test_disabled`, or a full-screen quad | `hint_depth_texture` gives the scene depth; write `DEPTH` for surfaces. `FogVolume` with a `fog` shader covers many volume cases without a manual march. |
| Unity URP | Unlit HLSL shader on a proxy mesh, or a Full Screen Pass renderer feature | `SampleSceneDepth` and `LinearEyeDepth` for the march end; output `SV_Depth` for surfaces. |
| Unreal | Custom node (HLSL) in a translucent or post-process material on a proxy | `SceneDepth` ends the ray; Heterogeneous Volumes and Volumetric Cloud first. |
| three.js | `ShaderMaterial` on `WebGLRenderer`, or a TSL `Fn` with `Loop` on `WebGPURenderer` | Render the opaque depth to a `DepthTexture` first; `threejs-tsl` for the node version. |
