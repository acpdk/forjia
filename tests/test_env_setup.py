from pathlib import Path

from forjia.setup import plan as plan_module


def test_env_detect_and_doctor_return_envelopes(forjia):
    code, envelope = forjia("env", "detect")
    assert code == 0
    assert envelope["data"]["host"]["os"] in ("linux", "macos", "windows")
    assert {t["name"] for t in envelope["data"]["tools"]} >= {"godot", "blender", "ffmpeg"}
    code, envelope = forjia("doctor")
    assert code in (0, 1)
    assert "skills_dir" in envelope["data"]


def test_tools_yaml_is_consistent():
    data = plan_module.tools_data()
    assert set(plan_module.ENGINE_TOOLS.values()) <= set(data["tools"])
    for name, entry in data["tools"].items():
        assert entry.get("download", "").startswith("http"), name
        for os_name, options in (entry.get("install") or {}).items():
            assert os_name in ("windows", "macos", "linux"), name
            assert options == "manual" or all(isinstance(c, list) for c in options.values())
        for plugin in entry.get("plugins", []):
            assert {"name", "source", "when", "steps"} <= set(plugin), (name, plugin)


def test_setup_plan_for_a_godot_project(tmp_path, forjia, monkeypatch):
    (tmp_path / "game.yaml").write_text(
        "engine:\n  name: godot\n  access: [cli, mcp]\n"
        "tools:\n  modeling: {name: blender}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    code, envelope = forjia("setup", "plan")
    assert code == 0
    actions = envelope["data"]["actions"]
    plugins = {a["name"] for a in actions if a["kind"] == "plugin"}
    assert {"GUT", "godot-ai", "blender-mcp"} <= plugins
    assert "Send to Unreal" not in plugins
    files = {Path(a["file"]).name for a in actions if a["kind"] == "repo-file"}
    assert files == {".gitattributes", ".gitignore"}
    code, envelope = forjia("setup", "apply")
    assert code == 0
    assert not (tmp_path / ".gitattributes").exists()  # nothing changes without --yes
