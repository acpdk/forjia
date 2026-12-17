# Graphics presets

Contents: preset table · what each setting trades · engine quality levels · upscaler modes ·
first-launch detection · handheld defaults · preset behaviour in the menu.

## Preset table

Start here and tune on the reference hardware from `performance-budgets`. Levels are relative
(common practice); the engine numbers that implement them are in the engine section below.

| Setting | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Shadows | lowest map size, fewest cascades, short distance, hard edges | medium map, two or more cascades | high map, soft edges | highest map, longest distance |
| Textures | lowest mip loaded (half size or less) | one mip below full | full size | full size, highest anisotropic filtering |
| View distance | short draw and LOD distances, fewer props | medium | long | longest, highest LOD detail |
| Effects (particles, volumetrics, fog) | fewest particles, no volumetrics | reduced counts, low-res volumetrics | full counts | full counts, full-res volumetrics |
| Anti-aliasing | FXAA or SMAA (cheap post AA) | temporal AA | temporal AA | temporal AA or native-resolution AA mode of the upscaler |
| Ambient occlusion | off | low (half resolution) | on | highest quality |
| Reflections | off or probes only | screen-space low | screen-space high | ray-traced where supported |
| Global illumination | baked only | baked plus cheap dynamic | dynamic | highest dynamic |
| Post effects (bloom, depth of field) | off or minimal | on, low quality | on | on, high quality |
| Render scale or upscaler mode | upscaler Performance | upscaler Balanced or Quality | upscaler Quality | native, or the native-AA mode |

Keep separate from presets, because they are comfort or display choices, not cost choices:
display mode, resolution, monitor, V-Sync, frame rate cap, field of view, brightness, HDR, motion
blur, film grain, chromatic aberration, camera shake, head bob. A preset must never turn a comfort
effect back on.

## What each setting trades

Rank the cost on your own game with the benchmark route from `performance-budgets`; the typical
order below is common practice and changes per scene.

- **Usually GPU-heavy:** render resolution, shadows, ambient occlusion, reflections, global
  illumination, volumetrics, anti-aliasing quality.
- **Usually memory-heavy:** texture quality (video memory), shadow map size.
- **Usually CPU-heavy:** view distance and LOD (draw calls), foliage and prop density, physics
  and crowd counts.
- **Cheap but visible:** anisotropic filtering, bloom, colour grading.

Show the cost next to each option when possible (a short "GPU", "memory" or "CPU" tag), and show
video memory use against the card's total for texture quality (common practice).

## Engine quality levels

| Engine | Built-in levels | Notes |
|---|---|---|
| Unreal | Scalability groups `sg.*` 0 Low, 1 Medium, 2 High, 3 Epic, 4 Cinematic | Set per group through `UGameUserSettings` (`SetShadowQuality`, `SetTextureQuality`, `SetViewDistanceQuality`, `SetAntiAliasingQuality`, `SetPostProcessingQuality`, `SetVisualEffectQuality`, `SetFoliageQuality`, `SetShadingQuality`, `SetGlobalIlluminationQuality`, `SetReflectionQuality`) or all at once with `SetOverallScalabilityLevel`. Values outside 0–4 are clamped; `GetOverallScalabilityLevel` returns -1 when groups differ (show Custom). Group contents live in `[Group@Level]` sections of the scalability ini. Map Ultra to 3 (Epic); keep 4 for cinematics. |
| Unity | Quality levels listed in Project Settings > Quality (project-defined names) | `QualitySettings.SetQualityLevel(index)`; in URP or HDRP each level points to its own render pipeline asset. Name the levels Low, Medium, High, Ultra. |
| Godot | None built in | Write a preset as a dictionary of property values (Viewport, Environment, RenderingServer, project settings) and apply it from code. |
| O3DE | Quality groups: `q_general` with levels Low, Medium, High, VeryHigh; the Atom gem adds `q_graphics` and `q_shadows` | Defined in Settings Registry `.setreg` files at `O3DE/Quality/Groups`; each level sets console variables. Set at runtime with the group console variable (`q_general 1`). Per-platform overrides go in `Registry/Platform/<platform>/`. |
| CRYENGINE | `sys_spec` 0 custom, 1 low, 2 medium, 3 high, 4 very high | `sys_spec_*` groups (Full, ObjectDetail, Shadows, Texture, TextureResolution, Shading, PostProcessing, Particles, VolumetricEffects, Water, Physics, Quality, GameEffects, Light, Sound) each set many CVars. Names from the CRYENGINE 3 reference; confirm in your 5.x build with the console. |

## Upscaler modes

Ratios are per axis (output ÷ render). Expose the vendor's names unchanged so players see the
same words in every game; each vendor asks for consistent naming.

| Mode | AMD FSR (2–4) | NVIDIA DLSS Super Resolution | Intel XeSS-SR (1.3+) |
|---|---|---|---|
| Native AA | Native AA 1.0× | DLAA 1.0× (its own menu option) | Native Anti-Aliasing 1.0× |
| — | — | — | Ultra Quality Plus 1.3× |
| — | — | — | Ultra Quality 1.5× |
| Quality | Quality 1.5× | Quality 1.5× | Quality 1.7× |
| Balanced | Balanced 1.7× | Balanced 1.724× | Balanced 2.0× |
| Performance | Performance 2.0× | Performance 2.0× | Performance 2.3× |
| Ultra Performance | Ultra Performance 3.0× | Ultra Performance 3.0× | Ultra Performance 3.0× |

Vendor guidance:

- **DLSS:** show only the modes that are enabled and hide the rest; default to Auto, which picks
  the mode from the output resolution; if a sharpening filter is used, give players a sharpness
  slider (DLSS Programming Guide).
- **XeSS:** expose every preset plus Off; default Balanced at 1080p and below and Performance at
  1440p and above, or Performance everywhere; disable DLSS, FSR and TAA while XeSS is on (Intel
  XeSS-SR Developer Guide).
- **FSR 4:** needs a supported AMD Radeon GPU (RX 6000, 7000 or 9000 series, or listed Ryzen
  processors with Radeon graphics); fall back to FSR 3.1 or the engine upscaler elsewhere.

Engine-native options (verify the names in your version):

| Engine | Native upscaler and render scale |
|---|---|
| Unreal | Temporal Super Resolution: `r.AntiAliasingMethod 4`; render scale `r.ScreenPercentage` or `UGameUserSettings::SetResolutionScaleNormalized`. DLSS, FSR and XeSS come as vendor plugins. |
| Unity URP | Upscaling filter on the URP asset: Auto, Linear, Point, FSR (1.0), STP. STP needs compute shaders (Shader Model 5.0), no OpenGL ES, and cannot combine with dynamic resolution. Unity 6.7 adds FSR 2/3/4, DLSS 4 and MetalFX through installed packages and the Upscaler Priority list. |
| Unity HDRP | TAA Upscale, Catmull-Rom, CAS, STP, FSR 1 and 2, DLSS; FSR 3/4 and MetalFX through packages and the Advanced Upscalers By Priority list. |
| Godot 4 | `Viewport.scaling_3d_mode`: Bilinear, FSR (1.0), FSR2 (FSR 2.2), MetalFX Spatial and Temporal (Apple), Nearest (4.7+); scale `scaling_3d_scale`, sharpness `fsr_sharpness`. |
| O3DE | `r_renderScale` scales the window resolution; no temporal upscaler documented in the engine core. |
| CRYENGINE | No upscaler entry verified; use render resolution CVars and confirm in your build. |

## First-launch detection

Pick the starting preset once, on first launch, and save it; never re-detect over a saved choice.

1. **Unreal:** `RunHardwareBenchmark` measures CPU and GPU and fills the scalability values but
   does not apply them; call `ApplyHardwareBenchmarkResults` to apply and save.
2. **Other engines:** run a short benchmark (a 10–20 s fly-through of a heavy scene, common
   practice) at each preset from High downwards and keep the highest preset whose worst 1 % of
   frames stays within the frame budget from `performance-budgets`. Show a "Optimising settings
   for your PC" screen so the wait is explained.
3. **Fallback:** a GPU tier table keyed by vendor and video memory (common practice), and Medium
   when the GPU is unknown.
4. Tell the player which preset was chosen and that they can change it.

## Handheld and Steam Deck defaults

- Steam Deck Verified needs a default configuration that is playable: 30 fps at 800p; text never
  under 9 px high at 1280×800 (aim for 12 px); glyphs that match the active input; an on-screen
  keyboard for text input (Steamworks Deck compatibility).
- Default resolution 1280×800 (preferred) or 1280×720 (Steamworks recommendation).
- Hardware-specific defaults are fine, but do not lock settings by hardware; save graphics
  settings per device and keep them out of Steam Cloud data (Steamworks hardware recommendations).
- `ISteamUtils::IsSteamRunningOnSteamDeck` is deprecated as of Steamworks SDK 1.65; the same
  page documents `ISteamUtils::IsRunningOnSteamHardware`, which returns an `ESteamHardwareType`
  naming the Steam device. Without Steamworks, detect by screen size and GPU.
- Common practice on handhelds: Low or Medium preset, upscaler Balanced or Performance, a 30 or
  40 fps cap offered for battery life.

## Preset behaviour in the menu

- Choosing a preset sets every setting it lists at once and previews live.
- Changing any listed setting by hand switches the preset label to Custom; returning all values to
  a preset's values shows that preset again.
- Choosing Custom changes nothing by itself.
- "Reset to defaults" on the graphics tab returns to the detected preset, not to Ultra or Low.
