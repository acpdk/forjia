# Godot 4: project structure, naming and version control

Contents: folder layout · naming · scenes and resources · version control · large projects

## Folder layout

```text
game/
├── project.godot            # settings, input map, autoloads (commit)
├── export_presets.cfg       # export presets (commit; no secrets inside)
├── .gitattributes           # env/gitattributes/common + godot
├── .gitignore               # env/gitignore/godot.gitignore
├── addons/                  # plugins (gut/, gdUnit4/), committed
├── assets/
│   ├── models/              # .glb + .import sidecars
│   ├── textures/
│   ├── audio/{sfx,music}/
│   └── fonts/
├── scenes/                  # one .tscn per level, entity or UI screen
│   ├── levels/
│   ├── actors/
│   └── ui/
├── scripts/                 # scripts not owned by a single scene; autoloads/
├── resources/               # .tres data (items, stats, themes)
├── shaders/
├── test/                    # GUT tests: test_*.gd
└── tools/                   # SceneTree helper scripts, post-import scripts
```

For larger games group by feature instead (`features/player/{player.tscn,player.gd,player_stats.tres}`);
keep one layout per project and record it in the game sheet. Source files (`.blend`, `.kra`,
`.psd`) live outside the Godot project folder (for example `../art-source/`) or in a folder with
an empty `.gdignore` file, so Godot does not import them.

## Naming

Godot style guide: files and folders `snake_case`; node names and `class_name` `PascalCase`;
functions and variables `snake_case`; constants and enum values `CONSTANT_CASE`; signals in the
past tense (`health_changed`).

- Scene and its main script share a name: `player.tscn` + `player.gd`.
- Assets: `<kind>_<name>_<variant>` is common practice (`tex_rock_albedo.png`, `sfx_jump_01.wav`);
  follow `asset-conventions` when it defines a scheme.
- Never use spaces or upper case in file names: exports to case-sensitive file systems (Linux,
  Android, web) break when the case differs from the reference.

## Scenes and resources

- Save as `.tscn` and `.tres` (text), never `.scn`/`.res`, so diffs and merges work.
- One responsibility per scene; instance scenes instead of duplicating nodes.
- Keep `uid://` references: move and rename files inside the editor (or let a SceneTree tool do
  it) so `.uid` sidecars (scripts, shaders) and `.import` files move too. Commit `*.uid` files.
- Autoloads only for true globals (save system, audio bus manager, event bus).

## Version control

1. `git init`, `git lfs install`.
2. `.gitattributes` = `env/gitattributes/common.gitattributes` followed by
   `env/gitattributes/godot.gitattributes` (`forjia setup apply` writes both). Text formats are
   forced to LF; art, audio, `.scn`, `.res`, `.gltf` and `.svg` go to LFS.
3. `.gitignore` = `env/gitignore/common.gitignore` + `godot.gitignore`: ignores `.godot/` (import cache), `/android/`
   (generated build template), `export_credentials.cfg` (keystore passwords), `.mono/`, what forjia makes again in `.forjia/`.
4. Commit: `project.godot`, `export_presets.cfg`, all `.tscn .tres .gd .gdshader .import .uid`,
   `addons/`.
5. Merges: `.tscn` merges as text; conflicts in the same node block are resolved by keeping one
   side and re-applying the other change with `scene.add` or the editor. After any merge,
   run `forjia engine run --seconds 2` before committing.
6. Locking: text scenes rarely need it. For LFS binaries edited by several people, add `lockable`
   to their pattern in `.gitattributes` and use `git lfs lock FILE` before editing.

## Large projects

- Split big levels into sub-scenes per area and instance them, so two people rarely touch the
  same file.
- Keep generated content (baked lightmaps, navmesh) in separate resources so a rebake does not
  rewrite the level scene.
- Put a `.gdignore` in folders of source or reference material to keep import time down.
