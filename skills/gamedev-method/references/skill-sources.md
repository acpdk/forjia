# Sources of gamedev-method

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot GUT command line: https://gut.readthedocs.io/en/latest/Command-Line.html
- Unity Test Framework, running tests from the command line: https://docs.unity3d.com/Packages/com.unity.test-framework@latest
- Unreal automation test framework: https://dev.epicgames.com/documentation/en-us/unreal-engine/automation-test-framework-in-unreal-engine
- Git LFS file locking: https://github.com/git-lfs/git-lfs/wiki/File-Locking
- Conventional Commits: https://www.conventionalcommits.org
- Godot latency settings and defaults: `doc/classes/ProjectSettings.xml` and `Input.xml` of Godot 4.7
  (https://github.com/godotengine/godot/tree/4.7-stable/doc/classes); the cap under the refresh rate:
  https://docs.godotengine.org/en/4.8/tutorials/rendering/jitter_stutter.html
- Unity queued frames: https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/qualitysettings/maxqueuedframes ;
  DSP Buffer Size: https://docs.unity.com/en-us/engine/6000.6/manual/unity-editor/editor-settings-reference/comp-manager-group/class-audio-manager
- Unreal frame syncing (values read on the 4.27 page, because the 5.x page did not load its text):
  https://docs.unrealengine.com/4.27/en-US/SharingAndReleasing/LowLatencyFrameSyncing ; audio buffers:
  https://dev.epicgames.com/documentation/unreal-engine/platform-audio-settings-in-unreal-engine
- Browser audio latency (`latencyHint`, default `interactive`):
  https://developer.mozilla.org/en-US/docs/Web/API/AudioContextOptions
- V-Sync back pressure and the parts of system latency:
  https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide
- The other rules of `responsiveness.md`, and its 3 frames, are common practice.
- Last verified: 2026-12.
