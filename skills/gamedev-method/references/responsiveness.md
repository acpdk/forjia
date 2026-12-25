# Fast, stable and immediate

Contents: the order, input, video, audio, stability, settings per engine, what to measure.

Applies to every game, engine and scope, from the first playable build. It adds no task: it says how
the code of each task is written and which existing check proves it.

## The order

1. **Never crash, hang or lose progress.**
2. **Even frames inside the budget**, judged on the worst 1 %. A missed frame is also input lag.
3. **The shortest path from a press to its picture and its sound**, without breaking 1 and 2.
4. **More average speed or more detail**, only with what is left.

A setting that lowers latency costs frames, power or audio safety. Keep it only when the worst 1 % still
holds on the weakest device and no sound crackles. An online game adds the network's own delay:
`netcode-authoritative` and `rollback-netcode` own hiding it.

## Input

- Read input, run the rules, move the camera, draw: in that order, in the same frame. Reading after the
  rules, or a camera that follows before the player moves, costs a whole frame each.
- A device without events (a gamepad in the browser) is polled right before the rules run.
- With fixed-step rules, keep each press until a step uses it: a frame can hold no step, and a press read
  only in the frame is lost. Never wait for the release of a button when the press can act.
- Show something in the first frame of every action: a pose, a sound, a pressed state. A windup is design; a
  windup with no sign that the press counted is lag.
- No smoothing on aim or on the pointer unless the player turns it on. Smoothing on movement is counted
  as delay.
- Menus answer on the press too: no transition blocks the next input.

## Video

- Do the frame's work once: no waiting on the GPU (readback), the disk or the network inside a frame.
- Every frame queued ahead of the screen adds one frame of delay. Lower the queue when the GPU has room.
- A game limited by the GPU fills that queue: keep the GPU under the budget, not at it.
- V-Sync removes tearing and adds delay. Leave it on by default, let the player turn it off, and with a
  variable refresh screen cap just under its refresh rate.
- Draw what a fixed step moves between its last two steps, or it trembles. That costs up to one step
  of delay: use a shorter step when it is felt, not an uneven picture.
- Frame generation raises the frame count and not the response: never count its frames as speed.

## Audio

- Start the sound in the frame of its event, from the same code that starts the picture.
- Short sounds are decoded in memory before play begins. Streaming is for music and long ambience.
- No silence at the start of a file (`forjia audio normalize` trims it).
- Ask for the smallest output buffer that does not crackle on the weakest device.
- In the browser play effects through one `AudioContext`, never an `<audio>` element per effect.
- Rhythm and lip sync follow the audio clock and subtract the output latency (`audio-design`).

## Stability

- After loading, a frame allocates nothing that grows with time: reuse objects, bound every list, free what
  a level leaves behind.
- Compile shaders, decode sounds and build pools behind the loading screen, not on first use.
- Spread long work (paths, generation, saves) over frames or another thread, with a limit per frame.
- Declare the most enemies, particles and voices at once, and test the game at that limit.
- Cap the time step after a pause, so one slow frame does not cause a chain of slow ones.

## Settings per engine

Start from the engine's default; change one at a time and measure.

| Engine | Picture | Sound | Input |
|---|---|---|---|
| Godot 4 | `rendering/rendering_device/vsync/swapchain_image_count` (default 3): 2 saves up to one frame with V-Sync on, but a missed frame then halves the rate. `frame_queue_size` (default 2) | `audio/driver/output_latency` 15 ms, 50 ms on the web, ignored on Android; read the real one with `AudioServer.get_output_latency()` | `Input.use_accumulated_input = false` for aim or drawing; on Android `input_devices/buffering/agile_event_flushing` |
| Unity 6 | `QualitySettings.maxQueuedFrames` (default 2 on PC; Direct3D 11 and 12 and Vulkan only): 1 lowers latency and may lower the rate | Audio settings, DSP Buffer Size: Best Latency, Good Latency or Best Performance | Read presses in `Update` and hand them to `FixedUpdate` |
| Unreal 5 | `r.GTSyncType` 0, 1 or 2 (2 syncs the game to the screen's present; where unsupported it acts as 1), then lower `rhi.SyncSlackMS` until frames drop | Platform audio settings: Callback Buffer Size and Number of Buffers to Enqueue, lower is quicker | Enhanced Input actions on `Started`, not `Completed` |
| three.js, browser | The runtime draws at most 60 frames a second; `startGame({ maxFps: 120 })` when the game asks for quick reactions and the weakest device holds it | `new AudioContext()` already asks for `interactive`, the lowest latency; never `playback` for effects | The runtime reads the pads before the scripts; keep a press for the fixed step |

O3DE and CRYENGINE: the same rules; look up the setting in the engine's own documentation.

## What to measure

| What | How | Pass |
|---|---|---|
| The game's own delay | A `response` step per action in a bot route (`playthrough-bot`, routes): counts frames from the press to the first change, the same on any computer | 3 frames or fewer |
| Even picture | A `smooth` step (browser); frame times of the route (`performance-budgets`) | exit 0; worst 1 % inside the budget |
| Stability | The bot's full run, no errors in `forjia engine logs`; the memory soak of `engine-optimization` where the scope asks for it | no error, memory flat |
| The whole chain, with screen and speakers | A person films the button and the screen at 240 frames a second (`game-feel`, timing windows) | recorded; report it as not measured until someone does |

The bot does not see the driver's queue, the screen or the sound card: say so, never call it total latency.
