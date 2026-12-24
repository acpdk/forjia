# Unreal Engine 5: project structure, naming and version control

Contents: folder layout · naming · levels · version control · LFS locking · large teams

## Folder layout

```text
repo/
├── art-source/                 # .blend .psd .spp (outside the project)
└── MyGame/
    ├── MyGame.uproject         # version, modules, plugins (commit)
    ├── Config/                 # Default*.ini (commit)
    ├── Content/
    │   ├── MyGame/             # project content under one root (keeps Marketplace/Fab packs apart)
    │   │   ├── Characters/Hero/{SK_Hero,T_Hero_D,M_Hero,ABP_Hero}
    │   │   ├── Environment/{Props,Architecture,Foliage}/
    │   │   ├── Maps/           # L_Level01.umap, test maps under Maps/Test/
    │   │   ├── Blueprints/{Core,Gameplay,UI}/
    │   │   ├── Input/          # IA_*, IMC_*
    │   │   ├── Audio/{SFX,Music}/
    │   │   ├── VFX/            # NS_*
    │   │   └── Data/           # DA_*, DT_*
    │   └── Python/             # editor scripts, init_unreal.py
    ├── Source/                 # C++ modules (if any)
    ├── Plugins/                # project plugins (commit source, not Binaries/)
    ├── .gitattributes          # env/gitattributes/common + unreal
    └── .gitignore              # env/gitignore/unreal.gitignore
```

Group content by feature (everything for the hero in one folder) rather than by type at the top
level; type subfolders inside a feature are fine.

## Naming

Epic's recommended prefixes (excerpt): `BP_` Blueprint, `SM_` static mesh, `SK_` skeletal mesh,
`T_` texture (suffix `_D`, `_N`, `_ORM` common practice), `M_` material, `MI_` material instance,
`MF_` material function, `ABP_` animation Blueprint, `AM_` montage, `NS_` Niagara system,
`WBP_` widget Blueprint, `DA_` data asset, `DT_` data table, `IA_` input action, `IMC_` input
mapping context, `L_` or no prefix for levels (team choice). Names in `PascalCase`, no spaces.

C++: Unreal coding standard prefixes (`A` actors, `U` UObjects, `F` structs, `E` enums, `I`
interfaces), one class per file pair.

## Levels

- Small games: one persistent level plus streamed sublevels per area.
- Open worlds: World Partition with One File Per Actor; Data Layers for gameplay states.
- Test maps per feature under `Maps/Test/` (used by functional tests).

## Version control

1. `git init`, `git lfs install`.
2. `.gitattributes` = `env/gitattributes/common.gitattributes` + `env/gitattributes/unreal.gitattributes`
   (`*.uasset` and `*.umap` in LFS and `lockable`; `.ini`, `.uproject`, `.uplugin`, C++ as text).
3. `.gitignore` = `env/gitignore/common.gitignore` + `unreal.gitignore` (ignores `Binaries/`, `Build/`,
   `DerivedDataCache/`, `Intermediate/`, `Saved/`, plugin binaries, IDE files, what forjia makes again in `.forjia/`).
4. Commit `.uproject`, `Config/`, `Content/`, `Source/`, `Plugins/*/Source` and `.uplugin`.
5. External actors (`Content/__ExternalActors__/`, `__ExternalObjects__/`) are content: commit them.
6. Fix Up Redirectors before committing moves and renames.

## LFS locking

`.uasset` and `.umap` are binary: a conflict means one side's work is lost. `lockable` makes them
read-only until locked.

```bash
git lfs lock Content/MyGame/Maps/L_Level01.umap
git lfs locks                       # who holds what
git lfs unlock Content/MyGame/Maps/L_Level01.umap
```

Rules: lock before opening the asset for edit; unlock right after the commit is pushed; never
force-unlock someone else's lock without asking. The Git host must support the LFS locking API.

Agents: lock every asset an MCP or Python step will save, before running it; report which locks
were taken and release them at the end of the task.

## Large teams

- Perforce with exclusive checkout is the common choice at aa/aaa; Git with LFS locking works for
  small teams.
- Split ownership: one owner per persistent level; One File Per Actor for shared levels.
- Keep heavy source art in a separate repository or depot path.
