# Answers file for `forjia project init`

`forjia project init --answers FILE` accepts JSON or YAML with the `game.yaml` fields and
validates them against `schemas/game.schema.json`. Required: `game.name` (lowercase, hyphens),
`game.pitch` (10+ characters), `game.dims`, `game.scope`, `engine.name`, `milestone`.

```json
{
  "game": {
    "name": "lantern-keeper",
    "pitch": "A lighthouse keeper defends the coast from storms that carry memories.",
    "dims": "3d",
    "genre": "action-adventure",
    "art_style": "stylized low poly, warm lamp light against blue storms",
    "style_family": "low-poly",
    "deliverable": "full-game",
    "scope": "indie",
    "targets": ["windows", "linux"],
    "platform": {"profiles": [
      {"device": "pc", "orientation": "landscape", "resolutions": ["1920x1080"]}]},
    "multiplayer": "none"
  },
  "host": {"os": "linux", "arch": "x64", "gpu": {"vendor": "nvidia", "vram_gb": 8}, "ram_gb": 32},
  "engine": {"name": "godot", "version": "4.8", "language": "gdscript", "access": ["cli"]},
  "tools": {
    "modeling": {"name": "blender", "access": ["cli"]},
    "images": {"name": "imagemagick", "access": ["cli"]},
    "audio": {"name": "sox", "access": ["cli"]}
  },
  "conventions": {"units": "meters", "up_axis": "y", "exchange_3d": "gltf", "exchange_audio": "ogg"},
  "budgets": {"triangles_hero_character": 30000, "texture_memory_mb": 1024, "build_size_mb": 2000},
  "milestone": "concept",
  "collaboration": {"mode": "oneshot"}
}
```

Notes:

- `host` comes from `forjia env detect` (`data.host`); `gpu` from the first entry of `gpus`,
  or omit it when the list is empty.
- `engine.access`: `["cli"]` in one-shot runs: every operation runs without an editor window.
  `["mcp", "cli"]` only in guided mode, when the person keeps the editor open and its MCP
  server is registered (see `tool-setup`); `["manual"]` for CryEngine.
- `engine.path`: set when the engine project lives in a subfolder of the `game.yaml` folder.
- `conventions`: Unreal projects use `"units": "centimeters", "up_axis": "z"`; Godot and Unity
  use meters and `y`; O3DE and CryEngine use meters and `z`. See `asset-conventions`.
- `budgets`: start values per scope come from `scope-and-milestones`; omit them at jam scope.
- `game.platform`: one profile per device from the device and screen cards; the default is one
  PC profile, landscape, `1920x1080`. A mobile profile names its orientation and at least two
  screen shapes (`platform-profile`). `lowest_hardware` is the most modest machine the game must
  run well on, in the person's words.
- `game.style_family`: one family from `art-style-profiles` that suits `game.dims`; `art_style`
  keeps the person's own words.
- `game.deliverable`: `full-game`, `demo`, `tech-demo` or `prototype`, as the person asked
  (`game-completion`). Missing means `full-game`.
- `game.music`, `game.sfx`: only in guided mode, and only `false`, when the person asked for a game
  without them; `game.left_out_asked` quotes their words. One-shot runs use the brief instead.
- `milestone`: always `concept` for a new game.
- `collaboration`: `{"mode": "oneshot"}` after a one-shot kickoff, `{"mode": "phased"}` after
  a kickoff that chose stops at the end of each phase; guided mode uses
  `{"mode": "guided", "questions": "normal"}` (`few`, `normal` or `many`).
