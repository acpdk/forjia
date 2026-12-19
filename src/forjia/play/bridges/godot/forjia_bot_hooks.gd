# What the forjia bot may read from the game. Add this node to the level scene (or an
# autoload), keep it in the group "forjia_bot" and fill the three methods from your game.
# The bridge only calls them; nothing here may change the game.
extends Node

var _events: Array = []


func _ready() -> void:
	add_to_group("forjia_bot")


# Flat keys. player.position is required; the rest is what your goals and waits use.
func forjia_state() -> Dictionary:
	var player := get_tree().get_first_node_in_group("player") as Node2D
	return {
		"player.position": player.global_position if player else Vector2.ZERO,
		"level.complete": false,
		"player.dead": false,
		"dialogue.open": false,
		"game.state": "level-01",
		"debug.cheats": false,
	}


# Target id -> position. Name targets by kind: npc:, item:, exit:, quest:.
func forjia_targets() -> Dictionary:
	var targets := {}
	for npc in get_tree().get_nodes_in_group("npc"):
		targets["npc:" + npc.name.to_snake_case()] = npc.global_position
	return targets


# Events since the last call, in the bot-run format: audio, choice, success, fail, and for the
# writing checks line, control and objective.
# Call log_event() from the game, e.g. log_event({"event": "audio", "kind": "sfx", ...}) or
# log_event({"event": "line", "id": "ferry.intro.001", "speaker": "harbour_master"}).
func forjia_events() -> Array:
	var out := _events
	_events = []
	return out


func log_event(event: Dictionary) -> void:
	_events.append(event)
