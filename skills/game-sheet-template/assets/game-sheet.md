# [Game title]: game sheet

The rules this game is built by. Every agent reads this file before working. Precedence:
the person's words > this sheet > the gamedev-method skill > other skills.
Fill every bracket; delete the hints. Check with `check_sheet.py` from the game-sheet-template skill.

## What and for whom

[Two lines: what the game is (from game.yaml game.pitch) and who it is for.]

## Pillars

In priority order; when two clash, the earlier one wins and the PR says so.

1. **[Pillar]**: [one sentence on what it means in this game]
2. **[Pillar]**: [...]

## Guarantees

Things that must never happen, as testable sentences, each linked to its tests in the repository.
Untested ones say `Planned:` or `Not tested:` with their debt ID.

| Guarantee | Tests |
|---|---|
| [The game never crashes on a tampered, truncated or wrong-version save] | [tests/saves/test_corrupt_saves.gd] |
| [An interrupted save never loses the previous save] | [Planned: D-001] |

## Zones

Parts of the game that can progress in parallel without touching each other.

| Zone | Folders | Notes |
|---|---|---|
| World | [res://world/] | [levels, streaming, generation] |
| Rendering | [res://rendering/, shaders] | |
| UI | [res://ui/] | |
| Audio | [res://audio/] | |
| Gameplay | [res://player/, res://enemies/] | |
| Assets | [art-source/, export/] | |

Shared files (say so before editing): [project.godot, main scene, autoload list, export presets].

## Reference hardware

Where visuals and performance are validated. CI has no GPU and does not count.

| Role | Machine | Target |
|---|---|---|
| Minimum | [CPU, GPU, RAM, OS] | [30 fps at 1080p, low preset] |
| Recommended | [CPU, GPU, RAM, OS] | [60 fps at 1080p, high preset] |

Reference seeds and scenes for captures and benchmarks: [seed 3, scene res://bench/harbour.tscn].

## Phases

Exit criteria written when the phase starts. Current: [milestone from game.yaml].

| Phase | Exit criteria |
|---|---|
| Prototype | [The core verb is fun in a greybox: 3 of 5 playtesters ask to play again] |
| Vertical slice | [...] |

## Metrics

Always the same; each review picks the worst one and the single action that moves it most.

- [Worst 1 % frame time on minimum hardware in the benchmark scene]
- [Critical rows in docs/debt.md]
- [Days from PR opened to merged]

## Documents

| Document | Where |
|---|---|
| Debt | docs/debt.md |
| Guarantees and their tests | docs/guarantees.md |
| Design | [docs/GDD.md] |
| Asset list | [docs/assets.csv] |
| Status (under 2 KB, read first) | [docs/status.md] |

## Decisions reserved for the person

Pillars, save and network formats, controls, art direction, story canon, monetisation, platform
targets, anything irreversible. Everything else the agents decide and summarise.
