# Lantern Keeper: game sheet

Contents: what and for whom, pillars, guarantees, zones, reference hardware, phases, metrics,
documents, decisions reserved. A fictional worked example at indie scope, Godot 4, 3D,
stylised low-poly. Use it to see the level of detail expected; never copy its numbers blindly.

## What and for whom

A lighthouse keeper defends the coast from storms that carry memories; each night is a
15-minute defence, each day a short walk through the village. For players of cosy action games
who want 2–4 hour stories on a mid-range PC or Steam Deck.

## Pillars

1. **Smoothness**: the lantern beam and boat steering never stutter; 60 fps on the recommended PC, 30 fps on Steam Deck.
2. **Safe saves**: a night's progress is never lost, even if the game or the computer stops.
3. **Calm tension**: storms feel threatening, never punishing; failure costs minutes, not hours.
4. **Portability**: Windows, Linux and Steam Deck from the same build pipeline.

## Guarantees

| Guarantee | Tests |
|---|---|
| The game never crashes on a tampered, truncated or wrong-version save | tests/saves/test_corrupt_saves.gd |
| An interrupted save never loses the previous save | tests/saves/test_interrupted_write.gd |
| Save then load returns the same state | tests/saves/test_round_trip.gd |
| Every released save version still loads | tests/saves/test_migrations.gd |
| Memory stays within 5 % of its value after warm-up over a 30-minute soak | Planned: D-004 |
| The worst 1 % frame time stays under 16.7 ms on recommended hardware in the harbour benchmark | Not tested: D-005 |

## Zones

| Zone | Folders | Notes |
|---|---|---|
| World | world/, levels/ | Harbour, village, coast; time of day |
| Rendering | rendering/, shaders/ | Beam volumetrics, water, fog |
| UI | ui/ | HUD, menus, settings |
| Audio | audio/ | Storm layers, adaptive music |
| Gameplay | player/, storms/, lantern/ | Beam, boat, storm spirits |
| Assets | art-source/, export/ | Blender files, sprite specs, SVG, song files |

Shared files (say so before editing): project.godot, main.tscn, the autoload list, export_presets.cfg.

## Reference hardware

| Role | Machine | Target |
|---|---|---|
| Minimum | Steam Deck (LCD), SteamOS, 16 GB | 30 fps at 1280x800, low preset |
| Recommended | 6-core CPU, 8 GB VRAM GPU, 16 GB RAM, Windows 11 | 60 fps at 1080p, high preset |

Reference seeds and scenes: storm seeds 3, 5 and 7; benchmark scene bench/harbour_storm.tscn with camera path bench/flyover.tres.

## Phases

| Phase | Exit criteria |
|---|---|
| Prototype | Beam-and-storm loop playable in greybox; 3 of 5 playtesters ask to play another night |
| Vertical slice | One full night and day at final quality; saves guaranteed; 60 fps on recommended hardware |
| Alpha | All 7 nights playable with placeholder art where needed; no critical debt |
| Beta | Content complete, final art and audio, localisation in EN and ES, soak test passes |
| Release | Store builds pass release-checklist; no high debt; Steam Deck verified by the person |

## Metrics

- Worst 1 % frame time on Steam Deck in the benchmark scene
- Critical and high rows in docs/debt.md
- Guarantees without tests
- Days from PR opened to merged

## Documents

| Document | Where |
|---|---|
| Debt | docs/debt.md |
| Guarantees and their tests | docs/guarantees.md |
| Design | docs/GDD.md |
| Asset list | docs/assets.csv |
| Status (under 2 KB, read first) | docs/status.md |

## Decisions reserved for the person

Pillars, save format, controls, art direction, story canon, pricing, platform targets, anything
irreversible. Everything else the agents decide and summarise.
