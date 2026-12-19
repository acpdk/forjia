# Toon variants for other style families

Contents: anime 3D face shadows (GLSL) · anime hair band and outline width · painterly 3D
passes (GLSL) · noir hard ramp · papercraft wrap and transmission · which pillar each serves.

The base ramp, outline and edge recipes are in `toon-recipes.md`; these change them for the
families of `art-style-profiles` that build on toon shading. GLSL targets `#version 330`.

## Anime 3D: face shadow map

Normals on a face never give a drawn shadow. Instead, a grayscale map painted (or generated) in
the face's UV space holds, per texel, the light angle at which that texel falls into shadow. The
shader compares the light's angle around the head with the map, so the shadow moves across the
face in drawn shapes. Mirror the map for light from the other side.

```glsl
#version 330
uniform sampler2D albedo_tex;
uniform sampler2D face_shadow_tex;  // R: threshold 0..1, linear, clamp, painted for light from the left
uniform vec3 light_dir;             // world space, surface -> light, normalized
uniform vec3 head_forward;          // world space, from the head bone
uniform vec3 head_right;
uniform vec3 shadow_tint;           // hue-shifted, per material
uniform float softness;             // 0.01 for a hard edge
in vec2 uv;
out vec4 frag;
void main() {
    vec3 l = normalize(vec3(light_dir.x, 0.0, light_dir.z));   // the angle around the head
    vec3 f = normalize(vec3(head_forward.x, 0.0, head_forward.z));
    vec3 r = normalize(vec3(head_right.x, 0.0, head_right.z));
    float front = dot(f, l);                                   // 1 front light, -1 back light
    bool from_right = dot(r, l) > 0.0;
    vec2 map_uv = from_right ? vec2(1.0 - uv.x, uv.y) : uv;     // mirror for the other side
    float threshold = texture(face_shadow_tex, map_uv).r;
    float angle = 1.0 - (front * 0.5 + 0.5);                   // 0 front, 1 behind
    float lit = 1.0 - smoothstep(threshold - softness, threshold + softness, angle);
    vec3 base = texture(albedo_tex, uv).rgb;
    frag = vec4(base * mix(shadow_tint, vec3(1.0), lit), 1.0);
}
```

Alternative without a map: transfer normals from a sphere or an ellipsoid onto the face mesh in
Blender (Data Transfer modifier, face corner normals) and use the ordinary ramp. Cheaper to
make, less control over the nose and cheek shapes.

## Anime 3D: hair band and outline width

- Hair highlight: an anisotropic band from the hair tangent, `pow(1 - abs(dot(T, H)), k)` with
  k about 80, stepped with a threshold and shifted along the tangent by a noise texture so it
  breaks into strands (common practice).
- Outline width from vertex colour: the hull shader multiplies the push by vertex colour R (0
  at the tips of hair and fingers, 1 at the jaw), then by the camera distance divided by the
  field of view factor so it stays the same in pixels (`toon-recipes.md` inverted hull).
- Inner lines are baked into the albedo at creases, not drawn by the edge pass, so they never
  flicker.

## Painterly 3D passes

Three passes after a soft toon or wrap light, merged into one on phones:

```glsl
#version 330
uniform sampler2D colour_tex;   // the lit scene
uniform sampler2D depth_tex;    // linear depth 0..1
uniform sampler2D paper_tex;    // tiling paper grain, R grain, GB normal
uniform sampler2D noise_tex;    // tiling noise for granulation and bleeding
uniform vec2 texel;             // 1 / resolution
uniform vec2 paper_offset;      // changes 8 to 12 times a second, or 0 for a static paper
uniform float edge_dark;        // 0.35
uniform float bleed;            // 1.5 texels
in vec2 uv;
out vec4 frag;
void main() {
    vec2 jitter = (texture(noise_tex, uv * 3.0).rg - 0.5) * bleed * texel;
    vec3 c = texture(colour_tex, uv + jitter).rgb;                        // colour bleeding
    float d = texture(depth_tex, uv).r;
    float dd = abs(d - texture(depth_tex, uv + vec2(texel.x, 0.0)).r)
             + abs(d - texture(depth_tex, uv + vec2(0.0, texel.y)).r);
    vec3 cx = texture(colour_tex, uv + vec2(texel.x * 2.0, 0.0)).rgb;
    float edge = clamp(dd * 40.0 + length(c - cx) * 2.0, 0.0, 1.0);
    c *= 1.0 - edge * edge_dark;                                          // pigment pools at edges
    float grain = texture(paper_tex, uv * 2.0 + paper_offset).r;
    float gran = texture(noise_tex, uv * 8.0).b;
    c *= mix(0.88, 1.0, grain) * mix(0.92, 1.0, gran);                    // paper and granulation
    frag = vec4(c, 1.0);
}
```

Keep shadows as a second wash: the ramp's shadow colour is a lighter, cooler version of the base,
never black. Detail fade: lerp the colour toward a blurred copy by distance from the focus.

## Noir hard ramp

- A two-step ramp whose dark step is true black (0.0 to 0.03), so most of the frame falls into
  shadow; the lit step near white.
- A grade pass converts to luminance and keeps colour only where an accent mask (a stencil bit
  or a material flag written to a buffer) is set: `mix(vec3(luma), colour, accent_mask)`.
- Rim light off; pattern light from a cookie or gobo texture on the key (blinds, railings).

## Papercraft wrap and transmission

- Wrap lighting `(dot(N, L) + w) / (1 + w)` with w about 0.5 for the soft card look; contact
  shadows from ambient occlusion or a short-range screen-space shadow.
- Thin paper: add `transmission * max(0.0, dot(-N, L)) * base_colour` for light from behind,
  with transmission about 0.3 for paper and 0 for card (common practice).

## Which pillar each serves

| Recipe | Family | Pillar (`style-targets.md` in `art-style-profiles`) |
|---|---|---|
| Face shadow map | `anime-3d` | `face` |
| Hair band, outline width | `anime-3d` | `bands`, `linework` |
| Painterly passes | `painterly-3d` | `pigment`, `paper`, `abstraction` |
| Noir ramp and accent grade | `noir` | `contrast`, `accent` |
| Wrap and transmission | `papercraft` | `lighting` |
