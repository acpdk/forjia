# CRYENGINE 5.7 LTS: project structure, naming and version control

## Folder layout

A Launcher template creates (common layout; confirm on the user's disk):

```text
MyGame/
├── MyGame.cryproject       # JSON: engine version, plugins, console variables (commit)
├── Assets/                 # levels, objects, textures, scripts, materials (commit, LFS for binaries)
├── Code/                   # C++ source for C++ templates (commit)
├── Solutions/              # generated Visual Studio solutions (ignore)
├── bin/                    # built binaries (ignore)
├── Game.log                # runtime log (ignore)
└── user/                   # local settings and caches (ignore)
```

Keep `.blend`/`.psd` sources outside the project.

## Naming

- No spaces; one convention per project (`snake_case` or `PascalCase`).
- C++: follow the template's style (CRYENGINE samples use `C` class prefixes and `m_` members).
- Follow `asset-conventions` for asset prefixes when it defines a scheme.

## Version control

There is no CRYENGINE template in `env/`; build one from the common file:

1. `git init`, `git lfs install`.
2. `.gitattributes` = `env/gitattributes/common.gitattributes` plus (common practice):

```gitattributes
*.cry filter=lfs diff=lfs merge=lfs -text lockable
*.cgf filter=lfs diff=lfs merge=lfs -text
*.chr filter=lfs diff=lfs merge=lfs -text
*.skin filter=lfs diff=lfs merge=lfs -text
*.caf filter=lfs diff=lfs merge=lfs -text
*.dds filter=lfs diff=lfs merge=lfs -text
*.pak filter=lfs diff=lfs merge=lfs -text
*.cryproject text
*.lua text
*.xml text
```

3. `.gitignore` (common practice): `bin/`, `Solutions/`, `user/`, `*.log`, `.vs/`, and
   `env/gitignore/common.gitignore`.
4. Lock levels before editing: `git lfs lock Assets/Levels/<Name>/<Name>.cry` (unverified file
   name; lock the level's binary files whatever their extension).
5. One person per level at a time; binary levels cannot be merged.
