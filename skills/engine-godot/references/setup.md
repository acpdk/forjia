# Godot 4: install, plugins and settings for AI work

Contents: install · export templates · .NET · plugins (GUT, gdUnit4) · project settings ·
editor settings · CI machine · checks

## Install

Run `forjia setup plan` first; it reads `env/tools.yaml` and prints the right command for the OS.

| OS | Command | Notes |
|---|---|---|
| Windows | `winget install -e --id GodotEngine.GodotEngine` or `scoop bucket add extras` + `scoop install extras/godot` | C#: `winget install -e --id GodotEngine.GodotEngine.Mono` + .NET SDK |
| macOS | `brew install --cask godot` | C#: `brew install --cask godot-mono` |
| Linux | `flatpak install -y flathub org.godotengine.Godot` | or the official archive from godotengine.org/download |

Package managers may lag behind or jump ahead of the project's version. When `game.yaml` pins a
version that differs from the installed one, download that exact build from
https://godotengine.org/download/archive/ and point forjia to it (`forjia env detect` shows
which binary it found). Never open a project in a newer minor version without the user's
agreement: the editor rewrites files on save and older editors may not read them back.

## Export templates

Needed by `forjia engine build`.

`forjia setup apply --yes` downloads `Godot_v<version>-stable_export_templates.tpz` for the
installed Godot (read from `godot --version`) and unpacks it into the templates folder Godot
reads (`~/.local/share/godot/export_templates/<version>/` on Linux). No editor window is needed.

The templates' version string must equal the editor's exactly.

## .NET

C# projects need the .NET editor build and the .NET SDK version the release notes name (Godot 4.8:
.NET 10 SDK per the version baseline). Web export does not support C# in 4.x; check the Godot
release notes before promising a C# web build.

## Plugins

| Plugin | When | Install | Purpose |
|---|---|---|---|
| GUT | always (indie and up) | `forjia setup apply --yes` copies the latest release into `addons/gut` and enables it in `project.godot` | `forjia engine test` runs it headless |
| gdUnit4 | optional | same as GUT, into `addons/gdUnit4` | alternative runner with scene runners |

Install the plugin version that states support for the project's Godot minor version. Commit the
`addons/` folder so CI and teammates get the same version.

## Project settings for AI work

Set once, commit `project.godot`.

| Setting | Value | Why |
|---|---|---|
| Debug > GDScript > Warnings > Untyped Declaration | Warn (Error for aa/aaa) | static types make AI-written code checkable |
| Debug > File Logging > Enable File Logging | on (default on desktop) | `forjia engine logs` reads the file |
| Application > Run > Main Scene | set | `run` and `capture` without `--scene` |
| Rendering > Renderer > Rendering Method | Forward+ / Mobile / Compatibility per target | chosen before the first import |
| Rendering > Textures > VRAM Compression > Import ETC2 ASTC | on when targeting mobile | otherwise mobile exports fail or bloat |
| Physics > Common > Physics Ticks per Second | 60 | headless runs use `--fixed-fps 60` |
| Display > Window > Stretch > Mode / Aspect | `canvas_items` / `expand` for most 2D and UI | consistent captures at any resolution |

## Editor settings

- Text Editor > Behavior > Files > Trim Trailing Whitespace On Save: on (clean diffs).
- Text Editor > Behavior > Indent > Type: Tabs (GDScript style guide default).
- FileSystem > Import > Blender: set the Blender path only if the project imports `.blend` directly.
- Network > Language Server: on (default) so external editors and agents get diagnostics.

## CI machine

- Use the official Linux editor binary (no display needed for `--headless`).
- Install export templates into the user data folder
  (`~/.local/share/godot/export_templates/<version>/`).
- Run `godot --headless --path P --import` once before tests or exports so the import cache exists.
- Capture needs `xvfb` and Mesa (OpenGL 3.3) or a GPU runner.

## Checks

- `forjia env detect` lists the Godot binary and version.
- `forjia engine project.info` returns the project version.
- `forjia engine test` returns exit 3 if no test addon is installed.
- `forjia doctor` confirms the tools in `game.yaml` respond.
