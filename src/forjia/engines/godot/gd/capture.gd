# Renders a scene for a number of frames and saves the viewport to a PNG.
# Usage: godot --path PROJECT -s capture.gd -- res://scene.tscn /abs/out.png WIDTH HEIGHT FRAMES [CAMERA]
# CAMERA is a node path inside the scene (for example "Rig/Camera3D"); empty keeps the current camera.
extends SceneTree

var _frames_left := 0
var _out := ""


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 5:
		_finish(false, "expected: scene out width height frames")
		return
	var packed := load(args[0]) as PackedScene
	if packed == null:
		_finish(false, "cannot load scene " + args[0])
		return
	root.size = Vector2i(int(args[2]), int(args[3]))
	var scene := packed.instantiate()
	root.add_child(scene)
	if args.size() > 5 and args[5] != "":
		var camera := scene.get_node_or_null(NodePath(args[5]))
		if camera is Camera3D or camera is Camera2D:
			camera.make_current()
		else:
			_finish(false, "no Camera3D or Camera2D at " + args[5])
			return
	_out = args[1]
	_frames_left = max(int(args[4]), 2)


func _process(_delta: float) -> bool:
	if _out == "":
		return false
	_frames_left -= 1
	if _frames_left > 0:
		return false
	var image := root.get_texture().get_image()
	var error := image.save_png(_out)
	_finish(error == OK, "saved" if error == OK else "save_png failed: %d" % error)
	return true


func _finish(ok: bool, message: String) -> void:
	var png := _out
	_out = ""  # stop _process from saving again after quit is requested
	print("FORJIA_RESULT " + JSON.stringify({"ok": ok, "message": message, "png": png}))
	quit(0 if ok else 1)
