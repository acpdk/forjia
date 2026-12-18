---
name: settings-and-options
description: >
  Designs the settings menu content and behaviour: graphics quality presets (Low to Ultra plus
  Custom, auto-detected on first launch), resolution, display mode, V-Sync, frame cap, render
  scale and upscalers (FSR, DLSS, XeSS, TSR, STP), brightness, comfort toggles, audio sliders per
  bus, control rebinding, live apply, display revert countdown and a versioned config file per
  engine, checked by script. Use for "graphics settings", "options menu", "quality presets" or
  settings that do not save. Not for menu layout and navigation (use menu-system) or visual style
  (use ui-art-direction).
---

# Settings and options

Deliver a complete settings menu that players trust: graphics presets that match their hardware
on first launch, every display change protected by a revert countdown, audio sliders on the mix
buses, rebindable controls, comfort effects that can be turned off, and a versioned config file
that survives updates. A settings spec in JSON describes it all and a checker proves the rules.

## When to use

- A game needs its options or settings menu, or a new tab (graphics, audio, controls).
- The person asks how graphics quality works: presets, auto-detect, upscalers, frame cap.
- Settings reset after an update, a display change leaves a black screen, or presets lie.
- A port to Steam Deck, a handheld or a console needs different defaults.

**Not this skill:** menu screens, focus and navigation (`menu-system`, `ui-hud-design`); visual
style of the menu (`ui-art-direction`); rebinding internals and conflict checks (`input-systems`,
upstream); frame budgets and the benchmark route (`performance-budgets`); bus layout and loudness
(`audio-mix`); subtitle and assist options in depth (`accessibility`); translated labels
(`localization`).

## Inputs

- `game.yaml`: `targets`, `scope`, `dims`, `budgets` (frame rate target from
  `performance-budgets`).
- The mix sheet from `audio-mix` (bus names), the input map from `input-systems`, the
  accessibility checklist if it exists.
- `.forjia/decisions.json`: read it first; ask only the cards below that are not recorded.
- Decide yourself and say what you chose: persistence keys, file format, apply mode per setting,
  revert time, slider ranges.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much control over graphics do players get? | presets plus full options and Custom (PC players expect it) / presets plus a few key options: resolution, frame cap, upscaler / presets only, like most console games | *Always*, at step 1 |
| Which effects can players turn off? | every motion and screen effect: camera shake, motion blur, head bob, film grain, chromatic aberration, flashes / only camera shake and motion blur (the minimum) | *Always*, at step 2 |
| Which quality does the game start with? | detected from the player's hardware with a short test (best first impression) / always Medium (simple, safe) / Low on handhelds, Medium elsewhere | at step 3 |
| Should the game offer upscaling? | the engine's own upscaler plus vendor ones it supports (more frames on weak PCs) / engine upscaler only (less to test) / none, render at full resolution (2D or very light games) | at step 4, 3D games |
| What frame rate limit is the default? | match the screen's refresh with V-Sync on (smooth, no tearing) / a 60 fps cap / a 30 or 40 fps cap on handhelds (longer battery) | at step 4; skip when the `performance-budgets` frame target already decides it |
| How much can players rebind? | every action on keyboard, mouse and gamepad / keyboard and mouse only / pick from a few ready-made layouts | *Always*, at step 5 |

## Workflow

1. **List the tabs** from the control card: Graphics, Display, Audio, Controls, Gameplay,
   Language, Accessibility. Hide a tab that would hold nothing on a platform.
2. **Fill Display**: display mode (windowed, borderless, exclusive), resolution, monitor,
   V-Sync, frame cap, field of view (3D), brightness calibration screen, HDR toggle when the
   display supports it, and the comfort toggles chosen on the effects card.
3. **Build the presets** Low, Medium, High, Ultra plus Custom from the
   [graphics presets](references/graphics-presets.md) table; ask the start-quality card and
   wire first-launch detection.
4. **Add render scale and upscalers** per the upscaling and frame-cap cards, using each
   vendor's mode names and defaults.
5. **Fill Audio and Controls**: master, music, effects, voice, ambience sliders mapped to the
   `audio-mix` buses; mono audio. Rebinding per the rebinding card for keyboard, mouse and
   gamepad, sensitivity, invert Y, hold or toggle, vibration, glyph style. Hand rebinding logic
   to `input-systems`.
6. **Link Gameplay, Language and Accessibility**: difficulty and assists from `accessibility`
   and `combat-design`, subtitle options from `accessibility`, language list from
   `localization`.
7. **Set behaviour per setting**: apply `live` with preview where the engine allows,
   `on-confirm` for display changes with a revert countdown, `restart` only when unavoidable and
   labelled. Each tab gets "Reset to defaults" for that tab only.
8. **Write the spec** to `docs/settings-spec.json` in the
   [settings spec format](references/settings-spec-format.md), starting from
   [the example](assets/settings-spec.example.json). Run
   `python scripts/check_settings.py docs/settings-spec.json`; fix until exit 0.
9. **Implement persistence** with the [engine API map](references/engine-api-map.md): one user
   config file per device, `schema_version` field, unknown keys ignored, invalid values clamped
   to range or reset to default, written on Apply and on menu close.
10. **Test the gates** below and show the person the menu captures (in a one-shot run, save them
    for the reviewer and the final report).

## Defaults

| Item | Default | Source |
|---|---|---|
| Display revert countdown | 15 s, reverts unless the player confirms | common practice |
| Unreal revert | `ConfirmVideoMode()` / `RevertVideoMode()` | Unreal API |
| Quality levels | Low, Medium, High, Ultra, plus Custom | common practice; Unreal maps 0–3, 4 = Cinematic |
| First launch | detect once, save, never override a saved choice | common practice |
| Unknown hardware | Medium | common practice |
| Frame cap with V-Sync on | display refresh; caps of 30, 60, 120 and unlimited offered | common practice |
| Volume sliders | 0–100 shown, mapped to decibels on the bus; master 100 | common practice |
| Motion blur, shake, head bob | an option to turn each off | XAG 117 |
| Motion blur default | off or low | common practice |
| Field of view | adjustable in 3D games | Game Accessibility Guidelines |
| Separate volumes | effects, speech, music at least | Game Accessibility Guidelines |
| Steam Deck default | playable at 30 fps at 800p; 1280×800 preferred | Steamworks Deck compatibility |
| Steam Deck text | never under 9 px at 1280×800, aim for 12 px | Steamworks Deck compatibility |
| Graphics settings storage | per device, outside Steam Cloud data | Steamworks hardware recommendations |
| Upscaler defaults | DLSS Auto; XeSS Balanced at 1080p or below, Performance above | vendor guides |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Audio master, music and effects; display mode; one quality toggle; settings saved. Checker passes. |
| indie | Full tabs, four presets plus Custom, auto-detect by benchmark or Medium, revert countdown, rebinding, versioned config, Steam Deck defaults. |
| aa | Per-setting cost tags, video memory meter, upscalers from all vendors the engine supports, HDR calibration, controller profiles, settings migration tests per release. |
| aaa | Platform certification settings per console, telemetry of chosen presets to tune defaults, per-device profiles, automated menu tests for every setting on every platform. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Spec complete | `python scripts/check_settings.py docs/settings-spec.json --json` | exit 0, `data.problems` empty |
| Display revert | capture of the countdown and a log after waiting it out | mode returns to the previous one with no input |
| First launch | log from a fresh user profile | detected preset saved and shown; second launch keeps it |
| Survives updates | test loading an old config file with an unknown key and an out-of-range value | game starts; unknown key ignored; value clamped |
| Readable on handheld | `forjia engine capture --resolution 1280x800` of every tab | no clipping; smallest text ≥ 9 px |
| Frame rate per preset | `performance-budgets` frame stats on the route for each preset | each preset meets its stated target on its reference device |

## Gotchas

- **Resolution list in borderless mode** → the choice does nothing, because borderless always
  uses the monitor size → offer render scale in borderless; resolution in windowed or
  exclusive.
- **Display change applied with no countdown** → black screen on an unsupported mode → apply
  on confirm with an auto revert.
- **Unity frame cap ignored** → `targetFrameRate` does nothing while `vSyncCount` is not 0 on
  desktop → disable the cap control while V-Sync is on, or set V-Sync off.
- **O3DE or CRYENGINE cap ignored** → `sys_MaxFPS` only applies with V-Sync off → same fix.
- **Preset applied over manual changes on every launch** → player tweaks vanish → save the
  values, detect only once.
- **Preset label still says High after a manual change** → players report wrong settings →
  switch the label to Custom.
- **Settings file from an old version crashes the game** → load with defaults for missing keys,
  ignore unknown keys, clamp values, migrate by `schema_version`, keep a backup.
- **Graphics settings synced by Steam Cloud** → the desktop's Ultra lands on a Steam Deck →
  save them per device.
- **Slider moves volume linearly in decibels or amplitude without a curve** → the bottom half
  does nothing audible → map the slider through a perceptual curve to dB.
- **Reset to defaults resets every tab** → players lose bindings when fixing audio → reset only
  the open tab, with a confirmation.
- **Upscaler modes renamed** ("Smooth", "Sharp") → players cannot compare games → use the
  vendor's mode names; show only modes the hardware supports.
- **Motion blur and shake on with no off switch** → motion sickness → off option for every
  listed effect; the checker fails without it.
- **Settings locked by hardware** → players cannot fix a wrong guess → set defaults per device,
  never hide options.

## Explain to the user

"I built the settings menu. On first launch the game tests the player's computer and picks a
quality preset (Low to Ultra) that keeps it smooth; players can change it or tune each option,
and the label then shows Custom. Screen changes undo themselves after 15 seconds unless the
player confirms, so nobody gets stuck on a black screen. Volumes, controls and comfort options
like turning off camera shake are all there, and the settings survive game updates."

## Resources

- [Graphics presets](references/graphics-presets.md): read at steps 3–4 for the preset table,
  engine quality levels, upscaler modes and ratios, first-launch detection and handheld defaults.
- [Engine API map](references/engine-api-map.md): read at step 9 for the API behind each setting
  in Godot, Unity, Unreal, O3DE and CRYENGINE, and where each engine saves settings.
- [Settings spec format](references/settings-spec-format.md): read at step 8 to write the spec.
- [Example spec](assets/settings-spec.example.json): copy at step 8.
- `scripts/check_settings.py`: run at step 8 and before each release. `--json`; exit 0 pass,
  1 problems, 2 bad input.

## Related skills

- `engine-optimization`: what each preset level costs and where to cut.
- `performance-budgets`: frame rate targets, worst 1 % metric and the benchmark route the
  presets and auto-detect are measured with.
- `menu-system`: screens, flow and navigation that hold these settings.
- `ui-hud-design`: readability, focus and scaling of the settings screens.
- `ui-art-direction`: visual style of sliders, toggles and tabs.
- `accessibility`: subtitles, assists, colour and motion options in depth.
- `audio-mix`: the buses the volume sliders drive.
- `localization`: the language list and translated setting labels.
- `input-systems` (upstream): rebinding logic, conflicts and glyphs.
- `decision-cards`: how every question here is asked.

## Sources

- Xbox Accessibility Guideline 117, visual distractions and motion settings:
  https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/117
- Game Accessibility Guidelines, basic and intermediate:
  https://gameaccessibilityguidelines.com/basic/ and
  https://gameaccessibilityguidelines.com/intermediate/
- Steamworks, Steam Deck compatibility: https://partner.steamgames.com/doc/steamdeck/compat
- Steamworks, hardware recommendations:
  https://partner.steamgames.com/doc/steamhardware/recommendations
- Steamworks, ISteamUtils: https://partner.steamgames.com/doc/api/ISteamUtils
- NVIDIA DLSS Programming Guide (March 2026):
  https://github.com/NVIDIA/DLSS/blob/main/doc/DLSS_Programming_Guide_Release.pdf
- AMD FSR Upscaling 4 manual: https://gpuopen.com/manuals/fsr_sdk/techniques/super-resolution-ml/
- Intel XeSS-SR Developer Guide:
  https://www.intel.com/content/www/us/en/developer/articles/technical/xess-sr-developer-guide.html
- Unreal scalability reference:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-reference-for-unreal-engine
- Unreal GameUserSettings (Python API):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/GameUserSettings
- Unreal TSR and anti-aliasing:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/temporal-super-resolution-in-unreal-engine
  and https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/EAntiAliasingMethod
- Unreal Lyra scalability and settings:
  https://dev.epicgames.com/documentation/unreal-engine/scalability-and-device-profiles-in-lyra-sample-game-for-unreal-engine
- Unity resolution scale and upscalers:
  https://docs.unity.com/en-us/engine/6000.7/manual/cameras/resolution-scale/introduction
- Unity STP:
  https://docs.unity.com/en-us/engine/6000.7/manual/cameras/urp/change-resolution-scale-urp/stp-upscaler
- Unity scripting API (FullScreenMode, QualitySettings, Application.targetFrameRate,
  PlayerPrefs): https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/
- Unity URP UpscalingFilterSelection:
  https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.0/api/UnityEngine.Rendering.Universal.UpscalingFilterSelection.html
- Godot class reference (Viewport, DisplayServer, Engine, ConfigFile, Environment,
  RenderingServer, AudioServer, InputMap), from the engine's doc/classes sources for 4.6–4.8:
  https://docs.godotengine.org/en/stable/classes/class_viewport.html and
  https://github.com/godotengine/godot/tree/master/doc/classes
- O3DE Quality System: https://docs.o3de.org/docs/user-guide/optimization/quality/ and engine
  source (`r_width`, `r_fullscreen`, `r_renderScale`, `vsync_interval`, `sys_MaxFPS`):
  https://github.com/o3de/o3de
- CRYENGINE 3 console reference, `sys_` and `r_` CVars:
  https://www.cryengine.com/docs/static/engines/cryengine-3/categories/9895942/pages/9215965 and
  https://www.cryengine.com/docs/static/engines/cryengine-3/categories/9895942/pages/9215962
- Last verified: 2026-12-17.
