# Headless check of the navigation of a Godot 4.8 scene, 2D or 3D. Needs no GPU.
#
# Run from the project folder (the scene after "--" defaults to the main scene; the group after it
# holds the places that every agent must be able to reach, and defaults to "nav_goal"):
#   godot --headless --path . --script /abs/path/to/check_navigation.gd -- res://level.tscn nav_goal
# Exit code 0 means no problems and 1 means problems were found (listed on stderr).
extends SceneTree

const WAIT_FRAMES := 120  # a map is built on other threads, some physics frames after the scene


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var path: String = args[0] if args.size() > 0 else ProjectSettings.get_setting(
			"application/run/main_scene", "")
	var group: String = args[1] if args.size() > 1 else "nav_goal"
	var packed := load(path) as PackedScene if path != "" else null
	if packed == null:
		push_error("cannot load scene '%s'; pass one after --" % path)
		quit(1)
		return
	await process_frame  # root is not inside the tree until the first frame
	var scene := packed.instantiate()
	root.add_child(scene)

	var agents := scene.find_children("*", "NavigationAgent2D", true, false)
	agents.append_array(scene.find_children("*", "NavigationAgent3D", true, false))
	var goals := get_nodes_in_group(group)
	# Read now: an agent that moves would be measured somewhere else.
	var starts := agents.map(func(agent: Node) -> Variant: return agent.get_parent().global_position)
	var ends := goals.map(func(goal: Node) -> Variant: return goal.global_position)
	var names := agents.map(func(agent: Node) -> NodePath: return scene.get_path_to(agent.get_parent()))

	var problems := PackedStringArray()
	if agents.is_empty():
		problems.append("no NavigationAgent2D or NavigationAgent3D in the scene")
	if goals.is_empty():
		problems.append("nothing in the group '%s': add the places that agents must reach" % group)
	for index in agents.size():
		if not is_instance_valid(agents[index]):
			continue
		var map: RID = agents[index].get_navigation_map()
		if not await built(map, starts[index]):
			problems.append("%s: its navigation map is empty after %d physics frames; bake the region"
					% [names[index], WAIT_FRAMES] + " and check its navigation layers and map")
			continue
		if not is_instance_valid(agents[index]):
			continue
		problems.append_array(check_agent(agents[index], str(names[index]), starts[index]))
		for number in goals.size():
			if typeof(ends[number]) == typeof(starts[index]):
				var gap := shortfall(agents[index], map, starts[index], ends[number])
				if gap > reach_of(agents[index]):
					problems.append("%s cannot reach %s: the way ends %.2f away"
							% [names[index], goals[number].name, gap])

	for problem in problems:
		printerr("PROBLEM: " + problem)
	print("agents: %d, goals: %d, navigation problems: %d"
			% [agents.size(), goals.size(), problems.size()])
	quit(0 if problems.is_empty() else 1)


# The iteration id grows before the regions are in the map, so ask for a place too.
func built(map: RID, near: Variant) -> bool:
	for frame in WAIT_FRAMES:
		if server(near).map_get_iteration_id(map) > 0 \
				and server(near).map_get_closest_point_owner(map, near).is_valid():
			return true
		await physics_frame
	return false


func server(point: Variant) -> Object:
	return NavigationServer3D if point is Vector3 else NavigationServer2D


# On the ground: the mesh floats a little over the floor, and the origin may be at the waist.
func flat(offset: Variant) -> float:
	return Vector2(offset.x, offset.z).length() if offset is Vector3 else offset.length()


func reach_of(agent: Node) -> float:
	return maxf(agent.target_desired_distance, agent.path_desired_distance)


func shortfall(agent: Node, map: RID, from: Variant, to: Variant) -> float:
	var way: Variant = server(from).map_get_path(map, from, to, true, agent.navigation_layers)
	return flat(way[way.size() - 1] - to) if way.size() > 0 else INF


func check_agent(agent: Node, title: String, at: Variant) -> PackedStringArray:
	var problems := PackedStringArray()
	var map: RID = agent.get_navigation_map()
	var width := body_radius(agent.get_parent())
	var off := flat(server(at).map_get_closest_point(map, at) - at)
	if off > maxf(width, reach_of(agent)):
		problems.append("%s starts %.2f away from the walkable area" % [title, off])
	var baked := baked_radius(server(at).map_get_closest_point_owner(map, at))
	if baked >= 0.0 and width > baked * 1.01:
		problems.append("%s is %.2f wide from its centre and its map was baked for %.2f: it catches on corners"
				% [title, width, baked])
	return problems


func baked_radius(region: RID) -> float:
	for node in root.find_children("*", "NavigationRegion3D", true, false):
		if node.get_rid() == region and node.navigation_mesh != null:
			return node.navigation_mesh.agent_radius
	for node in root.find_children("*", "NavigationRegion2D", true, false):
		if node.get_rid() == region and node.navigation_polygon != null:
			return node.navigation_polygon.agent_radius
	return -1.0  # tiles and regions made by code do not say


func body_radius(body: Node) -> float:
	var widest := 0.0
	for node in body.get_children():
		if not (node is CollisionShape2D or node is CollisionShape3D) or node.shape == null:
			continue
		var shape: Resource = node.shape
		if shape is BoxShape3D:
			widest = maxf(widest, maxf(shape.size.x, shape.size.z) / 2.0)
		elif shape is RectangleShape2D:
			widest = maxf(widest, maxf(shape.size.x, shape.size.y) / 2.0)
		elif "radius" in shape:
			widest = maxf(widest, shape.radius)
	return widest
