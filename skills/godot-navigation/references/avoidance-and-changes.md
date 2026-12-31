# Avoidance and changing levels

## Avoidance

`NavigationAgent.avoidance_enabled` makes agents of the same map keep apart. It works on velocities:
you give the one you want, and the server answers with a safe one.

```gdscript
func _ready() -> void:
	agent.avoidance_enabled = true
	agent.radius = 0.5       # of the body, for the others
	agent.max_speed = speed  # the answer is never faster
	agent.velocity_computed.connect(_on_velocity_computed)


func steer(wanted: Vector3) -> void:
	agent.velocity = wanted  # every physics frame, zero included


func _on_velocity_computed(safe: Vector3) -> void:
	velocity = Vector3(safe.x, velocity.y, safe.z)
	move_and_slide()
```

- `move_and_slide()` is called in one place only: here when avoidance is on, and in
  `_physics_process()` when it is off. In both, the body goes twice as fast.
- It does not know walls. In a corridor it can push a body against one: `move_and_slide()` stops it, and
  `check_ai_run.py` tells whether it stays there.
- Two that meet in a doorway may wait for each other for ever. Give one of them `avoidance_priority`, or let
  the AI decide who passes.
- `avoidance_layers` and `avoidance_mask` say who avoids whom: what a big creature ignores, for instance.

## Levels that change

| Change | Way | Watch |
|---|---|---|
| A door, a bridge, a lift that stops | `NavigationLink` between both sides, or a small region in the opening; switch `enabled` | A path already given goes on: ask again when the door changes |
| A place that costs more | `enter_cost` and `travel_cost` of a region | They multiply the distance: under 1 makes far ways look near |
| Only some may pass | `navigation_layers` of the region and of the agent | A character with no layer in common gets an empty path |
| Built or destroyed geometry | One region per zone and `bake_navigation_mesh(true)` for the zone that changed | Until `bake_finished` the old one is in use; do not ask for a new bake while one runs |
| A generated level | Build the colliders, bake, wait until the map answers, then place the characters | Baking before the bodies are in the tree gives an empty mesh |

Regions join when their edges coincide. Two separately baked zones leave a gap as wide as the radius
of each: give the bake a `border_size` and a `filter_baking_aabb` that overlap the neighbour, or join them
with links.

A link only says that one can pass. Jumping, climbing or opening the door is for the game, when the agent
emits `link_reached`.
