# Fixture level: a player moved by four actions, a keeper to talk to (two lines), a door that
# finishes the level once the keeper has spoken, and a wall the bot cannot pass.
extends Node2D

const SPEED := 120.0
const TALK_RANGE := 24.0

var player := Vector2.ZERO
var keeper := Vector2(160, 40)
var door := Vector2(160, 160)
var lines_left := 0
var talked := false
var complete := false
var _events: Array = []


func _ready() -> void:
	add_to_group("forjia_bot")


func _physics_process(delta: float) -> void:
	if lines_left == 0:
		var direction := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		var next := player + direction * SPEED * delta
		if next.x < 300.0:  # the wall
			player = next
	if talked and player.distance_to(door) < TALK_RANGE and not complete:
		complete = true
		_events.append({"event": "success", "what": "door opened"})


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("interact"):
		return
	if lines_left > 0:
		lines_left -= 1
		if lines_left == 0:
			talked = true
	elif player.distance_to(keeper) < TALK_RANGE:
		lines_left = 2


func forjia_state() -> Dictionary:
	return {"player.position": player, "dialogue.open": lines_left > 0,
		"quest.keeper": "done" if talked else "todo", "level.complete": complete,
		"game.state": "level-01", "debug.cheats": false}


func forjia_targets() -> Dictionary:
	return {"npc:keeper": keeper, "exit:door": door, "item:beyond-wall": Vector2(400, 0)}


func forjia_events() -> Array:
	var out := _events
	_events = []
	return out
