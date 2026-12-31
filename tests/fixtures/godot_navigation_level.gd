# Fixture: a room with a wall, an island nobody can walk to, a walker that follows the published
# pattern, and what the bot reads of it. Everything is built here, so there is one file to read.
extends Node3D

const SOLID := 1

@export var goal := Vector3(5, 0, 0)
@export var baked_for := 0.5
@export var sees_through_walls := false

var walker: CharacterBody3D
var ended := ""
var region := NavigationRegion3D.new()


func _enter_tree() -> void:
	add_to_group("forjia_bot")
	region.navigation_mesh = NavigationMesh.new()
	region.navigation_mesh.agent_radius = baked_for
	region.navigation_mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	add_child(region)
	_solid(Vector3(0, -0.5, 0), Vector3(20, 1, 20))
	_solid(Vector3(0, 1, 0), Vector3(1, 2, 12))
	_solid(Vector3(30, -0.5, 0), Vector3(6, 1, 6))
	region.bake_navigation_mesh(false)
	var place := Marker3D.new()
	place.name = "Goal"
	place.position = goal
	place.add_to_group("nav_goal")
	add_child(place)
	walker = load("res://walker.gd").new()
	walker.name = "Walker"
	walker.position = Vector3(-5, 0.9, 0)
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = 0.4
	shape.shape.height = 1.8
	walker.add_child(shape)
	var agent := NavigationAgent3D.new()
	agent.name = "NavigationAgent3D"
	walker.add_child(agent)
	add_child(walker)


func _ready() -> void:
	walker.arrived.connect(func() -> void: ended = "arrived")
	walker.way_blocked.connect(func() -> void: ended = "blocked")
	walker.go_to(goal)


func _solid(at: Vector3, size: Vector3) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.position = at
	body.add_child(shape)
	region.add_child(body)


func forjia_state() -> Dictionary:
	var eyes := walker.global_position + Vector3.UP * 0.7
	var ray := PhysicsRayQueryParameters3D.create(eyes, goal + Vector3.UP, SOLID)
	ray.exclude = [walker.get_rid()]
	var is_clear := get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
	var state := {"player.position": goal, "walker.ended": ended, "npc.walker.at": walker.position,
		"npc.walker.state": "walks" if walker.is_travelling else "waits",
		"npc.walker.clear": is_clear, "npc.walker.sees": is_clear or sees_through_walls}
	if walker.is_travelling:
		state["npc.walker.to"] = goal
	return state


func forjia_targets() -> Dictionary:
	return {}


func forjia_events() -> Array:
	return []
