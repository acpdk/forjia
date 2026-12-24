# Git LFS per engine

`forjia setup apply --yes` writes `.gitattributes` from `env/gitattributes/common.gitattributes`
followed by `<engine>.gitattributes` (the last line that matches a file wins), and `.gitignore` from
the same two files of `env/gitignore/`.

## Order matters

1. `git lfs install` (once per machine; `forjia setup apply` runs it).
2. Commit `.gitattributes` **before** the first binary file.
3. Check after each content commit: `git lfs ls-files` lists the binaries.
4. A binary already in normal history needs `git lfs migrate import --include="*.png"`, which
   rewrites history: ask the person, and coordinate with everyone who has a clone.

## Per engine

| Engine | Text (mergeable) | LFS | Locking |
|---|---|---|---|
| Godot | `.tscn`, `.tres`, `.gd`, `.gdshader`, `.import`, `project.godot` | `.scn`, `.res`, art, audio | Rarely needed; lock large binary `.res` if shared |
| Unity | `.unity`, `.prefab`, `.asset`, `.mat`, `.meta` with *Force Text*; merge with UnityYAMLMerge | art, audio, `.unitypackage`, native plugins | Lock scenes and prefabs edited by several people |
| Unreal | `.ini`, `.uproject`, `.uplugin`, C++ | `.uasset`, `.umap` (marked `lockable`), art, audio | Always lock before editing `.uasset` / `.umap` |
| O3DE | `.prefab`, `.json`, `.setreg`, C++, Lua | art, audio, `.pak` | Lock binary sources |

Ignored per engine (never committed): Godot `.godot/`; Unity `Library/`, `Temp/`, `Obj/`, `Logs/`,
`UserSettings/`; Unreal `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`.

## Locking

```bash
git lfs lock Content/Maps/MAP_Harbour.umap   # before editing
git lfs locks                                 # who holds what
git lfs unlock Content/Maps/MAP_Harbour.umap  # after pushing
```

Files marked `lockable` are checked out read-only until locked, which prevents silent conflicts.
Locking needs a server that supports the LFS locking API (GitHub, GitLab and Gitea do).

## Unity merge driver

Point Git at the `UnityYAMLMerge` tool shipped with the editor (path differs per OS and version):

```bash
git config merge.unityyamlmerge.name "Unity SmartMerge"
git config merge.unityyamlmerge.driver "'<path-to>/UnityYAMLMerge' merge -p %O %B %A %A"
```

## Storage

LFS hosting has storage and bandwidth quotas that differ per provider and plan; check the
provider's current pages before a large import. At aa/aaa scale, plan the storage with the
person before content production starts.
