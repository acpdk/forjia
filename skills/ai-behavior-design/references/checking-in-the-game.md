# Checking characters in the running game

Contents: what the game tells the bot; the independent line; hooks by engine; routes that provoke
the mistakes; reading the answer; what it does not prove.

A spec that passes says nothing about the game. The playthrough bot (`playthrough-bot`) plays, the
game tells what each character is doing, and `check_ai_run.py` looks for the mistakes that players
notice first: stuck, going round, changing its mind and seeing through walls.

## What the game tells

Add these flat keys to the bot's state hook, for each character that is active. The bot writes one
`npc` line per tick (0.1 s) with them. They work the same in every engine, and only read.

| Key | Value |
|---|---|
| `npc.<id>.kind` | The archetype's `name` in `docs/ai/ai-spec.json`. Leave it out for the characters of `docs/npcs.json`: their id is enough |
| `npc.<id>.state` | The state or activity now |
| `npc.<id>.at` | Its position |
| `npc.<id>.to` | Where it is trying to go **now**: the end of its route, not the next corner. Leave it out while it stands on purpose (a queue, a closed door, aiming, talking) |
| `npc.<id>.sees` | `true` while its senses say that it sees the player. Leave it out for characters that do not look for the player |
| `npc.<id>.clear` | `true` when nothing solid is between its eyes and the player. Required with `sees` |

## The independent line

Measure `clear` in the hook with a ray of its own against the solid level, from the eyes to the
player's head, chest and feet, true when any of them arrives. Never copy the result of the character's
own sense: a wrong layer mask would then agree with itself, and the check would pass a guard that
sees through walls.

## Hooks by engine

- **Godot, Unity, Unreal, browser**: in the bridge's state hook. In Godot, inside `forjia_state()`, where `result` is
  the dictionary it returns, `player` the player and `solid` the layers of the level that block sight:

```gdscript
func add_characters(result: Dictionary, player: Node3D, solid: int) -> void:
	var space := player.get_world_3d().direct_space_state
	for npc: Node3D in get_tree().get_nodes_in_group("npc"):
		var key := "npc.%s." % String(npc.name).to_snake_case()
		result[key + "state"] = npc.state_name
		result[key + "at"] = npc.global_position
		if npc.is_travelling:
			result[key + "to"] = npc.destination
		result[key + "sees"] = npc.sees_player
		result[key + "clear"] = [1.6, 1.0, 0.1].any(func(height: float) -> bool:
			var ray := PhysicsRayQueryParameters3D.create(npc.eyes.global_position,
					player.global_position + Vector3.UP * height, solid)
			return space.intersect_ray(ray).is_empty())
```

- **ForjIA Engine**: the bot reads the fields of `State` by name, so a map `npc` from id to a structure with these
  fields is the hook. Skip an absent `to` (`#[serde(skip_serializing_if = "Option::is_none")]`), and fill `clear` with
  `World::cast_ray`.

`state_name`, `is_travelling`, `destination`, `sees_player` and `eyes` stand for whatever the game calls them.

## Routes that provoke the mistakes

One route per situation, in `docs/levels/routes/ai/` (`docs/levels/routes/npcs/` for characters that do
not fight), each starting in a small test scene of the real level pieces. Use the ones that apply:

- the player walks in front, then behind a wall, and stays there;
- the player stands exactly at the distance where a character changes its mind, and steps in and out;
- the player goes where a character cannot follow, then comes back;
- several characters go through the same door at once, and one of them stops in it;
- the character's goal disappears, closes or is taken while it walks;
- nobody interferes for several minutes.

Then the ordinary routes of the levels: run the check on them too.

## Reading the answer

| It says | Look first at |
|---|---|
| is stuck | the captures there; the size used for the route against the body's; a goal outside the walkable area; two characters pushing each other; `to` still set while it waits on purpose |
| goes round | the distance at which a point counts as reached, against speed; a route asked for again every frame |
| dithers | one threshold for going in and out of a state; two rules that undo each other; a score with no advantage for what is being done |
| sees through something solid | the layers of its own ray; one ray to the feet or the centre; `sees` kept on by memory (store the last place seen apart) |
| in no run | the route, or a character that never appears |

If a character senses through walls by design, write in its archetype `"senses_through_walls": "<how the player
knows>"`. Change a limit of the script only for a reason of this game, and write it where the command is.

## What it does not prove

That they are fun, clever or believable. It removes the mistakes that hide it: watch them, and let
other people play (`playtesting`).
