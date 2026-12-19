# Pathfinding recipes

Contents: choosing a representation, A*, hierarchical A*, jump point search, flow fields,
smoothing, engine navigation.

## Choosing a representation

| World | Representation | Why |
|---|---|---|
| Tiles, RTS, tower defense | Grid (cells sized to the smallest unit) | Simple, fast to update when building |
| 3D free movement | Navmesh (convex polygons) | Few nodes, natural paths, agent radius baked in |
| Sparse routes (roads, patrols) | Waypoint graph | Designer control, tiny |
| Huge open worlds | Navmesh tiles streamed with the world | Memory bounded |

## A* essentials

- Open list: binary heap keyed on f = g + h; closed set or a per-node generation counter to
  avoid clearing arrays between searches.
- Ties: prefer larger g (closer to the goal) to cut expansions.
- Admissible heuristic: never overestimate; with costs below 1, multiply by the smallest cost.
- Weighted A* (h x 1.2 to 2) trades optimality for speed when "good enough" paths are fine.

## Hierarchical A* (HPA*)

1. Split the grid into clusters (for example 16 x 16 cells).
2. Find entrances on cluster borders; connect entrances inside a cluster with precomputed
   costs.
3. Query: connect start and goal to their cluster's entrances, search the abstract graph,
   refine each abstract edge with a local A* when the unit reaches it.
4. A world change re-computes only the touched clusters.

## Jump point search

On uniform-cost 8-direction grids, prunes symmetric paths by jumping along straight lines
until a forced neighbour; often an order of magnitude fewer expansions than A*. Not valid with
varied cell costs.

## Flow fields

1. Cost field: per cell cost (255 blocked).
2. Integration field: Dijkstra from the goal(s) over the cost field.
3. Flow field: each cell points to its cheapest neighbour.
4. Units sample the field at their position and steer; one field serves any number of units.
5. Big maps: tile the field and compute only tiles on the coarse path (Emerson's flow field
   tiles); cache fields per goal.

## Smoothing

- Navmesh: funnel (string-pulling) algorithm through the portal edges of the polygon corridor.
- Grid: walk the path and drop waypoints while a line of sight (with the unit's radius) to a
  later one exists.
- Steering: aim at a point 1 to 2 m ahead on the path, not at the next waypoint.

## Engine navigation

| Engine | Built-in |
|---|---|
| Godot | `NavigationRegion3D`/`2D` bake navmeshes; `NavigationAgent3D`/`2D` path following and RVO avoidance; `NavigationServer3D` queries; `AStarGrid2D` for grids |
| Unity | AI Navigation package (`unity-navmesh`) |
| Unreal | Recast navmesh (`NavMeshBoundsVolume`), `AIController` MoveTo, navigation invokers for dynamic generation around agents |
| Web | Own A* or a library (for example a navmesh library built on Recast compiled to WebAssembly) |
