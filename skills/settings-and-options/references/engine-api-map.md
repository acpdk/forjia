# Engine API map for settings

Contents: Godot · Unity · Unreal · O3DE · CRYENGINE · persistence per engine · gaps to verify.

Each row maps a menu setting to the call or variable that applies it. Names were checked against
the engine documentation or source on the date in the skill's Sources; confirm them in the exact
engine version the project uses, because these APIs move between releases.

## Godot 4

| Setting | API |
|---|---|
| Display mode | `DisplayServer.window_set_mode()`: `WINDOW_MODE_WINDOWED`, `WINDOW_MODE_FULLSCREEN` (borderless; covers the screen, does not change the video mode), `WINDOW_MODE_EXCLUSIVE_FULLSCREEN` (single window, less overhead; also does not change the video mode) |
| Monitor | `DisplayServer.get_screen_count()`, `DisplayServer.window_set_current_screen()` |
| Resolution | Windowed: `DisplayServer.window_set_size()`. Full screen always uses the monitor size, so offer render scale there instead of a resolution list |
| V-Sync | `DisplayServer.window_set_vsync_mode()`: `VSYNC_ENABLED`, `VSYNC_DISABLED`, `VSYNC_ADAPTIVE`, `VSYNC_MAILBOX`; project default `display/window/vsync/vsync_mode` |
| Frame rate cap | `Engine.max_fps` (0 = no cap) |
| Render scale, upscaler | `Viewport.scaling_3d_mode` (`SCALING_3D_MODE_BILINEAR`, `_FSR`, `_FSR2`, `_METALFX_SPATIAL`, `_METALFX_TEMPORAL`, `_NEAREST` from 4.7), `Viewport.scaling_3d_scale`, `Viewport.fsr_sharpness` |
| Anti-aliasing | `Viewport.msaa_3d`, `Viewport.screen_space_aa`, `Viewport.use_taa` |
| Shadows | `RenderingServer.directional_shadow_atlas_set_size()`, `directional_soft_shadow_filter_set_quality()`, `positional_soft_shadow_filter_set_quality()` (`SHADOW_QUALITY_HARD` … `SHADOW_QUALITY_SOFT_ULTRA`), `Viewport.positional_shadow_atlas_size` |
| Textures | `Viewport.anisotropic_filtering_level`; project setting `rendering/textures/default_filters/anisotropic_filtering_level` |
| View distance, LOD | `Camera3D.far`, `Viewport.mesh_lod_threshold` |
| AO, GI, reflections, fog, bloom | `Environment.ssao_enabled`, `ssil_enabled`, `sdfgi_enabled`, `ssr_enabled`, `volumetric_fog_enabled`, `glow_enabled` |
| Brightness | `Environment.adjustment_enabled` + `adjustment_brightness`, or `tonemap_exposure` |
| HDR output | 4.7+: `DisplayServer.window_is_hdr_output_supported()`, `window_request_hdr_output()`, `window_set_hdr_output_max_luminance()`, `window_set_hdr_output_reference_luminance()` |
| Field of view | `Camera3D.fov` |
| Volume | `AudioServer.get_bus_index()`, `set_bus_volume_linear()` or `set_bus_volume_db()`, `set_bus_mute()` |
| Rebinding | `InputMap.action_erase_events()`, `InputMap.action_add_event()`; restore with `InputMap.load_from_project_settings()` |
| Motion blur, grain, shake | No built-in motion blur, film grain or shake: they are project shaders or scripts, so the toggle sets a project flag the effect reads |

## Unity (6.x)

| Setting | API |
|---|---|
| Display mode | `Screen.fullScreenMode`: `FullScreenMode.ExclusiveFullScreen` (Windows only), `FullScreenWindow` (all platforms), `MaximizedWindow` (Windows, macOS), `Windowed` (desktop) |
| Resolution | `Screen.resolutions`, `Screen.SetResolution(width, height, FullScreenMode)` |
| Monitor | `Display.displays`, `Screen.MoveMainWindowTo()` |
| V-Sync | `QualitySettings.vSyncCount` (vertical syncs between frames; 0 = off) |
| Frame rate cap | `Application.targetFrameRate` (-1 = platform default). On desktop it is ignored when `vSyncCount` is not 0; on Android and iOS the default renders at 30 fps |
| Preset | `QualitySettings.SetQualityLevel()`, `QualitySettings.names`, `GetQualityLevel()` |
| Shadows, textures, LOD | `QualitySettings.shadows`, `shadowResolution`, `shadowDistance`, `globalTextureMipmapLimit`, `anisotropicFiltering`, `lodBias`; in URP/HDRP the pipeline asset per quality level holds most of these |
| Anti-aliasing | `QualitySettings.antiAliasing` (MSAA); post AA per camera in URP/HDRP |
| Render scale, upscaler | URP asset `renderScale` and `upscalingFilter` (`UpscalingFilterSelection`: Auto, Linear, Point, FSR, STP); 6.7 adds an Upscaler Priority list for FSR 2/3/4, DLSS 4 and MetalFX packages |
| Post effects | URP/HDRP Volume overrides (Motion Blur, Film Grain, Chromatic Aberration, Bloom): set the override's intensity or `active` from code |
| HDR output | `HDROutputSettings.main.available`, `HDROutputSettings.main.RequestHDRModeChange()` |
| Field of view | `Camera.fieldOfView` |
| Volume | `AudioMixer.SetFloat()` on an exposed parameter in decibels |
| Rebinding | Input System: `PerformInteractiveRebinding()`, `SaveBindingOverridesAsJson()`, `LoadBindingOverridesFromJson()` |

## Unreal Engine 5

| Setting | API (`UGameUserSettings` unless noted) |
|---|---|
| Display mode | `SetFullscreenMode()` with `EWindowMode::Fullscreen`, `WindowedFullscreen`, `Windowed` |
| Resolution | `SetScreenResolution()`, then `ApplyResolutionSettings()` |
| Revert countdown | `ConfirmVideoMode()` marks the mode as confirmed; `RevertVideoMode()` returns to the last confirmed mode. The countdown itself is your UI |
| V-Sync | `SetVSyncEnabled()` (Python: `set_v_sync_enabled`) |
| Frame rate cap | `SetFrameRateLimit()` (0 disables the limit) |
| Render scale | `SetResolutionScaleNormalized()`, `GetRecommendedResolutionScale()`; CVar `r.ScreenPercentage` |
| Upscaler | TSR: `r.AntiAliasingMethod 4` (`EAntiAliasingMethod`: None, FXAA, TemporalAA, MSAA, TSR, SMAA); DLSS, FSR and XeSS through vendor plugins |
| Dynamic resolution | `SetDynamicResolutionEnabled()` |
| Presets and groups | `SetOverallScalabilityLevel()` and the per-group setters (0–4); `RunHardwareBenchmark()` then `ApplyHardwareBenchmarkResults()` |
| HDR output | `SupportsHDRDisplayOutput()`, `EnableHDRDisplayOutput(enable, nits)`, `IsHDREnabled()` |
| Apply and save | `ApplySettings()` applies and saves; `ApplyNonResolutionSettings()`; `SaveSettings()` only saves; `SetToDefaults()` |
| Field of view | Camera component `FieldOfView` or `APlayerCameraManager::SetFOV()` |
| Motion blur, grain, aberration | Post-process settings (motion blur amount, film grain intensity, scene fringe intensity) on the camera or a post-process volume |
| Volume | Sound classes and sound mixes: `UGameplayStatics::SetSoundMixClassOverride()` with a pushed sound mix |
| Rebinding | Enhanced Input user settings; hand to `input-systems` and the Unreal input skill |
| Monitor | No `UGameUserSettings` call; platform-specific |

Lyra keeps device settings (graphics, volume) in a `UGameUserSettings` subclass stored only on the
device, and key bindings in a separate shared settings object that may sync to the cloud: copy that
split.

## O3DE

| Setting | Console variable or call |
|---|---|
| Resolution | `r_width`, `r_height` (starting window size); `r_resolutionMode` 0 renders at the window size, 1 at `r_width`×`r_height` |
| Display mode | `r_fullscreen` (starting state); commands `FullScreenEnter`, `FullScreenExit`; `NativeWindow::SetFullScreenStateOfDefaultWindow()` |
| V-Sync | `vsync_interval` (0 = off) |
| Frame rate cap | `sys_MaxFPS`; applies only when `vsync_interval` is 0 |
| Render scale | `r_renderScale` |
| Presets | Quality groups `q_general` (Low, Medium, High, VeryHigh), `q_graphics`, `q_shadows`; set with `q_general <level>` |
| Shadows and other effects | CVars listed inside each quality level in `.setreg` files (for example `r_shadowResolution` in the docs' example) |

## CRYENGINE

Names come from the CRYENGINE 3 console reference; confirm each in a 5.x build with the console.

| Setting | CVar |
|---|---|
| Preset | `sys_spec` (0 custom, 1 low, 2 medium, 3 high, 4 very high) and `sys_spec_*` groups |
| Display mode | `r_Fullscreen`, `r_FullscreenWindow` (full screen as a window) |
| Resolution | `r_Width`, `r_Height` |
| V-Sync | `r_VSync` |
| Frame rate cap | `sys_MaxFPS` (only when V-Sync is off; -1 removes the limit) |
| Anti-aliasing | `r_AntialiasingMode` |
| Brightness, gamma | `r_Brightness`, `r_Gamma` |
| HDR rendering | `r_HDRRendering` (internal HDR, not HDR display output) |
| Motion blur | `r_MotionBlur` |
| Chromatic aberration | `r_ChromaticAberration` |

## Persistence per engine

| Engine | Where | Notes |
|---|---|---|
| Godot | `ConfigFile` saved to `user://settings.cfg`; `save()`, `load()`, `set_value()`, `get_value()`, `has_section_key()` | One section per tab. |
| Unity | JSON file in `Application.persistentDataPath` (recommended) or `PlayerPrefs` | PlayerPrefs lives in the Windows registry, a macOS plist or a Linux config folder, unencrypted; a JSON file is easier to version, back up and delete. |
| Unreal | `UGameUserSettings` config (`GameUserSettings.ini` in the project's saved config folder) | Subclass it for game-specific settings; add a version field and migrate in `LoadSettings`. |
| O3DE | No player settings file documented; write a JSON or `.setreg` file under the writable `@user@` alias and apply its CVars at start | Verify the alias path per platform. |
| CRYENGINE | A user `.cfg` file of CVar lines executed at start | Confirm the file name and load order in your build. |

## Gaps to verify

- Unity URP property names change between URP versions; 6.7 moved upscaler choice to a priority
  list. Read the URP manual for the installed version.
- Unreal monitor selection and Enhanced Input user settings differ between 5.x versions.
- O3DE and CRYENGINE have no documented player-facing settings framework; the tables list the
  CVars only.
