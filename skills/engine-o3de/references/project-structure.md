# O3DE: project structure, naming and version control

## Folder layout

```text
MyGame/
├── project.json            # name, engine, gem_names (commit)
├── CMakeLists.txt          # (commit)
├── Gem/                    # the project's own gem: Code/, Registry/, Assets/ (commit)
├── Assets/                 # source assets processed by Asset Processor
├── Levels/<Name>/<Name>.prefab
├── Prefabs/                # reusable prefabs (.prefab JSON)
├── Scripts/                # Lua
├── Editor/Scripts/         # Editor Python scripts for agents
├── Registry/               # .setreg settings (commit)
├── ShaderLib/, Shaders/    # optional
├── build/                  # generated (ignored)
├── Cache/                  # Asset Processor output (ignored)
└── user/                   # logs, local settings (ignored)
```

Keep `.blend`/`.psd` sources outside the project (or in a folder Asset Processor does not scan)
and export game-ready FBX/glTF into `Assets/`.

## Naming

- Files: `PascalCase` or `snake_case`, one convention per project; no spaces.
- C++: O3DE coding standards (`PascalCase` types and methods, `m_` members, `AZ` namespaces).
- Components: `<Thing>Component`, editor counterparts `Editor<Thing>Component`.
- Follow `asset-conventions` for asset prefixes when it defines a scheme.

## Version control

1. `git init`, `git lfs install`.
2. `.gitattributes` = `env/gitattributes/common.gitattributes` + `env/gitattributes/o3de.gitattributes`
   (`.prefab`, `.json`, `.setreg`, `.material`, `.azsl` as LF text; `.dds`, `.pak`, `.dll` in LFS).
3. `.gitignore` = `env/gitignore/common.gitignore` + `o3de.gitignore` (ignores `build/`, `Cache/`, `user/`, `bin/`,
   `__pycache__/`, IDE folders, what forjia makes again in `.forjia/`).
4. Commit `project.json`, `CMakeLists.txt`, `Gem/`, `Assets/` (sources, LFS), `Levels/`,
   `Prefabs/`, `Scripts/`, `Registry/`, `.assetinfo` sidecars.
5. Prefabs are JSON and merge as text, but conflicts inside entity or patch blocks should be
   resolved by keeping one side and redoing the other change in the Editor; reload and read the
   log after every merge.
6. Lock binary sources edited by several people: add `lockable` to their patterns and use
   `git lfs lock`.
