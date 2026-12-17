# Loads each script given after `--` and reports whether it compiles.
# Usage: godot --headless --path PROJECT -s check_script.gd -- res://a.gd res://b.gd
extends SceneTree


func _initialize() -> void:
	var results := []
	var all_ok := true
	for path in OS.get_cmdline_user_args():
		var script: Script = ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE)
		var valid := script != null and script.can_instantiate()
		all_ok = all_ok and valid
		results.append({"path": path, "compiles": valid})
	print("FORJIA_RESULT " + JSON.stringify({"ok": all_ok, "scripts": results}))
	quit(0 if all_ok else 1)
