# Mobile and handheld

Contents: why handhelds differ; sustained performance; frame targets and caps; Steam Deck;
phones and tablets; battery; per-engine tools; the handheld checklist.

## Why handhelds differ

- Power and heat limits: the chip slows down when it gets hot, so the first minutes are faster
  than the rest of the session.
- Shared memory between CPU and GPU, and less of it.
- Small screens at short distance: lower render resolution often looks fine; text and UI must
  stay sharp.
- Battery: every millisecond saved is also battery saved.

## Sustained performance

- Never judge a handheld from a two-minute run. Run the benchmark route in a loop for at least
  10 minutes (the `performance-budgets` soak rule), and longer per the soak card.
- Compare the median frame time of the first minute with the last minute. A rise with flat
  memory is thermal throttling.
- Keep 20–30 % of the frame free on mobile so the game survives throttling (upstream
  `performance-optimization`).
- Test at room temperature, unplugged and plugged in, and note the power mode.
- Fixes: a lower frame cap (less heat), a lower render scale, cheaper shadows and post on the
  handheld preset; avoid running the GPU flat out in menus (cap menus too, common practice).

## Frame targets and caps

- A steady lower rate feels better than an unsteady higher one; cap to a rate the device holds
  for the whole soak (common practice).
- The cap must divide the display refresh evenly, or use a refresh rate the device can switch
  to: for example 30 or 60 on a 60 Hz screen (common practice).
- The frame target and cap per platform are recorded in `performance-budgets`; the cap option
  lives in `settings-and-options`.

## Steam Deck

- Valve's Verified review requires a default configuration with a playable frame rate: "30fps
  at 800p" (Steamworks Steam Deck compatibility page). Native resolution 1280×800 is
  recommended (1280×720 also accepted as a recommendation).
- 40 fps with the screen set to 40 Hz is a popular handheld target (common practice; not a
  Valve requirement (unverified)). Offer it as a preset only after measuring it holds.
- Measure with the device's performance overlay or MangoHud logging (see `performance-budgets`
  for capture formats).
- Ship a handheld preset that is selected automatically on the Deck (`settings-and-options`).

## Phones and tablets

- Unity Android and iOS default to 30 fps unless `Application.targetFrameRate` is set (upstream
  `performance-optimization`).
- Unity **Adaptive Performance** package reports thermal state and warning levels on supported
  devices and can scale quality automatically; read its thermal metrics in the soak log.
- iOS and macOS: Xcode Instruments **Game Performance** template combines Time Profiler, Thermal
  State, GPU, Display and Metal tracks; it shows skipped frames, GPU stages and thermal state
  together.
- Android: Android GPU Inspector for GPU counters and frame profiling (Vulkan or OpenGL on
  ANGLE; Android 11+, supported devices, debuggable app).
- Tile-based mobile GPUs punish overdraw, full-screen post effects and render target switches
  (Godot GPU optimization docs; common practice).
- Mid-range devices first: a flagship hides problems (common practice).

## Battery

- A frame cap saves battery on top of heat; a 30 or 40 fps preset helps long sessions (common
  practice).
- Measure drain over the soak where the platform reports it; compare presets on the same
  device and charge level.

## Per-engine tools

- **Godot**: Mobile renderer for phones; `rendering/scaling_3d/scale` and `.mobile` project
  setting overrides (for example `directional_shadow/size.mobile`) keep a separate mobile tier.
- **Unity**: Adaptive Performance; URP asset per quality level; Profiler attached over USB to a
  Development build.
- **Unreal**: device profiles and scalability groups per platform (unverified details per
  version); `stat unit` on device.
- **O3DE**: (unverified) mobile support and tools per release.
- **CRYENGINE**: `sys_spec` levels in `r_DisplayInfo` show the active spec; handheld tooling
  (unverified).

## The handheld checklist

1. Handheld preset exists and is chosen automatically on the device.
2. Route passes `frame_stats.py` on the device with the preset.
3. 10+ minute soak: last-minute median within the budget, memory within the limit.
4. Menus and pause screens capped.
5. Text readable at the device's resolution (capture checked by the person).
6. Results logged in `docs/perf-log.json` with `platform` set to the device.
