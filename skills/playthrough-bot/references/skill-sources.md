# Sources of playthrough-bot

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot command line (`-s`, `--headless`, `--fixed-fps`, `--write-movie`):
  https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Godot `Input.parse_input_event` and `InputEventAction`:
  https://docs.godotengine.org/en/stable/classes/class_input.html
- Unity Input System, queueing state events for testing:
  https://docs.unity3d.com/Packages/com.unity.inputsystem@1.11/manual/Testing.html
- Unreal Enhanced Input, injecting input:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine
- Touch input: https://chromedevtools.github.io/devtools-protocol/tot/Input/#method-dispatchTouchEvent;
  phone emulation: https://playwright.dev/docs/emulation. A phone is 360 CSS pixels wide and a tablet
  has 2 pixels per CSS pixel: common practice.
- Playwright keyboard and video: https://playwright.dev/docs/input, https://playwright.dev/docs/videos
- Building games with a debug state interface and browser-driven tests:
  https://developers.openai.com/ja-JP/blog/how-to-build-games-with-astra
- Last verified: 2026-12-19 (Godot 4.8 and Chromium through Playwright run in the tests; the
  Unity and Unreal bridges follow the documentation and work in the maintainer's own use, 2026-12-25).
