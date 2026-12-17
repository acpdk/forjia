# Godot 4: the twelve contract operations

Contents: access levels · operation table · project.create · project.info · asset.import ·
scene.create and scene.add (text scene rules) · script.add · input.map · run · capture · logs ·
test · build · helper scripts (`--script`, `@tool`, post-import) · MCP

Every operation is available at CLI level through `forjia engine <op>`. The raw Godot command is
given so you can run it when forjia is missing, or understand a failure. `godot` below is the
editor binary (`Godot_v4.8-stable_*`, `godot` from a package manager, or the Flatpak
`flatpak run org.godotengine.Godot`). Always pass `--path PROJECT` so the right project loads.

## Access levels

| Level | When | How |
|---|---|---|
| MCP | Optional. `engine.access` lists `mcp` and the godot-ai plugin is running | Use its tools to inspect the live editor; forjia does not route Godot operations to MCP |
| CLI | Default for every operation | `forjia engine <op>`; raw commands below |
| Manual | Only for things that need a person: installing templates, signing keys, playing | Numbered steps, then a CLI check |

## Operation table

| Operation | forjia | Raw Godot (what forjia runs) | Verified by |
|---|---|---|---|
| project.create | `project.create --path DIR --name N --template 2d/3d --version 4.8` | writes `project.godot` + `main.tscn`, then `godot --headless --path DIR --import` | `data.errors` empty |
| project.info | `project.info` | reads `project.godot` (no Godot run) | — |
| asset.import | `asset.import --file F [--dest res://...]` | copy, then `godot --headless --path P --import` | a `.import` file next to the asset, no error lines |
| scene.create | `scene.create --name N --kind 3d/2d/ui` | writes `res://scenes/N.tscn` (`[gd_scene format=3]`) | file exists; `run --scene` loads it |
| scene.add | `scene.add --scene S (--asset A or --primitive box/sphere/capsule/cylinder/plane/camera/light) [--name] [--parent] [--position x,y,z]` | edits the `.tscn` text | node in the file; `run --scene S` clean |
| script.add | `script.add --path res://scripts/x.gd (--code or --code-file) [--scene S]` | writes the file, attaches to the scene root, then `godot --headless --path P -s check_script.gd -- res://scripts/x.gd` | `compiles: true` |
| input.map | `input.map --actions JSON-or-file` | writes `[input]` in `project.godot` | `project.info` lists the actions |
| run | `run [--scene S] --seconds 5` | `godot --path P --headless --fixed-fps 60 --quit-after 300 [S]` | no error lines, not timed out |
| capture | `capture [--scene S] [--resolution 1280x720] [--out F]` | `godot --path P -s capture.gd --rendering-driver opengl3 --resolution WxH -- S OUT W H 30` (with `xvfb-run -a` on Linux without a display) | PNG exists, `blank` false |
| logs | `logs [--since 30m]` | reads `.forjia/logs/godot-*.log` and `user://logs/*.log` | — |
| test | `test [--suite res://test]` | GUT: `godot --path P --headless -s res://addons/gut/gut_cmdln.gd -gdir=SUITE -ginclude_subdirs -gexit`; gdUnit4: `godot --path P --headless -s -d res://addons/gdUnit4/bin/GdUnitCmdTool.gd -a SUITE --ignoreHeadlessMode` | exit 0, failed = 0 |
| build | `build --preset NAME` or `--platform P` `[--configuration debug] [--out F]` | `godot --path P --headless --export-release "NAME" OUT` (`--export-debug` for debug) | artifact exists |

`--quit-after` counts iterations, so forjia passes `seconds × 60` with `--fixed-fps 60`.

## project.create

- Use `--version` from `game.yaml`. The forjia default is 4.5 when `--version` is omitted, below the
  4.8 baseline, so always pass it.
- forjia writes `config_version=5`, `config/name`, `run/main_scene`, `config/features` and a
  minimal `.gitignore`. Replace the `.gitignore` with `env/gitignore/godot.gitignore` and add
  `env/gitattributes/common.gitattributes` + `godot.gitattributes` as `.gitattributes`.
- Renderer: leave the default (Forward+) for desktop 3D. For web or low-end 2D set
  `rendering/renderer/rendering_method="gl_compatibility"` in `project.godot` before the
  first import.

## project.info

Returns name, version (from `config/features`), main scene, scene list, autoloads, input actions,
renderer and whether a `.csproj` exists. Read it at the start of every session.

## asset.import

- Default destinations: `.glb .gltf .fbx .blend .obj` → `res://assets/models/`, images →
  `res://assets/textures/`, `.wav .ogg .mp3` → `res://assets/audio/`.
- `.blend` import needs Blender installed and its path set in Editor Settings; prefer `.glb`
  exported with `forjia export ASSET.blend --engine godot`.
- `.fbx` goes through the bundled ufbx importer in 4.x; prefer glTF anyway.
- Import options live in the `.import` sidecar next to each file. Change them in the editor
  Import dock or by editing the `[params]` section of the `.import` file, then rerun
  `godot --headless --path P --import`. Commit `.import` files; never commit `.godot/imported/`.
- Name-suffix rules applied at import (on node names in the source file):

| Suffix | Result |
|---|---|
| `-noimp` | node or animation removed |
| `-col`, `-convcol` | mesh keeps a static body with trimesh / convex collision |
| `-colonly`, `-convcolonly` | mesh replaced by collision only |
| `-occ`, `-occonly` | occluder added / mesh replaced by occluder |
| `-navmesh` | mesh converted to a navigation mesh |
| `-rigid` | imported as `RigidBody3D` |
| `-vehicle`, `-wheel` | `VehicleBody3D` / `VehicleWheel3D` |
| `-loop`, `-cycle` | animation imported looping |

## scene.create and scene.add: text scene rules

`.tscn` is text (`[gd_scene format=3 uid="uid://..."]`, then `[ext_resource]`, `[sub_resource]`,
`[node]`, `[connection]` sections, in that order). Rules for safe hand edits:

1. Prefer `forjia engine scene.add`; it inserts sections in the right order and generates ids
   (`ext_forjiaN`, `BoxMesh_forjiaN`) that cannot clash.
2. The first `[node]` is the root and has no `parent`. Children use `parent="."` or a path from
   the root (`parent="Body/Head"`). The parent must appear earlier in the file.
3. `ext_resource` ids are local strings; keep each id unique in the file. Keep the `uid` and the
   `path` together; if only the path is known, omit `uid` and Godot resolves by path.
4. `load_steps` in the header is deprecated; leave it out of new files and do not try to keep it
   in sync.
5. Scenes saved by Godot 4.6+ carry `unique_id=` on nodes. Do not copy a node block with its
   `unique_id`; give the copy none and let the editor assign one on its next save (behaviour on
   load without an id: not verified for every version; check that `run --scene` is clean).
6. Connections: `[connection signal="body_entered" from="Area3D" to="." method="_on_area_entered"]`,
   placed after all nodes.
7. After any hand edit: `forjia engine run --scene S --seconds 2` and read the log. A parse error
   names the line.
8. `.tres` follows the same format with `[gd_resource type="..." format=3]` and a `[resource]`
   section. Data Resources belong to `godot-resources`.

`.scn`/`.res` are binary: never edit them as text; open and resave as `.tscn`/`.tres` in the
editor (Scene > Save As) if they must be diffed.

## script.add

- forjia writes the file, attaches it to the scene root when `--scene` is given, and compiles it
  with `check_script.gd` (`ResourceLoader.load` + `can_instantiate()`). A failed compile returns
  `ok: false` with the parser lines.
- Raw quick parse of a standalone `SceneTree` script: `godot --headless --path P -s res://tools/x.gd --check-only`.
- To attach a script to a child node, edit the node block: add an `ext_resource type="Script"`
  and `script = ExtResource("id")` in that node's properties.
- C#: write the `.cs`, then `godot --headless --path P --build-solutions --quit` (requires the
  .NET editor build and the .NET SDK); route code to `godot-csharp`.

## input.map

Bindings: letters and digits, `space`, `escape`, `tab`, `backspace`, `enter`, arrows (`left`,
`up`, `right`, `down`), `shift`, `ctrl`, `alt`, `mouse:left|right|middle`, `joy:a|b|x|y|back|guide|start|left_stick|right_stick|left_shoulder|right_shoulder|dpad_up|dpad_down|dpad_left|dpad_right`.
Keys are written as physical keycodes, so WASD stays in place on AZERTY layouts. Joystick axes
(sticks, triggers) are not covered by forjia: add them in Project Settings > Input Map and commit
`project.godot`. Deadzone default 0.2.

## run

Headless runs exercise scripts and physics but draw nothing. The scene argument is a `res://`
path; without it the main scene runs. Use `--seconds` long enough to reach the code under test.

## capture

- Needs a real or virtual display: forjia adds `xvfb-run -a -s "-screen 0 1920x1080x24"` on Linux
  without `DISPLAY`. `--headless` cannot render.
- The script loads the scene, waits 30 frames, and saves the root viewport. A flat single-colour
  image is reported as `blank: true` (needs `forjia[images]`).
- For a video of gameplay, Godot's Movie Maker: `godot --path P --write-movie out.avi --fixed-fps 30 --quit-after 300 S`
  (writes `.avi` or a `.png` sequence; requires a display, not `--headless`).

## logs

Godot writes `user://logs/godot.log` (file logging is on by default for desktop) plus forjia's own
logs per command in `.forjia/logs/`. Error lines start with `ERROR:`, `SCRIPT ERROR:`,
`USER ERROR:` or `Parse Error`. Use `--log-file ABS_PATH` on a raw command to choose the file.

## test

- GUT is detected first (`addons/gut`), then gdUnit4 (`addons/gdUnit4`). With neither, forjia
  exits 3; install GUT (see setup reference) or use the addon-free runner in
  `godot-gdscript-headless-testing`.
- GUT: tests extend `GutTest`, file names start with `test_`, live in `res://test/` (subfolders
  included).
- Zero tests run is a failure for logic changes.

## build

- Presets come from `export_presets.cfg` (create them once in Project > Export; commit the file,
  never `export_credentials.cfg`).
- `--preset` matches the preset name exactly; quote names with spaces. `--platform` picks the
  preset whose `platform` contains the word.
- Other raw modes: `--export-pack "NAME" game.pck` (data pack only; `.zip` also allowed),
  `--export-patch` with `--patches` for patch packs, `--install-android-build-template` with a
  release or debug export for Gradle Android builds.
- Export templates must match the editor version exactly (`4.8.stable`).

## Helper scripts

Use these for edits the contract does not cover, instead of hand-editing large scenes.

**One-shot `--script` tool** (runs headless, edits and saves a scene):

```gdscript
# res://tools/add_spawn_points.gd  — run: godot --headless --path P -s res://tools/add_spawn_points.gd
extends SceneTree

func _initialize() -> void:
	var packed: PackedScene = load("res://scenes/level-01.tscn")
	var root := packed.instantiate()
	for i in 4:
		var marker := Marker3D.new()
		marker.name = "Spawn%d" % i
		marker.position = Vector3(i * 4.0, 0.0, 0.0)
		root.add_child(marker)
		marker.owner = root          # without owner the node is not saved
	var out := PackedScene.new()
	out.pack(root)
	var err := ResourceSaver.save(out, "res://scenes/level-01.tscn")
	print("FORJIA_RESULT ", JSON.stringify({"ok": err == OK}))
	quit(0 if err == OK else 1)
```

**`@tool` scripts** run inside the editor; use them for editor-time previews (procedural props,
gizmo helpers). Guard runtime-only code with `if Engine.is_editor_hint(): return`. A broken
`@tool` script runs on every editor load, so test it with `--check-only` first.

**Post-import script** (Import dock > Scene > Import Script, stored in the `.import` file):

```gdscript
@tool
extends EditorScenePostImport

func _post_import(scene: Node) -> Object:
	for child in scene.find_children("*", "MeshInstance3D"):
		child.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return scene   # must return the scene that will be saved
```

Reuse one post-import script for a whole asset family; it reruns on every reimport, so the rule
stays true when the artist re-exports.

## MCP

godot-ai (community, optional) connects the open editor to MCP clients. Install by its README;
forjia does not route operations to it. Keep its server on loopback and turn the plugin off when
not in use. Tool names and transport: not verified here; read the plugin's README for the
installed version.
