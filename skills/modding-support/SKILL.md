---
name: modding-support
description: >
  Opens a game to mods safely: what can be modded (data, assets, levels, scripts), a mod
  manifest with id, version, game version range and dependencies, load order and conflict
  rules, sandboxed scripting (Lua or similar) with a whitelisted API, versioned modding APIs,
  mod tools and docs, and distribution through Steam Workshop or mod.io. A script checks a
  folder of mods for manifests, compatibility, dependencies, cycles, file conflicts and
  native code. Use for "support mods", Workshop, "mods break after updates", load order.
  Not for game data tables themselves (use data-driven-design) or the store page (use
  steam-publish).
---

# Modding support

Delivers modding that players can use and the game can survive: the modding scope, a manifest
format, a loader with load order and conflict rules, an optional sandboxed scripting API, a
modding guide, and `scripts/mod_check.py` checking installed mods and the example mod in CI.

## When to use

- The game should let players add or change content: items, levels, skins, rules, scripts.
- "Support mods", "Steam Workshop", "mod.io", "mods break on every update", "two mods
  overwrite each other", "can a mod harm players' computers".

**Not this skill:** moving content into data tables first (`data-driven-design`, a
prerequisite); store pages and Workshop upload steps for the base game (`steam-publish`);
multiplayer cheating rules (`multiplayer-design`).

## Inputs

1. `docs/data.md` and `data/schema.json` from `data-driven-design`: what is already data.
2. `game.yaml`: engine, platforms (consoles restrict mods), multiplayer.
3. `.forjia/decisions.json`. Choose formats, folder layout and the loader design yourself and
   say what you chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and check the example mods with the script
in CI instead of a person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How far can mods go? | Data and assets only (safe, simple) / Plus sandboxed scripts with a limited API (new rules, still safe) / Full code mods, native plugins (most power, players take the risk) | *Always*, at step 1 |
| Where do players get mods? | Steam Workshop (if on Steam) / mod.io (cross-platform, consoles) / A mods folder only | At step 7 |

## Workflow

1. **Scope**: list what mods may change (tables, textures, models, sounds, levels, scripts) and
   what they may not (save format, network protocol, anti-cheat, achievements).
2. **Manifest**: each mod is a folder with `mod.json` (`assets/mods/` has an example): id
   (reverse-domain style), name, version (semantic versioning), game version range,
   dependencies with version ranges, load after, and the files it adds or overrides.
3. **Check**: `python scripts/mod_check.py <mods-folder> --game-version X.Y.Z`. It reports
   bad manifests, incompatible versions, missing dependencies, load-order cycles, unordered
   file conflicts and native code in sandboxed mods; it prints the load order.
4. **Loader**: discover mods, validate manifests, resolve load order (dependencies and
   load-after, then id order for ties), mount files over the base data in that order, lint
   data with the game's schema (`data-driven-design`), disable a failing mod with a clear
   message instead of crashing.
5. **Scripting** (if chosen): embed a sandboxed language (Lua with no `io`, `os`, `debug`,
   `require` of native modules, or a WebAssembly runtime) exposing a versioned API of events
   and safe calls; time and memory limits per script; never load native libraries from mods.
6. **Compatibility**: the modding API and data schema have their own version; deprecate
   before removing; publish a changelog for modders with each game update.
7. **Distribution**: Steam Workshop (Steamworks UGC API) or mod.io SDK; in-game browser or a
   mods menu with enable, disable and order; multiplayer lobbies compare mod lists by id and
   version.
8. **Guide and tools**: `docs/modding.md` with the manifest, the API, an example mod and how
   to test it; ship the example mod and the checker.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Versioning | Semantic versioning for mods and the modding API | semver.org |
| Mod id | Reverse-domain or author-prefixed, lowercase | Common practice |
| Load order | Dependencies first, then `load_after`, then id order | Common practice |
| Script sandbox | Lua with a whitelisted environment, instruction and memory limits | Common practice; Lua 5.4 manual (environments, `load` with env) |
| Native code in mods | Not allowed unless full code mods were chosen | Common practice |
| Multiplayer | Same mod ids and versions required to join | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Not needed. |
| indie | Data and asset mods, manifest, loader with order and conflicts, example mod, checker in CI. |
| aa | Sandboxed scripting API, Workshop or mod.io integration, in-game mods menu, modding guide. |
| aaa | Official mod tools (editor), versioned API with deprecation policy, curated mods on consoles through mod.io. |

## Review gate

- **Example mods** (always): `python scripts/mod_check.py <example-mods> --game-version
  CURRENT --json` exits 0 in CI.
- **Bad mod** (always): a test loads a mod with a broken table and a mod with a missing
  dependency; the game starts, disables both, and shows why.
- **Sandbox** (when scripts are on): a test script that calls `os.execute` or opens a file
  fails with a sandbox error.

## Gotchas

- Every update breaks mods → mods patch internal files with no versioned API → modding API and
  schema versions with deprecation.
- Two mods silently overwrite the same file → no conflict detection → report conflicts, let
  the player order them.
- A mod crashes the game at start → loader trusts mod data → lint and isolate each mod, disable
  on failure.
- Malware in mods → native code or unrestricted scripts → sandbox, no native libraries.
- Multiplayer desyncs with mods → peers have different mod sets → compare ids and versions in
  the lobby.
- Saves break when a mod is removed → saves store mod content by value → store ids and handle
  missing ids gracefully.

## Explain to the user

"Players can now add their own content through mods: each mod describes itself in a small
file, the game loads them in a safe order and tells the player when two mods clash or one
needs another. Scripts in mods can only use the game functions we allow, so a mod can't touch
the player's files."

## Resources

- `assets/mods/`: two example mods with manifests.
- `scripts/mod_check.py`: manifests, version ranges, dependencies, cycles, conflicts, native
  code and the load order; run in CI on the example mods and by players on theirs.
- `references/modding-recipes.md`: read when writing the loader, the Lua sandbox, or
  integrating Steam Workshop or mod.io.

## Related skills

- `data-driven-design`: tables and schemas mods build on.
- `save-systems`: saves that survive mods coming and going.
- `steam-publish`: the base game's Steam setup.
- `multiplayer-design`: mods in online play.
- `localization`: text keys in mods.
- `decision-cards`: how every question here is asked.

## Sources

- Semantic Versioning 2.0.0: https://semver.org/
- Lua 5.4 Reference Manual (environments, `load`): https://www.lua.org/manual/5.4/
- Steamworks documentation, "Steam Workshop" and the UGC API:
  https://partner.steamgames.com/doc/features/workshop
- mod.io documentation (SDKs, platforms): https://docs.mod.io/
- Last verified: 2026-12-19. `mod_check.py` is tested on fixtures.
