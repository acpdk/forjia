# Visual capture

Read when a change is visual (lighting, materials, UI, VFX, camera, level art) or when capture
fails headless.

## Before and after

1. Record the inputs: scene path, camera node, resolution, random seed, time of day or any
   animated state, and the commit you start from.
2. Capture *before* on the starting commit (stash or a clean worktree), *after* on the change.
   Same scene, camera, seed and resolution, or the comparison means nothing.
3. Name the files `before.png` and `after.png` in `.forjia/verify/` and put both in the PR or
   report side by side.
4. Fix the seed in the game code path used for captures (a command-line argument or an
   environment variable the game reads), so procedural content and particles repeat.
5. For animated content, capture after a fixed number of frames or seconds, never "whenever".

## What to look for

- The intended change is visible and nothing else moved.
- No magenta or checkerboard (missing texture or shader), no black frame (no camera, no light,
  failed renderer), no stretched UI (wrong anchors at this resolution).
- UI: capture at 1280x720 and at the smallest target resolution; text must stay readable.

## Headless and no-GPU machines

- Godot `--headless` uses a dummy renderer that draws nothing: capture needs a display or a
  virtual one (for example `xvfb-run` on Linux) and a working GPU driver or software renderer.
- Unity `-batchmode -nographics` cannot render; omit `-nographics` for captures.
- Unreal captures need a rendering device; on CI without a GPU, say the visual check moves to
  the reference hardware.
- When capture is impossible here, write the numbered steps for the user to take the screenshot
  and ask them to attach it. Never describe an image you did not see.
