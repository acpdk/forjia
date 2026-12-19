# Metroidvania recipes

Contents: abilities and gates, graph authoring, map system, rooms in engines, randomiser-safe
data.

## Abilities and gates

| Ability | Gate it opens | Also use it for |
|---|---|---|
| Double jump | Ledges above jump height | Recovery over pits, combat dodges |
| Dash | Gaps wider than jump distance, closing doors | Combat, speed routes |
| Wall jump | Vertical shafts | Secrets in tall rooms |
| Bomb or heavy strike | Cracked walls and floors | Combat, puzzles |
| Swim or dive | Water rooms | New layer under old areas |
| Key or boss defeat | Locked doors | Story beats |

Design each gate's look once and reuse it everywhere; the player learns to read the world.
Measure gates against the movement metrics: a double-jump ledge is above single-jump height and
below double-jump height with margin.

## Graph authoring

- Draw the graph before the rooms: areas as clusters, the critical path through them, optional
  branches, shortcuts that close loops.
- Keep the graph as data (`docs/world-graph.json`) and generate the engine's room list and the
  map from it, or export it from the engine's room data so it never drifts.
- One-way connections (drops, collapsing floors, one-sided doors) are where softlocks hide; the
  check covers them.

## Map system

- Grid cells per room (rooms sized in map cells), revealed on entry; a map item reveals an area
  without visiting.
- Markers: save rooms, seen gates (by type), items seen but not taken, player pins.
- Fast travel between discovered stations; spacing similar to saves.

## Rooms in engines

| Engine | Pattern |
|---|---|
| Godot | One scene per room; a room manager loads the next with `ResourceLoader.load_threaded_request` when the player nears a door; `Camera2D` limits per room |
| Unity | One scene per room or area loaded additively; Cinemachine confiner per room |
| Unreal | Level streaming volumes or World Partition for 3D worlds; one sublevel per room for 2.5D |
| Web | Tiled maps per room (`tilemaps`), preloaded neighbours |

## Randomiser-safe data

Store per gate the exact abilities that open it (including alternative sets, for example
"double-jump OR wall-jump"); the same data then supports the check, hints and a future
randomiser mode. To model alternatives in the checker, add one connection per alternative set.
