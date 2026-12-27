# What `check_platform.py ui` needs to know of a screen: the controls and texts a player sees,
# with their rectangles in the pixels of the capture. It reads Control nodes and
# TouchScreenButton, so whatever a game paints with _draw or as sprites is not here.
extends RefCounted

var _found := []  # drawn first to last: {"node", "rect", "row"}
var _covers := []  # the same order: {"node", "rect", "after"}


static func measure(root: Window) -> Array:
	var dump = new()
	var layers := {}
	dump._sort(root, 0, layers)
	var order := layers.keys()
	order.sort()
	for layer in order:
		for node in layers[layer]:
			dump._look(node)
	return dump._rows()


# A CanvasLayer is drawn by its number, and inside one the tree's order says what is on top.
func _sort(node: Node, layer: int, layers: Dictionary) -> void:
	if node is SubViewport or (node is Window and node.get_parent() != null):
		return  # a view of its own, with its own pixels
	if node is CanvasLayer:
		if not node.visible:
			return
		layer = node.layer
	if node is CanvasItem and node.is_visible_in_tree():
		if not layers.has(layer):
			layers[layer] = []
		layers[layer].append(node)
	for child in node.get_children():
		_sort(child, layer, layers)


func _look(node: CanvasItem) -> void:
	if node is TouchScreenButton:
		var size := Vector2.ZERO
		if node.texture_normal != null:
			size = node.texture_normal.get_size()
		elif node.shape != null:
			size = node.shape.get_rect().size
		_add(node, Rect2(Vector2.ZERO, size), "button", 0)
		return
	if not node is Control or _in_grid(node):
		return
	var own := Rect2(Vector2.ZERO, node.size)
	if node.mouse_filter == Control.MOUSE_FILTER_STOP and _paints(node):
		_covers.append({"node": node, "rect": _on_screen(node, own), "after": _found.size()})
	if _is_grid(node):
		_add(node, own, "grid", 0)
	elif node is BaseButton or node is Slider or node is LineEdit or node is TextEdit \
			or node is ItemList or node is TabBar:
		_add(node, own, "button", _font(node) if _text(node) != "" else 0)
	elif (node is Label or node is RichTextLabel) and _text(node) != "":
		_add(node, own, "text", _font(node))


func _add(node: CanvasItem, own: Rect2, kind: String, font: int) -> void:
	var rect := _on_screen(node, own)
	if rect.size.x <= 0.0 or rect.size.y <= 0.0 or _scrolled_away(node, rect):
		return
	var row := {"id": String(node.name), "kind": kind, "rect": [snappedf(rect.position.x, 0.1),
		snappedf(rect.position.y, 0.1), snappedf(rect.size.x, 0.1), snappedf(rect.size.y, 0.1)]}
	if String(node.name).begins_with("@") and _text(node) != "":
		row["id"] = _text(node).left(30)  # a node made by code has no name of its own
	if kind == "grid":
		row["columns"] = node.columns
		row["rows"] = ceili(float(_cells(node)) / node.columns)
	if font > 0:
		row["text_px"] = roundi(font * _to_screen(node).get_scale().y)
	_found.append({"node": node, "rect": rect, "row": row})


# What a menu laid over it hides from the player's finger is not on this screen.
func _rows() -> Array:
	var rows := []
	for i in _found.size():
		var item: Dictionary = _found[i]
		var hidden := false
		for cover in _covers:
			if cover["after"] > i and cover["rect"].grow(1.0).encloses(item["rect"]) \
					and cover["node"] != item["node"] and not item["node"].is_ancestor_of(cover["node"]):
				hidden = true
				break
		if not hidden:
			rows.append(item["row"])
	return rows


func _to_screen(node: CanvasItem) -> Transform2D:
	return node.get_viewport().get_final_transform() * node.get_global_transform_with_canvas()


func _on_screen(node: CanvasItem, own: Rect2) -> Rect2:
	return _to_screen(node) * own


func _scrolled_away(node: CanvasItem, rect: Rect2) -> bool:
	var up := node.get_parent()
	while up != null:
		if up is ScrollContainer and \
				not _on_screen(up, Rect2(Vector2.ZERO, up.size)).grow(1.0).encloses(rect):
			return true
		up = up.get_parent()
	return false


func _paints(node: Control) -> bool:
	if node is ColorRect:
		return node.color.a * node.modulate.a >= 0.2
	return node is Panel or node is PanelContainer or (node is TextureRect and node.texture != null)


# Cells that touch each other are one control; buttons with a gap between them are buttons.
func _is_grid(node: Node) -> bool:
	return node is GridContainer and node.get_theme_constant("h_separation") <= 0 \
		and node.get_theme_constant("v_separation") <= 0 and _cells(node) > 0


func _cells(node: Node) -> int:
	return node.get_children().filter(func(c): return c is BaseButton and c.visible).size()


func _in_grid(node: Node) -> bool:
	return node.get_parent() != null and node is BaseButton and _is_grid(node.get_parent())


func _text(node: Node) -> String:
	var text = node.get("text")
	return text.strip_edges() if text is String else ""


func _font(node: Control) -> int:
	if node is Label and node.label_settings != null:
		return node.label_settings.font_size
	return node.get_theme_font_size("normal_font_size" if node is RichTextLabel else "font_size")
