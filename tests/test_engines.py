import json

import pytest

from forjia.engines.godot import runtime
from forjia.engines.godot.backend import GodotBackend
from forjia.engines.routing import mcp_route
from forjia.engines.unity import UnityBackend
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING
from forjia.proc import ProcResult


def test_mcp_route_for_unity_scene_ops():
    envelope = mcp_route("unity", "scene.add", {"primitive": "box"})
    assert envelope.ok and envelope.data["route"] == "mcp"
    assert "com.coplaydev.unity-mcp" in envelope.data["server"]
    assert mcp_route("unity", "build", {}) is None
    assert mcp_route("godot", "scene.add", {}) is None


@pytest.mark.parametrize(("package", "found"), [
    ("com.unity.ai.assistant", True), ("com.coplaydev.unity-mcp", True),
    ("com.unity.inputsystem", False)])
def test_unity_project_info_says_if_an_mcp_package_is_installed(tmp_path, package, found):
    (tmp_path / "ProjectSettings").mkdir()
    (tmp_path / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.62f1\n")
    (tmp_path / "Packages").mkdir()
    (tmp_path / "Packages/manifest.json").write_text(json.dumps({"dependencies": {package: "1"}}))
    assert UnityBackend(tmp_path).dispatch("project.info", {}).data["mcp_package"] is found


def test_game_yaml_access_routes_to_mcp(tmp_path, forjia, monkeypatch):
    (tmp_path / "game.yaml").write_text("engine:\n  name: unreal\n  access: [mcp, cli]\n")
    monkeypatch.chdir(tmp_path)
    code, envelope = forjia("engine", "scene.create", "--name", "Arena")
    assert code == 0
    assert envelope["data"]["access"] == "mcp"


def test_missing_engine_binary_is_exit_3(tmp_path, forjia, monkeypatch):
    project = tmp_path / "unity-game"
    (project / "ProjectSettings").mkdir(parents=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 6000.0.1f1")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    code, envelope = forjia("engine", "test", "--engine", "unity", "--project", project)
    assert code == EXIT_TOOL_MISSING
    assert "6000.0.1f1" in envelope["summary"]


def test_cryengine_is_manual(tmp_path, forjia):
    code, envelope = forjia("engine", "build", "--engine", "cryengine", "--project", tmp_path)
    assert code == 1
    assert envelope["data"]["access"] == "manual"
    assert envelope["data"]["steps"][0].startswith("1. ")


def test_manual_steps_become_computer_use_when_game_yaml_allows_it(tmp_path, forjia,
                                                                  monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "game.yaml").write_text(
        "game:\n  name: lantern-keeper\nengine:\n  name: cryengine\n"
        "  access: [cli, computer-use]\n", encoding="utf-8")
    code, envelope = forjia("engine", "build", "--project", tmp_path)
    assert code == 1 and envelope["data"]["access"] == "computer-use"
    assert "computer use" in envelope["summary"] and envelope["data"]["verify"]


def test_no_engine_is_bad_input(forjia):
    code, _ = forjia("engine", "run")
    assert code == EXIT_BAD_INPUT


def test_unreal_project_create_and_info(tmp_path, forjia):
    target = tmp_path / "Arena"
    code, _ = forjia("engine", "project.create", "--engine", "unreal", "--path", target,
                  "--version", "5.6")
    assert code == 0
    code, envelope = forjia("engine", "project.info", "--engine", "unreal", "--project", target)
    assert code == 0
    assert envelope["data"]["version"] == "5.6"


def test_godot_logs_without_project_is_bad_input(tmp_path, forjia):
    code, envelope = forjia("engine", "logs", "--engine", "godot", "--project", tmp_path)
    assert code == EXIT_BAD_INPUT
    assert "project.godot" in envelope["summary"]


def test_godot_create_takes_version_from_game_yaml(tmp_path, forjia, monkeypatch):
    (tmp_path / "game.yaml").write_text("engine:\n  name: godot\n  version: 4.8.1\n")
    monkeypatch.chdir(tmp_path)
    code, envelope = forjia("engine", "project.create", "--path", tmp_path / "g", "--dry-run")
    assert code == 0
    assert "Godot 4.8 " in envelope["summary"]


def test_o3de_info_reports_engine_name_apart_from_version(tmp_path, forjia, monkeypatch):
    (tmp_path / "project.json").write_text('{"project_name": "Arena", "engine": "o3de"}')
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    code, envelope = forjia("engine", "project.info", "--engine", "o3de", "--project", tmp_path)
    assert code == 0
    assert envelope["data"]["engine_name"] == "o3de"
    assert envelope["data"]["version"] is None


def test_project_create_uses_name_not_current_folder(tmp_path, forjia, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".gitignore").write_text("mine\n")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    code, envelope = forjia("engine", "project.create", "--engine", "godot", "--name", "mygame")
    assert code == 0, envelope
    assert (tmp_path / "mygame" / "project.godot").is_file()
    assert (tmp_path / ".gitignore").read_text() == "mine\n"


def test_godot_create_keeps_existing_files(tmp_path, forjia, monkeypatch):
    target = tmp_path / "g"
    target.mkdir()
    (target / ".gitignore").write_text("mine\n")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    code, envelope = forjia("engine", "project.create", "--engine", "godot", "--path", target)
    assert code == 0
    assert (target / ".gitignore").read_text() == "mine\n"
    assert any(".gitignore" in w for w in envelope["warnings"])


def test_godot_input_map_accepts_a_single_key(tmp_path, forjia, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    forjia("engine", "project.create", "--engine", "godot", "--path", tmp_path / "g")
    code, _ = forjia("engine", "input.map", "--engine", "godot", "--project", tmp_path / "g",
                     "--actions", '{"jump": "space"}')
    assert code == 0
    text = (tmp_path / "g" / "project.godot").read_text()
    assert text.count("InputEventKey") == 1


def test_dry_run_does_not_launch(tmp_path, forjia):
    code, envelope = forjia("engine", "run", "--engine", "godot", "--project", tmp_path,
                            "--dry-run")
    assert code == 0
    assert envelope["data"]["dry_run"] is True


def test_unreal_release_maps_to_shipping():
    from forjia.engines.unreal import UNREAL_CONFIGS

    assert UNREAL_CONFIGS["release"] == "Shipping"
    assert UNREAL_CONFIGS["debug"] == "DebugGame"


def test_forjia_unity_overrides_the_install_folders(tmp_path, monkeypatch):
    from forjia.engines.unity import UnityBackend

    editor = tmp_path / "Unity"
    editor.write_text("", encoding="utf-8")
    project = tmp_path / "game"
    (project / "ProjectSettings").mkdir(parents=True)
    (project / "ProjectSettings" / "ProjectVersion.txt").write_text(
        "m_EditorVersion: 6000.7.0f1\n", encoding="utf-8")
    monkeypatch.setenv("FORJIA_UNITY", str(editor))
    assert UnityBackend(project)._editor("test") == str(editor)


@pytest.mark.parametrize("code, writes, passes", [(0, True, True), (0, False, False),
                                                  (1, True, False)])
def test_a_godot_build_is_judged_by_its_own_artifact(tmp_path, monkeypatch, code, writes, passes):
    # A failed export over yesterday's build used to say "Built".
    out = tmp_path / "builds" / "game.x86_64"
    out.parent.mkdir()
    out.write_bytes(b"yesterday")
    (tmp_path / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    (tmp_path / "export_presets.cfg").write_text(
        '[preset.0]\n\nname="Linux"\nplatform="Linux"\nexport_path="builds/game.x86_64"\n',
        encoding="utf-8")

    def export(*_args, **_kwargs):
        if writes:
            out.write_bytes(b"today's build")
        return ProcResult(["godot"], code, "", ""), {"errors": [], "warnings": []}, "log"

    monkeypatch.setattr(runtime, "run_godot", export)
    monkeypatch.setattr(GodotBackend, "require_binary", lambda *_a: "godot")
    assert GodotBackend(tmp_path).op_build({"preset": "Linux"}).ok is passes


def test_mcp_route_for_unreal_names_the_server_for_engines_before_5_9():
    server = mcp_route("unreal", "scene.add", {}).data["server"]
    assert "built in from 5.9" in server and "EngineWire" in server
