---
name: godot-navigation
description: >
  Godot 4 pathfinding for characters in 2D and 3D: NavigationRegion baking, NavigationAgent2D and
  3D, avoidance, links, doors and runtime rebakes, with a headless check that every agent reaches
  every goal. Use when a Godot enemy or NPC will not move, gets an empty path, catches on corners,
  jitters at its destination, walks into walls or "is_target_reached" never comes. Not for deciding
  where to go (use game-ai), grids and flow fields in general (use pathfinding) or moving a body
  (use godot-physics).
---

# Godot navigation

Delivers characters that find their way in a Godot 4.8 scene: a walkable area baked for the size of
their body, an agent that follows it, and a headless check that proves that every one of them
can reach the places it must.

## When to use

- An enemy, a companion or a townsperson has to walk to a place round obstacles.
- "The path is empty", "it does not move", "it catches on corners", "it shakes when it arrives", "it
  goes to the wall nearest to me and stops".
- Doors, buildings or generated levels that change where one can walk.

**Not this skill:** when and where to go (`game-ai`, `ai-behavior-design`, `npc-daily-life`); A*,
grids, hierarchies and flow fields in any engine (`pathfinding`); hundreds of agents
(`crowd-simulation`); `move_and_slide` and collision layers (`godot-physics`); tiles (`godot-tilemap`).

## Inputs

- `project.godot` (version, `navigation/` settings) and the scenes: bodies, their collision shapes, the
  level's static colliders.
- Decide the map, layers, cell size and baking moment yourself and say what you chose.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What does a character do when it cannot get to you? | waits as near as it can / gives up and goes back / finds another way to act from there | *Taste.* at step 4, when the player can stand where characters cannot go |

## Workflow

1. **Choose the area.** 3D, or 2D with free movement: a `NavigationRegion3D`/`2D` baked from the
   level. A game that moves by cells: `AStarGrid2D`, with no navigation server (`game-ai`, Gotchas). The
   navigation painted on tiles knows nothing of the body's width: bake a region from the layer instead.
2. **Bake for the body.** `agent_radius` at least that of the collision shape. Bodies of very different
   sizes need one map each. In 3D parse static colliders, not meshes:
   `geometry_parsed_geometry_type = PARSED_GEOMETRY_STATIC_COLLIDERS`.
3. **Give the character an agent** and move it with the pattern below. The agent only says where to
   go next; the body is moved by your code.
4. **Handle the three endings**: arrived, came as near as possible (the goal cannot be reached), and
   lost the way. Each one is a different decision for its AI.
5. **Doors and changes.** A door between two areas: a `NavigationLink`, or a region of its own, whose `enabled`
   follows the door. New geometry: rebake with `bake_navigation_mesh(true)` and wait for `bake_finished`.
6. **Avoidance only between things that move.** It pushes velocities apart and knows no walls. More in
   [avoidance and changing levels](references/avoidance-and-changes.md).
7. **Check** with the review gate, and in play with `check_ai_run.py` of `ai-behavior-design`.

## Pattern: follow a path (3D)

Attach it to a `CharacterBody3D` with a child `NavigationAgent3D`. In 2D, change the types and drop the lines
of gravity and height.

```gdscript
extends CharacterBody3D

signal arrived
signal way_blocked  # as near as it can get, and that is not the goal

@export var speed := 3.0
var is_travelling := false

@onready var agent: NavigationAgent3D = $NavigationAgent3D


func go_to(goal: Vector3) -> void:
	agent.target_position = goal
	is_travelling = true


func _physics_process(delta: float) -> void:
	var walk := Vector3.ZERO
	if is_travelling and is_map_ready():
		var next := agent.get_next_path_position()  # once per physics frame, also updates the agent
		if agent.is_navigation_finished():
			is_travelling = false
			if agent.is_target_reachable():
				arrived.emit()
			else:
				way_blocked.emit()
		else:
			var way := next - global_position
			way.y = 0.0  # the mesh floats over the floor
			walk = way.normalized() * minf(speed, way.length() / delta)
	velocity = Vector3(walk.x, velocity.y, walk.z)
	if not is_on_floor():
		velocity += get_gravity() * delta
	move_and_slide()


# Empty for some physics frames after the scene starts. Asking before the first iteration is an
# engine error, and the first iteration may still have no regions: both questions are needed.
func is_map_ready() -> bool:
	var map := agent.get_navigation_map()
	return NavigationServer3D.map_get_iteration_id(map) > 0 and \
			NavigationServer3D.map_get_closest_point_owner(map, global_position).is_valid()
```

For a goal that moves, call `go_to` again when it has moved more than about a metre or every
0.25 to 0.5 s, not every frame.

## Defaults

| Item | Default | Source |
|---|---|---|
| `agent_radius` of the bake | The body's radius, rounded up to a whole number of cells | Common practice |
| Cell size and height | 0.25 in 3D, 1 in 2D; the same in the mesh and in the map | Godot 4.8 defaults |
| `path_desired_distance`, `target_desired_distance` | 3D: 1 m each. 2D: 20 and 10 px. At least what the body covers in one physics frame | Godot 4.8 defaults |
| Asking for the path again | On a moved goal, 0.25 to 0.5 s | Common practice (`game-ai`) |
| Avoidance | Off; on for bodies that meet in the open | Godot 4.8 default |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One baked region, one agent script, the check run once. |
| indie | The check on every level scene, doors, and what each character does when the way is blocked. |
| aa | One map per size, costs by area, rebakes by zones. |
| aaa | Baked zones loaded with the world, a budget of path requests per frame. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Everyone can reach every goal | Put in the group `nav_goal` the places that agents must reach, then `godot --headless --path <project> --script <this skill>/assets/check_navigation.gd -- res://<level>.tscn` | exit 0 and `navigation problems: 0`, for each level |
| Nobody gets stuck in play | `check_ai_run.py` of `ai-behavior-design` on bot runs of those levels | exit 0 |
| No engine errors | `forjia engine logs` | no `Navigation` errors or warnings |

## Gotchas

- **The first path is empty** → the map is built on other threads and arrives some physics frames
  later; `map_get_iteration_id()` already grows before the regions are in, and asking for a place while it
  is 0 logs an engine error → both questions, as `is_map_ready()` does. One `await physics_frame` is not
  enough.
- **`is_navigation_finished()` is true and it is not there** → the goal cannot be reached and the path
  ends at the nearest place → `is_target_reachable()` tells them apart.
- **`is_target_reachable()` is false for a good goal** → it was asked before `get_next_path_position()`
  worked the path out.
- **It looks at the floor, or leans** → `next` is above or below the body → set its `y` to zero before
  `look_at`, and skip `look_at` when the way is almost zero.
- **It shakes at the end** → it goes on moving after `is_navigation_finished()`, or passes the point in
  one frame → stop, and limit the last step as the pattern does.
- **It catches on corners** → baked for a thinner body → the check says both numbers.
- **Nothing is baked in 3D, or baking stalls the game** → visual meshes are read back from the graphics card →
  parse static colliders, and put the level under the region or in its source group.
- **An obstacle does not change the path** → a `NavigationObstacle` only affects avoidance, unless it is set to
  affect the bake → rebake, or use a link or region that is switched.
- **With avoidance on, bodies still overlap** → the body does not use the velocity that
  `velocity_computed` gives → see the reference.

## Resources

- [check_navigation.gd](assets/check_navigation.gd): run it on every level after changing it or its characters.
- [Avoidance and changing levels](references/avoidance-and-changes.md): read at steps 5 and 6.
- `references/skill-sources.md`: what was tried and where the rest comes from; only to check or update it.
