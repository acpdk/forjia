"""Godot text formats edited without running Godot."""

import pytest

from forjia.engines.godot import cfg, inputs, scenes
from forjia.envelope import BadInput

PROJECT = """; Engine configuration file.
config_version=5

[application]

config/name="Lantern"
config/features=PackedStringArray("4.5")

[input]

jump={
"deadzone": 0.5,
"events": [Object(InputEventKey,"physical_keycode":32)]
}
"""


def test_config_round_trip_keeps_multiline_values():
    config = cfg.ConfigText.parse(PROJECT)
    assert cfg.unquote(config.get("application", "config/name")) == "Lantern"
    assert config.get("input", "jump").count("\n") == 3
    config.set("input", "fire", inputs.action_value(["mouse:left", "joy:x"]))
    again = cfg.ConfigText.parse(config.render())
    assert [k for k, _ in again.section("input")] == ["jump", "fire"]
    assert "InputEventMouseButton" in again.get("input", "fire")


def test_input_bindings():
    assert inputs.keycode("space") == 32
    assert inputs.keycode("w") == ord("W")
    assert inputs.keycode("escape") == (1 << 22) | 0x01
    with pytest.raises(BadInput):
        inputs.event("key:hyperspace")


def test_scene_create_and_add(tmp_path):
    path = tmp_path / "level.tscn"
    path.write_text(scenes.new_scene("Level", "3d"))
    path.write_text(scenes.add_to_scene(path, None, "box", None, ".", [1, 2, 3]))
    path.write_text(scenes.add_to_scene(path, "res://hero.glb", None, None, ".", [0, 0, 0]))
    path.write_text(scenes.add_to_scene(path, None, "box", None, ".", [0, 0, 0]))
    text = path.read_text()
    assert '[sub_resource type="BoxMesh"' in text
    assert 'instance=ExtResource("ext_forjia1")' in text
    assert 'name="Box2"' in text
    assert text.index("ext_resource") < text.index("sub_resource") < text.index("[node")
    assert "Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 1.0, 2.0, 3.0)" in text


def test_scene_add_2d_texture_and_script(tmp_path):
    path = tmp_path / "ui.tscn"
    path.write_text(scenes.new_scene("Hud", "2d"))
    path.write_text(scenes.add_to_scene(path, "res://icon.png", None, "Icon", ".", [5, 6]))
    path.write_text(scenes.attach_script(path, "res://hud.gd"))
    text = path.read_text()
    assert 'type="Sprite2D"' in text and "position = Vector2(5.0, 6.0)" in text
    assert 'script = ExtResource("ext_forjia2")' in text
    with pytest.raises(BadInput):
        scenes.add_to_scene(path, None, "box", None, ".", [0, 0])


def test_engine_cli_on_text_project(tmp_path, forjia, monkeypatch):
    project = tmp_path / "game"
    project.mkdir()
    (project / "project.godot").write_text(PROJECT)
    (project / "main.tscn").write_text(scenes.new_scene("Main", "3d"))
    monkeypatch.chdir(project)
    code, envelope = forjia("engine", "project.info", "--engine", "godot")
    assert code == 0
    assert envelope["data"]["input_actions"] == ["jump"]
    code, envelope = forjia("engine", "scene.create", "--engine", "godot", "--name", "forest-path")
    assert envelope["data"]["scene"] == "res://scenes/forest-path.tscn"
    assert "ForestPath" in (project / "scenes" / "forest-path.tscn").read_text()
    code, _ = forjia("engine", "input.map", "--engine", "godot", "--actions",
                  '{"left": ["A", "left"]}')
    assert code == 0
    assert "left={" in (project / "project.godot").read_text()
