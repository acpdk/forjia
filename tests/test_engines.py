from forjia.engines.routing import mcp_route
from forjia.envelope import EXIT_BAD_INPUT, EXIT_TOOL_MISSING


def test_mcp_route_for_unity_scene_ops():
    envelope = mcp_route("unity", "scene.add", {"primitive": "box"})
    assert envelope.ok and envelope.data["route"] == "mcp"
    assert mcp_route("unity", "build", {}) is None
    assert mcp_route("godot", "scene.add", {}) is None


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
