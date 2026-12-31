# Grading and post recipes

Contents: grading order · lift, gamma, gain · looks · LUTs per engine · three.js:
LUT order and the pmndrs library · effects · per platform

All of this is common practice in colour grading and real-time rendering unless a source is
named in the skill's Sources.

## Grading order

1. Exposure and white balance (neutral greys are neutral).
2. Contrast curve: set black and white points without clipping the path or the goal.
3. Lift (shadows), gamma (midtones), gain (highlights): tint and level each range.
4. Saturation: global, then selective (keep the accent's saturation the highest).
5. Secondary corrections: one hue only (skies, foliage, skin).
6. Look: the creative tint from the colour script.

## Lift, gamma, gain

| Control | Moves | Typical use |
|---|---|---|
| Lift | Shadows most, highlights least | Cool or coloured shadows, raise blacks for a faded look |
| Gamma | Midtones | Overall brightness and the mood's main tint |
| Gain | Highlights most | Warm sunlight, cold moonlight |

Complementary tints in shadows and highlights (cool shadows, warm highlights) add depth; push
them only as far as the palette still passes its check.

## Looks

| Look | Recipe | Watch for |
|---|---|---|
| Natural | Neutral white balance, gentle S-curve | Can feel flat; let light carry the mood |
| Filmic | Stronger S-curve, slight shadow tint, highlight roll-off | Crushed path in dark scenes |
| Bleach bypass | Lower saturation, higher contrast | Gameplay colours losing meaning |
| Warm nostalgia | Warm gain, lifted blacks, slight fade | Muddy midtones |
| Cold dread | Cool lift and gamma, lower saturation, warm accent kept | Players missing goals |
| Stylised duotone | Map values to two hues | Colour-blind readability; keep value differences |

## LUTs per engine

- **Unreal**: 16³ LUT as a 256 × 16 texture; set Texture Group to Color Lookup Table and Mip Gen
  Settings to NoMipMaps; assign it in the post-process volume's Color Grading section.
- **Unity HDRP**: Grading LUT Size in the HDRP Asset (32 recommended); import a .cube file as a
  3D texture and assign it to the Tonemapping override with Mode External.
- **Unity URP**: a strip LUT in the Color Lookup override; match the strip size to the project's
  LUT size setting.
- **Godot 4**: enable the Environment's Adjustments and set `adjustment_color_correction` to a
  Texture3D (import the strip as a 3D texture, slices horizontal = LUT size) or a
  GradientTexture1D for a simple 1D grade. It works in the SDR range only, so it does not apply
  to HDR output.
- **three.js**: `LUTImageLoader` reads the strip as it is (`flip` stays `false`), `LUTCubeLoader`
  a .cube file; both give `texture3D`. Where it goes in the chain: next section.
- Always grade the strip and a capture together, never the strip alone.

## three.js: LUT order and the pmndrs library

The strip was graded on a capture, so the LUT expects the finished image: apply it **after** tone
mapping and the sRGB conversion. Before them it raises no error and gives wrong colours.

`WebGPURenderer` (the default): convert first with `renderOutput`, then switch off the pipeline's
own conversion, or it runs twice.

```js
import { pass, renderOutput, texture3D, uniform } from 'three/tsl';
import { lut3D } from 'three/addons/tsl/display/Lut3DNode.js';
import { LUTImageLoader } from 'three/addons/loaders/LUTImageLoader.js';

const lut = await new LUTImageLoader().loadAsync(lutUrl);
const amount = uniform(1); // 0 = no grade; animate it to fade a grade in
const display = renderOutput(pass(scene, camera).getTextureNode('output')); // renderer.toneMapping, sRGB
pipeline.outputColorTransform = false;
pipeline.outputNode = lut3D(display, texture3D(lut.texture3D), lut.size, amount);
```

`WebGLRenderer` with the three.js addons: `RenderPass`, effects, `OutputPass`, then
`new LUTPass({ lut: lut.texture3D })`.

**[postprocessing](https://github.com/pmndrs/postprocessing)** (pmndrs, Zlib licence) is an
alternative to the addons that merges several effects into one pass. Consider it only when the game
already needs `WebGLRenderer` and stacks several effects; one or two effects do not justify the
dependency.

- It does not work with `WebGPURenderer`: nothing throws, the console says `Material
  "ShaderMaterial" is not compatible`. Never change the renderer only to use it.
- Check the `three` range in its `peerDependencies` before installing: it trails new releases
  (6.39.6 accepts r168 to r187).
- Dark scenes show bands → its buffers are 8-bit by default → `new EffectComposer(renderer,
  { frameBufferType: HalfFloatType })`.
- Highlights are cut before bloom sees them → `renderer.toneMapping` is set → leave it at
  `NoToneMapping` and put a `ToneMappingEffect` after bloom and the other light effects. A
  `LUT3DEffect` graded on a capture and antialiasing go after it. The library converts to sRGB
  itself: add no `OutputPass`.

## Effects

| Effect | Good use | Overuse symptom | Toggle |
|---|---|---|---|
| Bloom | Lamps, magic, sun glints | Haze over everything | No (keep subtle) |
| Vignette | Draw the eye inward, tension | Dark corners hiding HUD or threats | When strong |
| Film grain | Texture, gritty or retro look | Noise on text, compression artefacts | Yes |
| Chromatic aberration | Damage, dizziness, lens realism | Blurry edges, eye strain | Yes |
| Lens flare | Bright sun, sci-fi lights | Covering the focal point | Recommended |
| Depth of field | Cinematics, focus on dialogue | Blurry gameplay | Yes |
| Motion blur | Speed, cinematic motion | Smear, motion sickness | Yes |
| Screen flashes | Impacts, lightning | Photosensitivity risk | Yes, plus limits from `accessibility` |

## Per platform

- Mobile and web: tonemap and LUT in one pass, bloom at low resolution, no depth of field or
  motion blur in gameplay.
- Handhelds: half-resolution bloom and depth of field; test brightness on the device screen.
- Desktop and console: full stack; check HDR and SDR separately when HDR output ships.
