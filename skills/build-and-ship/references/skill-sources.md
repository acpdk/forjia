# Sources of build-and-ship

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot, Exporting projects (templates, `export_presets.cfg` vs `.godot/export_credentials.cfg`, command line export, extensions, relative paths): https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html
- Godot command line tutorial (`--export-release`, `--export-debug`, `--export-pack`, `--headless`): https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Godot, Exporting for the web (thread support, cross-origin isolation headers, itch.io compatibility): https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html
- itch.io HTML5 upload limits: https://itch.io/docs/creators/html5
- Android App Bundle FAQ (500 MB base module, 4 GB per device): https://developer.android.com/guide/app-bundle/faq
- Unity command line arguments (`-buildTarget`, `-executeMethod`, `-batchmode`): https://docs.unity3d.com/Manual/EditorCommandLineArguments.html
- Unreal BuildCookRun via forjia's command builder (`src/forjia/engines/unreal.py`); Unreal packaging docs: https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project
- Last verified: 2026-12.
