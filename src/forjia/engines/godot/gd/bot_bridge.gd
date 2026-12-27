# forjia's bot bridge for Godot 4: loads a scene, connects to `forjia play run` and lets the
# bot play in lockstep through the project's own input actions.
# Usage: godot --path PROJECT [--headless] --fixed-fps 60 -s bot_bridge.gd -- SCENE HOST:PORT:TOKEN
#
# The game exposes what the bot may read from one node in the group "forjia_bot":
#   forjia_state() -> Dictionary    flat keys: player.position, level.complete, player.dead,
#                                   dialogue.open, game.state, room.id, debug.cheats, ...
#   forjia_targets() -> Dictionary  id -> position (Vector2/Vector3), e.g. "npc:keeper"
#   forjia_events() -> Array        events since the last call, in the bot-run log format
# The bridge only presses input actions (InputEventAction, as a player's device would) and
# reads those three methods; it never sets game state.
# It also measures the sound the game really plays: every 50 ms of real time it reads the
# peak of the Master bus; a peak at or above 0.01 of full scale is audible, and audible samples
# less than 0.5 s apart form one stretch. Each reply carries that measure as `audio`, with
# `wall`, the real seconds since the engine started.
extends SceneTree

const CONNECT_TIMEOUT_MS := 10000
const READ_TIMEOUT_MS := 60000
const AUDIO_SAMPLE_MS := 50
const AUDIBLE_PEAK := 0.01
const AUDIO_GAP_S := 0.5

var _peer := StreamPeerTCP.new()
var _buffer := PackedByteArray()
var _ready := false
var _frames_left := 0
var _tick := 0
var _hold := {}
var _capture := ""
var _token := ""
var _audio := {"measured": true, "peak": 0.0, "max_peak": 0.0, "audible_s": 0.0,
	"longest_s": 0.0, "sources": 1}
var _audio_next_ms := 0
var _audio_start := -1.0
var _audio_last := -1.0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		_fail("expected: SCENE HOST:PORT:TOKEN")
		return
	var parts := args[1].split(":")
	if parts.size() != 3:
		_fail("expected HOST:PORT:TOKEN, got " + args[1])
		return
	_token = parts[2]
	var packed := load(args[0]) as PackedScene
	if packed == null:
		_fail("cannot load scene " + args[0])
		return
	var scene := packed.instantiate()
	root.add_child(scene)
	current_scene = scene
	if _peer.connect_to_host(parts[0], int(parts[1])) != OK:
		_fail("cannot connect to forjia")
		return
	var deadline := Time.get_ticks_msec() + CONNECT_TIMEOUT_MS
	while _peer.get_status() == StreamPeerTCP.STATUS_CONNECTING and Time.get_ticks_msec() < deadline:
		_peer.poll()
		OS.delay_msec(5)
	if _peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		_fail("forjia did not accept the connection")
		return
	var actions := []
	for action in InputMap.get_actions():  # the built-in ui_* ones too: menus are moved with them
		actions.append(String(action))
	_send({"hello": _token, "engine": "godot", "version": Engine.get_version_info().string,
		"fps": Engine.physics_ticks_per_second, "actions": actions,
		"capture": DisplayServer.get_name() != "headless"})
	_ready = true
	_next_command()


func _physics_process(_delta: float) -> bool:
	if not _ready:
		return false
	_listen()
	_frames_left -= 1
	if _frames_left > 0:
		return false
	_reply()
	_next_command()
	return false


func _next_command() -> void:
	var line := _read_line()
	if line == "":
		_fail("forjia went away")
		return
	var command = JSON.parse_string(line)
	if typeof(command) != TYPE_DICTIONARY:
		_fail("forjia sent a line that is not a JSON object")
		return
	if command.get("quit", false):
		_release_all()
		_ready = false
		quit(0)
		return
	_tick = int(command.get("tick", 0))
	_frames_left = max(int(command.get("frames", 1)), 1)
	_capture = str(command.get("capture")) if command.get("capture") != null else ""
	_apply(command.get("hold", {}))


func _apply(hold: Dictionary) -> void:
	for action in _hold.keys():
		if not hold.has(action):
			_press(action, false, 0.0)
	for action in hold.keys():
		if InputMap.has_action(action) and (not _hold.has(action) or _hold[action] != hold[action]):
			_press(action, true, float(hold[action]))
	_hold = hold.duplicate()


func _press(action: String, pressed: bool, strength: float) -> void:
	if not InputMap.has_action(action):
		return
	var event := InputEventAction.new()
	event.action = action
	event.pressed = pressed
	event.strength = strength
	Input.parse_input_event(event)


func _release_all() -> void:
	for action in _hold.keys():
		_press(action, false, 0.0)
	_hold = {}


func _reply() -> void:
	_audio["wall"] = Time.get_ticks_msec() / 1000.0
	var hooks := get_first_node_in_group("forjia_bot")
	var state := {}
	var targets := {}
	var events := []
	if hooks != null:
		if hooks.has_method("forjia_state"):
			state = _plain(hooks.forjia_state())
		if hooks.has_method("forjia_targets"):
			targets = _plain(hooks.forjia_targets())
		if hooks.has_method("forjia_events"):
			events = _plain(hooks.forjia_events())
	var captured = null
	var ui = null
	if _capture != "" and DisplayServer.get_name() != "headless":
		var image := root.get_texture().get_image()
		if image != null and image.save_png(_capture) == OK:
			captured = _capture
			ui = load(get_script().resource_path.get_base_dir().path_join("ui_dump.gd")).measure(root)
	_send({"tick": _tick, "t": _game_time(),
		"state": state, "targets": targets, "events": events, "captured": captured, "ui": ui,
		"audio": _audio})


func _listen() -> void:
	var now_ms := Time.get_ticks_msec()
	if now_ms < _audio_next_ms:
		return
	_audio_next_ms = now_ms + AUDIO_SAMPLE_MS
	var db: float = max(AudioServer.get_bus_peak_volume_left_db(0, 0),
		AudioServer.get_bus_peak_volume_right_db(0, 0))
	var peak := db_to_linear(db) if db > -150.0 else 0.0
	var now := now_ms / 1000.0
	var step := AUDIO_SAMPLE_MS / 1000.0
	_audio["peak"] = peak
	_audio["max_peak"] = max(float(_audio["max_peak"]), peak)
	if peak >= AUDIBLE_PEAK:
		if _audio_last < 0.0 or now - _audio_last > AUDIO_GAP_S:
			_audio_start = now
		_audio_last = now
		_audio["audible_s"] = float(_audio["audible_s"]) + step
		_audio["longest_s"] = max(float(_audio["longest_s"]), _audio_last - _audio_start + step)


func _game_time() -> float:
	return float(Engine.get_physics_frames()) / float(Engine.physics_ticks_per_second)


func _plain(value):
	match typeof(value):
		TYPE_VECTOR2, TYPE_VECTOR2I:
			return [value.x, value.y]
		TYPE_VECTOR3, TYPE_VECTOR3I:
			return [value.x, value.y, value.z]
		TYPE_DICTIONARY:
			var out := {}
			for key in value.keys():
				out[str(key)] = _plain(value[key])
			return out
		TYPE_ARRAY:
			var items := []
			for item in value:
				items.append(_plain(item))
			return items
		TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING:
			return value
		TYPE_STRING_NAME, TYPE_NODE_PATH:
			return str(value)
	return str(value)


func _send(message: Dictionary) -> void:
	_peer.put_data((JSON.stringify(message) + "\n").to_utf8_buffer())


func _read_line() -> String:
	var deadline := Time.get_ticks_msec() + READ_TIMEOUT_MS
	while Time.get_ticks_msec() < deadline:
		var newline := _buffer.find(10)
		if newline >= 0:
			var line := _buffer.slice(0, newline).get_string_from_utf8()
			_buffer = _buffer.slice(newline + 1)
			return line
		_peer.poll()
		if _peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
			return ""
		var available := _peer.get_available_bytes()
		if available > 0:
			var chunk := _peer.get_partial_data(available)
			if chunk[0] == OK:
				_buffer.append_array(chunk[1])
		else:
			OS.delay_msec(1)
	return ""


func _fail(message: String) -> void:
	_ready = false
	push_error("forjia bot bridge: " + message)
	print("FORJIA_RESULT " + JSON.stringify({"ok": false, "message": message}))
	quit(1)
