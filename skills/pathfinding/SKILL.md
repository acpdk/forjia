---
name: pathfinding
description: >
  Builds pathfinding that scales in any engine: choosing grids, navmeshes or waypoint graphs,
  A* with the right heuristic, weighted terrain costs, hierarchical search (HPA*) and jump
  point search for big maps, flow fields for hundreds of units sharing a goal, path smoothing,
  time-slicing and dynamic obstacles, with Godot, Unreal and web mappings. A script runs A*
  and flow fields on a text map to check reachability and search cost. Use for "units get
  stuck", "pathfinding is slow", flow fields, RTS movement, big maps. Not for deciding what
  AI wants (use game-ai) or Unity NavMesh setup (use unity-navmesh).
---

# Pathfinding

Delivers movement that finds its way on the game's maps within the CPU budget: the
representation chosen for the world, the search (A*, hierarchical, or flow fields), smoothing
and dynamic obstacle handling, and a check of every level's connectivity and search cost with
`scripts/path_check.py`.

## When to use

- Many units or large maps where per-unit A* gets slow; RTS, tower defense, colony and
  survival games.
- "Units get stuck on corners", "they walk in zigzags", "the game freezes when I order 200
  units", "some spots can't be reached", "paths go through the lava".
- A custom engine or web game without a navigation system.

**Not this skill:** deciding what agents want and when they move (`game-ai`,
`ai-behavior-trees-utility-ai`); Unity's NavMesh components (`unity-navmesh`); Unreal Behavior
Trees (`unreal-behavior-trees`); local avoidance between many agents (`crowd-simulation`).

## Inputs

1. The level format: tiles, heightmap, meshes; map sizes; how often the world changes (doors,
   building, destruction).
2. Unit counts and how they move (individually, in groups toward one goal), unit sizes.
3. `docs/performance.md`: AI budget per frame.
4. `.forjia/decisions.json`. Choose representation and algorithms yourself and say what you
   chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and check every level map with the script
instead of a person's playthrough.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should units pick routes? | Shortest safe route, avoiding hazards by cost (predictable) / Fastest route even through danger / Varied routes so groups spread out | At step 4, when terrain has costs or hazards |

## Workflow

1. **Pick the representation** (`references/pathfinding-recipes.md`): grid for tile games and
   RTS; navmesh for 3D free movement (engine navmesh where it exists: Godot
   `NavigationServer3D`, Unreal Recast navmesh, `unity-navmesh`); waypoint graph for sparse
   routes.
2. **Export a test map** of each level as text (`#` blocked, `.` floor, `~` costly, `S` starts,
   `G` goals) or from the engine's grid.
3. **Check it**: `python scripts/path_check.py level.txt --max-expanded 5000`. Every start must
   reach every goal; unreachable floor islands are reported.
4. **Costs**: terrain weights (mud 3, road 0.5) and hazard costs; keep the heuristic admissible
   (scaled by the cheapest cost) so A* stays optimal.
5. **Search**: A* with octile distance on 8-direction grids, Manhattan on 4-direction, straight
   line on navmeshes; no corner cutting past walls; binary heap open list; reuse node arrays.
6. **Scale**: hierarchical A* (clusters with entrances) for big maps; jump point search on
   uniform-cost grids; flow field (one Dijkstra from the goal, then each cell points down the
   gradient) when many units share a goal.
7. **Smooth**: string-pulling (funnel algorithm) on navmeshes, line-of-sight shortcuts on
   grids; steer along the path with look-ahead.
8. **Dynamic world**: mark changed cells or navmesh tiles dirty; re-plan only affected paths;
   time-slice searches across frames with a node budget per frame.
9. **Stuck detection**: if progress toward the next waypoint is under 0.1 m for 1 s, re-plan
   or nudge.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Grid heuristic | Octile for 8 directions, Manhattan for 4 | Amit Patel, "Amit's A* Pages" |
| Diagonal cost | 1.41 (sqrt 2) | Arithmetic |
| Corner cutting | Off next to blocked cells | Common practice |
| Flow fields | When more than about 20 units share a goal | Common practice; Emerson, "Crowd Pathfinding and Steering Using Flow Field Tiles", Game AI Pro |
| Node budget per frame | 1,000 to 5,000 expansions, time-sliced | Common practice |
| Re-plan trigger | Path blocked, goal moved over 2 m, or stuck 1 s | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine navigation or plain A* on the grid; connectivity checked once. |
| indie | Checked maps for every level, weighted costs, smoothing, stuck detection. |
| aa | Hierarchical search or flow fields, time-slicing, dynamic obstacles, unit sizes (clearance). |
| aaa | Streaming navmesh tiles with the world, path requests as jobs, debug views for designers. |

## Review gate

- **Connectivity and cost** (always): `python scripts/path_check.py <level>.txt --max-expanded
  N --json` exits 0 for every level map.
- **In game** (indie and up): a bot orders units between the level's farthest points; a log
  shows each arrives and no unit is stuck for more than 2 s.
- **Budget** (aa and up): profiler capture of the largest order stays inside the AI budget.

## Gotchas

- Zigzag paths on grids → no smoothing and ties broken randomly → string-pulling or
  line-of-sight smoothing; break ties toward the goal.
- Units cut corners into walls → diagonal moves next to blocked cells → forbid them.
- A* explores the whole map → heuristic too weak, or the goal unreachable → check reachability
  first (connected components), scale heuristic correctly.
- Paths ignore cheap roads → heuristic overestimates when costs go below 1 → scale the
  heuristic by the minimum cell cost.
- Freeze on a big order → one search per unit in one frame → flow field for shared goals,
  time-slice.
- Big units stuck in gaps → paths planned for small units → clearance per cell or one map per
  size class.

## Explain to the user

"Units now find their way with a search that plans around walls and costly ground, and big
groups share one map of directions instead of each planning separately, which keeps the game
smooth. A script checked every level so no spot that should be reachable is cut off."

## Resources

- `scripts/path_check.py`: A* between every start and goal, flow field reachability, nodes
  expanded; run on each level map after editing it.
- `assets/level.txt`: example map format.
- `references/pathfinding-recipes.md`: read when choosing a representation, writing A*,
  HPA*, JPS or flow fields, or using Godot, Unreal or web navigation.

## Related skills

- `game-ai`: decisions, perception and basic steering.
- `crowd-simulation`: local avoidance and many agents.
- `unity-navmesh`: Unity navigation components.
- `strategy-rts`, `tower-defense`: genres that lean on flow fields.
- `level-design`: maps that read and route well.
- `decision-cards`: how every question here is asked.

## Sources

- Amit Patel, "Amit's A* Pages" and "Introduction to A*": https://theory.stanford.edu/~amitp/GameProgramming/
- Adi Botea, Martin Müller, Jonathan Schaeffer, "Near Optimal Hierarchical Path-Finding",
  Journal of Game Development, 2004.
- Daniel Harabor and Alban Grastien, "Online Graph Pruning for Pathfinding on Grid Maps"
  (Jump Point Search), AAAI 2011.
- Elijah Emerson, "Crowd Pathfinding and Steering Using Flow Field Tiles", *Game AI Pro*, 2013.
- Godot documentation, "Using NavigationServer"; Unreal Engine documentation, "Navigation
  System".
- Last verified: 2026-12-19. `path_check.py` is tested on fixtures.
