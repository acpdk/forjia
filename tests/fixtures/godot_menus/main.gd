extends Control
const S := {"title": [["play", "gameplay"], ["settings", "settings"]],
	"settings": [["volume", ""], ["back", "<"]], "gameplay": [], "pause": [["resume", "<"], ["stop", "title"]]}
var stack := [["title", 0]]
var volume := 5
func _ready() -> void:
	add_to_group("forjia_bot")
	draw_screen()
func top() -> Array:
	return stack[-1]
func draw_screen() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	var box := VBoxContainer.new()
	add_child(box)
	for i in S[top()[0]].size():
		var b := Button.new()
		b.text = S[top()[0]][i][0]
		b.pressed.connect(use.bind(i))
		b.focus_entered.connect(func(): top()[1] = i)
		box.add_child(b)
	if box.get_child_count():
		(box.get_child(top()[1]) as Button).grab_focus()
func open(id: String) -> void:
	if id == "<":
		stack.pop_back()
	elif id in ["title", "gameplay"]:
		stack = [[id, 0]]
	else:
		stack.append([id, 0])
	draw_screen()
func use(i: int) -> void:
	var item: Array = S[top()[0]][i]
	if item[0] == "volume":
		volume -= 1
	if item[1] != "":
		open.call_deferred(item[1])
func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"):
		if top()[0] == "gameplay":
			open("pause")
		elif stack.size() > 1:
			open("<")
func forjia_state() -> Dictionary:
	var items: Array = S[top()[0]]
	return {"ui.screen": top()[0], "ui.focus": items[top()[1]][0] if items.size() else "",
		"game.paused": top()[0] == "pause", "settings.volume": volume}
