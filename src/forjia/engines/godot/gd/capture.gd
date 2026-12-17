# Renders a scene for a number of frames and saves the viewport to a PNG.
# Usage: godot --path PROJECT -s capture.gd -- res://scene.tscn /abs/out.png WIDTH HEIGHT FRAMES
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
	_out = args[1]
	root.size = Vector2i(int(args[2]), int(args[3]))
	root.add_child(packed.instantiate())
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
	print("FORJIA_RESULT " + JSON.stringify({"ok": ok, "message": message, "png": _out}))
	quit(0 if ok else 1)
