# Saves and guarantees

## Guarantees: testable sentences

Each guarantee in the game sheet links to the tests that prove it in `docs/guarantees.md`. A
guarantee without a test says `Planned:` or `Not tested:` with its debt row.

| Guarantee | How to test |
|---|---|
| The game never crashes on a tampered, truncated or wrong-version save or settings file | Fixture corpus of broken files (empty, truncated at every 10 %, random bytes, huge, future version) loaded in a headless test; fuzz the parser |
| An interrupted save never loses the previous save | Test that kills or aborts the write at several points (inject a failure after each step) and then loads: previous or new save, never neither |
| Save then load returns the same state | Round-trip test over generated states (property test) |
| Old saves still load | One fixture per released save version in `tests/fixtures/saves/vN`, loaded and migrated in CI |
| Memory is stable over long sessions | Soak run (aa/aaa: 2 h or more; indie: 30 min) with scene changes; memory at the end within a declared margin of the start after warm-up |
| The worst 1 % frame time stays within budget | Benchmark scene on reference hardware (see performance) |
| The same seed generates the same world | Generate twice with one seed, compare hashes; run on two OSs in full CI |
| The server never trusts client-reported results (online) | Tests that send forged client messages and expect rejection |

## Save format rules

- **Header**: magic bytes or a type field, format version, game version that wrote it.
- **Versioning**: every change to the format bumps the version and adds a migration function
  `vN → vN+1`; loading runs the chain. Never edit a released migration.
- **Atomic write**: write to `save.tmp`, flush to disk, then rename over `save.dat`; keep the
  previous file as `save.bak` until the new one loads.
- **Validate at the edge**: sizes and counts checked against declared limits before allocating;
  unknown fields ignored or preserved, never crash.
- **No code in saves**: never deserialise into arbitrary objects or scripts (engine resource
  formats that can embed scripts are unsafe for files players can share).
- **Platform save locations**: use the engine's user data directory (Godot `user://`, Unity
  `Application.persistentDataPath`, Unreal `Saved/SaveGames` through the save game system).
- A save format change is a decision for the person: old saves are their players' time.
