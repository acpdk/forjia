# Modding recipes

Contents: folder layout, loader, data merging, Lua sandbox, Steam Workshop, mod.io, engines.

## Folder layout

```text
<user data>/mods/<mod-id>/mod.json
                         data/...        tables merged by row id
                         assets/...      textures, models, sounds (engine-readable formats)
                         scripts/...     sandboxed scripts (when enabled)
                         thumbnail.png
```

User data lives outside the install folder (so updates do not wipe mods): `%APPDATA%`,
`~/Library/Application Support`, `~/.local/share`, or the engine's user folder (`user://` in
Godot, `Application.persistentDataPath` in Unity).

## Loader

1. Discover folders, parse manifests, run the same checks as `mod_check.py`.
2. Resolve load order; disable mods that fail with a reason shown in the mods menu.
3. Mount files: a virtual file system where later mods shadow earlier ones (or the base
   game); data tables merge by row id (a mod row with an existing id replaces or patches it).
4. Lint merged data with the game's schema; a failing mod is disabled and the merge redone.
5. Record the active mod list (id and version) in saves and multiplayer lobbies.

## Data merging

| Operation | Manifest or row marker |
|---|---|
| Add a row | New id |
| Replace a row | Same id, full row |
| Patch fields | Same id with `"_patch": true` and only the changed fields |
| Remove a row | Same id with `"_remove": true` (use sparingly; breaks other mods) |

## Lua sandbox

```lua
local env = {
  print = safe_print, pairs = pairs, ipairs = ipairs, math = math, string = string,
  table = table, game = game_api_v1          -- the versioned API table
}
local chunk, err = load(source, "=" .. mod_id, "t", env)   -- text only, no bytecode
```

- No `io`, `os`, `debug`, `package`, `require`, `dofile`, `loadfile`, `collectgarbage`.
- Instruction limit with `debug.sethook` set by the host (not visible to the script) and a
  memory cap through a custom allocator.
- Load text chunks only (`"t"` mode): bytecode can break the sandbox.
- Other options: WebAssembly runtimes (Wasmtime, Wasmer) with only imported game functions.

## Steam Workshop

- Steamworks UGC API: `CreateItem`, `StartItemUpdate`, `SetItemContent`, `SubmitItemUpdate` for
  uploading; `GetNumSubscribedItems`, `GetSubscribedItems`, `GetItemInstallInfo` for loading.
- Enable Workshop in the app's Steamworks settings; set visibility and tags.

## mod.io

- SDKs for Unreal, Unity and C++; cross-platform including consoles where the platform allows
  user-generated content; moderation tools and in-game browsing.

## Engine notes

| Engine | Notes |
|---|---|
| Godot | `ProjectSettings.load_resource_pack()` mounts a `.pck` or `.zip` over `res://`; data mods can be plain JSON in `user://mods` |
| Unity | Addressables catalogs loaded at runtime for asset mods; JSON for data; scripts through an embedded Lua (for example MoonSharp) |
| Unreal | Pak files mounted at runtime with a plugin (Game Features or a mod plugin); data assets and DataTables in the pak |
