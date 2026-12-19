# Shader effects per style family

Contents: pixel snap and palette (GLSL) · ordered dither · HD-2D sprite billboard · paper and
grain overlay · silhouette fog layers · which pillar each serves.

Effects the families of `art-style-profiles` need that are not toon lighting (those are in
`toon-shading`). GLSL targets `#version 330`; port with the table in `effects.md`.

## Pixel snap and palette lock

For `pixel-art`, `retro-console` and the sprites of `hd-2d`: snap to the base grid, then map
every colour to the nearest palette entry so filtering or blending can never add a colour.

```glsl
#version 330
uniform sampler2D scene_tex;      // rendered at the base resolution, nearest filtering
uniform sampler2D palette_tex;    // N x 1, nearest, the game's palette
uniform float palette_size;       // N
uniform vec2 base_size;           // e.g. vec2(320.0, 180.0)
in vec2 uv;
out vec4 frag;
void main() {
    vec2 snapped = (floor(uv * base_size) + 0.5) / base_size;   // one texel per base pixel
    vec3 c = texture(scene_tex, snapped).rgb;
    vec3 best = c;
    float best_d = 1e9;
    for (int i = 0; i < 256; i++) {
        if (float(i) >= palette_size) break;
        vec3 p = texture(palette_tex, vec2((float(i) + 0.5) / palette_size, 0.5)).rgb;
        vec3 d3 = c - p;
        float d = dot(d3, d3);
        if (d < best_d) { best_d = d; best = p; }
    }
    frag = vec4(best, 1.0);
}
```

A 256-entry loop per pixel is fine at 320x180; at higher base resolutions bake a 32x32x32 lookup
texture instead (common practice). For `retro-console` the palette is the machine profile's.

## Ordered dither

For `retro-3d` colour reduction and for fades in pixel families (no alpha blending):

```glsl
const float bayer4[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0,
                                   3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
vec3 dither(vec3 c, vec2 pixel, float levels) {
    int i = int(mod(pixel.x, 4.0)) + int(mod(pixel.y, 4.0)) * 4;
    float t = (bayer4[i] + 0.5) / 16.0 - 0.5;
    return floor(c * (levels - 1.0) + t + 0.5) / (levels - 1.0);
}
```

`pixel` is the base-resolution pixel coordinate; `levels` 8 to 32 per channel for a late-1990s
look (common practice). For a dithered fade, discard where `alpha < (bayer4[i] + 0.5) / 16.0`.

## HD-2D sprite billboard

- Turn the sprite quad around the world up axis only, toward the camera, so the feet stay on
  the ground: build the right vector from `cross(up, camera_forward)`, not from the full view
  matrix.
- Alpha clip at 0.5 (not blend), so the sprite writes depth, casts shadows and sits behind
  depth of field correctly.
- Light it with a normal facing the camera, or a soft normal map painted for the sprite, so
  the scene's point lights colour it.
- Snap the quad's world position to the texel size of the world textures at the play distance,
  so sprites and textures show the same pixel size (`hd-2d` pillar `sprites`).

## Paper and grain overlay

For `illustrated-2d`, `papercraft` and `noir`: a screen-space multiply by a tiling texture.

- Paper: `colour *= mix(1.0 - strength, 1.0, paper)` with strength 0.08 to 0.15; offset the UV
  8 to 12 times a second for boil, or anchor it to the camera's world position so it does not
  slide over a scrolling world (common practice).
- Film grain for `noir`: a new noise sample per frame, added in luminance, amplitude 0.03 to
  0.06, stronger in the shadows; never on the UI.

## Silhouette fog layers

For `silhouette`: each parallax layer or depth range gets a flat colour that blends toward the
sky colour with distance, so shapes stay pure outlines and depth reads from value.

```glsl
vec3 layer_colour(vec3 near_colour, vec3 sky_colour, float depth01, float density) {
    float f = 1.0 - exp(-density * depth01);       // exponential fog, density 2 to 4
    return mix(near_colour, sky_colour, f);
}
```

Draw the shapes unlit with `near_colour` near black (or near white for the reverse look); the
only gradient is in the sky and the fog.

## Which pillar each serves

| Effect | Families | Pillar (`style-targets.md` in `art-style-profiles`) |
|---|---|---|
| Pixel snap and palette lock | `pixel-art`, `retro-console`, `hd-2d` | `grid`, `palette`, `sprites` |
| Ordered dither | `retro-3d`, `retro-console` | `palette` |
| Sprite billboard | `hd-2d` | `sprites`, `lighting` |
| Paper and grain | `illustrated-2d`, `papercraft`, `noir` | `colour`, `material`, `grain` |
| Fog layers | `silhouette`, `low-poly` | `depth`, `atmosphere` |
