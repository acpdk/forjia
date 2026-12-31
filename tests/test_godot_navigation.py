"""godot-navigation: its pattern, its check script and the check of behaviour, in a real Godot."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.env.tools import locate

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/godot-navigation"
AI_RUN = ROOT / "skills/ai-behavior-design/scripts/check_ai_run.py"
GODOT = locate("godot")
pytestmark = pytest.mark.skipif(GODOT is None, reason="Godot not found (set FORJIA_GODOT)")

FLAT = """[gd_scene format=3]
[sub_resource type="NavigationPolygon" id="n"]
vertices = PackedVector2Array(0, 0, 400, 0, 400, 100, 0, 100)
polygons = Array[PackedInt32Array]([PackedInt32Array(0, 1, 2, 3)])
agent_radius = 10.0
[sub_resource type="CircleShape2D" id="c"]
radius = RADIUS
[node name="Flat" type="Node2D"]
[node name="Region" type="NavigationRegion2D" parent="."]
navigation_polygon = SubResource("n")
[node name="Walker" type="CharacterBody2D" parent="."]
position = Vector2(50, 50)
[node name="Shape" type="CollisionShape2D" parent="Walker"]
shape = SubResource("c")
[node name="Agent" type="NavigationAgent2D" parent="Walker"]
[node name="Goal" type="Marker2D" parent="." groups=["nav_goal"]]
position = Vector2(GOAL, 50)
"""


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "game"
    folder.mkdir()
    (folder / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Navigation"\n[input]\n'
        'nothing={"deadzone": 0.2, "events": []}\n', encoding="utf-8")
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    pattern = re.search(r"```gdscript\n(.*?)```", text, re.S).group(1)
    (folder / "walker.gd").write_text(pattern, encoding="utf-8")
    level = ROOT / "tests/fixtures/godot_navigation_level.gd"
    (folder / "level.gd").write_text(level.read_text(encoding="utf-8"), encoding="utf-8")
    return folder


def scene(project, **values) -> str:
    lines = "".join(f"{key} = {value}\n" for key, value in values.items())
    (project / "level.tscn").write_text(
        '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://level.gd" '
        f'id="1"]\n[node name="Level" type="Node3D"]\nscript = ExtResource("1")\n{lines}',
        encoding="utf-8")
    return "res://level.tscn"


def godot(project, script, *args):
    done = subprocess.run([str(GODOT), "--headless", "--path", str(project), "--script",
                           str(script), "--", *args], capture_output=True, text=True,
                          encoding="utf-8", timeout=120, check=False)
    said = done.stdout + done.stderr
    for mistake in ("SCRIPT ERROR", "Parse Error", "query failed"):
        assert mistake not in said, said
    return done.returncode, said


def check(project, name):
    return godot(project, SKILL / "assets/check_navigation.gd", name)


def test_the_check_tells_a_good_level_from_a_bad_one(project):
    code, said = check(project, scene(project))
    assert code == 0 and "agents: 1, goals: 1, navigation problems: 0" in said, said
    code, said = check(project, scene(project, goal="Vector3(30, 0, 0)"))
    assert code == 1 and "cannot reach Goal" in said, said
    code, said = check(project, scene(project, baked_for="0.25"))
    assert code == 1 and "catches on corners" in said, said


def test_the_check_reads_2d_too(project):
    path = project / "flat.tscn"
    path.write_text(FLAT.replace("RADIUS", "8.0").replace("GOAL", "350"), encoding="utf-8")
    code, said = check(project, "res://flat.tscn")
    assert code == 0, said
    path.write_text(FLAT.replace("RADIUS", "16.0").replace("GOAL", "900"), encoding="utf-8")
    code, said = check(project, "res://flat.tscn")
    assert code == 1 and "cannot reach Goal" in said and "catches on corners" in said, said
    path.write_text(re.sub(r"navigation_polygon = .*\n", "", FLAT).replace("RADIUS", "8.0")
                    .replace("GOAL", "350"), encoding="utf-8")
    code, said = check(project, "res://flat.tscn")
    assert code == 1 and "is empty" in said, said


def play(project, forjia, name, ended):
    route = {"level": "ai-walk", "start": "res://level.tscn", "controls": {"wait": "nothing"},
             "goal": {"walker.ended": ended}, "timeout_s": 30,
             "steps": [{"wait": {"walker.ended": ended}, "timeout_s": 25}]}
    path = project / f"{name}.json"
    path.write_text(json.dumps(route), encoding="utf-8")
    out = project.parent / name
    code, envelope = forjia("play", "run", path, "--engine", "godot", "--project", project,
                            "--out", out)
    done = subprocess.run([sys.executable, str(AI_RUN), str(out), "--json"], capture_output=True,
                          text=True, encoding="utf-8", check=False)
    return code, envelope, json.loads(done.stdout)["data"]["problems"]


def test_the_walker_goes_round_the_wall_and_its_behaviour_passes(project, forjia):
    scene(project)
    code, envelope, problems = play(project, forjia, "arrives", "arrived")
    assert code == 0, envelope
    assert problems == []


def test_a_goal_nobody_can_reach_ends_as_blocked(project, forjia):
    scene(project, goal="Vector3(30, 0, 0)")
    code, envelope, problems = play(project, forjia, "blocked", "blocked")
    assert code == 0, envelope
    assert problems == []


def test_a_walker_that_sees_through_the_wall_is_caught(project, forjia):
    scene(project, sees_through_walls="true")
    _, _, problems = play(project, forjia, "cheats", "arrived")
    assert len(problems) == 1 and "through something solid" in problems[0], problems


def test_a_body_that_walks_straight_to_the_goal_is_stuck_at_the_wall(project, forjia):
    walker = project / "walker.gd"
    text = walker.read_text(encoding="utf-8")
    asks = "agent.get_next_path_position()"
    straight = f"{asks}\n\t\tvar next := agent.target_position"
    walker.write_text(text.replace(f"var next := {asks}", straight), encoding="utf-8")
    scene(project)
    _, _, problems = play(project, forjia, "straight", "arrived")
    assert any("is stuck" in problem for problem in problems), problems


def test_what_the_skill_says_of_the_engine(project):
    probe = project / "probe.gd"
    probe.write_text("""extends SceneTree
func _initialize() -> void:
	var level: Node3D = load("res://level.tscn").instantiate()
	await process_frame
	root.add_child(level)
	var agent: NavigationAgent3D = level.walker.get_node("NavigationAgent3D")
	var map := agent.get_navigation_map()
	var island := Vector3(30, 0, 0)
	var early := false
	while not level.walker.is_map_ready():
		early = early or NavigationServer3D.map_get_iteration_id(map) > 0
		await physics_frame
	print("id before regions: ", early)
	var link := NavigationLink3D.new()
	link.start_position = Vector3(9, 0, 0)
	link.end_position = Vector3(29, 0, 0)
	level.add_child(link)
	for enabled: bool in [true, false]:
		link.enabled = enabled
		for frame in 10:
			await physics_frame
		var way := NavigationServer3D.map_get_path(map, Vector3(5, 0, 0), island, true)
		print("link ", enabled, ": ", way[-1].distance_to(island) < 1.0)
	var answers := []
	agent.velocity_computed.connect(func(safe: Vector3) -> void: answers.append(safe))
	agent.avoidance_enabled = true
	for frame in 20:
		agent.velocity = Vector3(1, 0, 0)
		await physics_frame
	print("safe: ", answers[-1].x > 0.5)
	print("signal: ", agent.has_signal("link_reached"))
	quit()
""", encoding="utf-8")
    scene(project)
    _, said = godot(project, probe)
    for line in ("id before regions: true", "link true: true", "link false: false",
                 "safe: true", "signal: true"):
        assert line in said, said
