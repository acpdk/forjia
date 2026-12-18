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
            assert options == "manual" or all(
                isinstance(c, list) for m, c in options.items() if m not in ("archive", "github"))
            if isinstance(options, dict) and "archive" in options:
                assert options["archive"].startswith("https://"), name
            if isinstance(options, dict) and "github" in options:
                assert {"repo", "asset"} <= set(options["github"]), name
        for plugin in entry.get("plugins", []):
            assert {"name", "source", "when", "purpose"} <= set(plugin), (name, plugin)
            assert ("action" in plugin) != ("commands" in plugin), (name, plugin)
            assert plugin["when"] in ("always", "optional") or \
                plugin["when"].startswith("engine:"), (name, plugin)


def test_every_tool_runs_without_a_window_or_a_person():
    """No editor menus, clicks or settings by hand: agents drive every tool from the command
    line, and what needs a person's account is a one-time prerequisite, never a run step."""
    data = plan_module.tools_data()
    text = (Path(plan_module.data_path(plan_module.TOOLS_FILE))).read_text(encoding="utf-8")
    assert " > " not in text.split("tools:", 1)[1], "a menu path means a window"
    gone = {"krita", "gimp", "audacity", "armorpaint"}
    assert not gone & set(data["tools"])
    for name, entry in data["tools"].items():
        assert "settings" not in entry, name
        if name not in ("o3de", "cryengine", "git", "git-lfs", "toktx", "basisu", "dotnet",
                        "uv", "node", "godot-mono"):
            assert entry.get("headless"), f"{name}: say how agents run it without a window"
        for plugin in entry.get("plugins", []):
            assert "steps" not in plugin, (name, plugin["name"])
    for name in ("unreal", "unity-hub"):
        assert data["tools"][name]["prerequisites"], name
    assert {"imagemagick", "xvfb", "fluidsynth", "butler", "steamcmd"} <= set(data["tools"])


def test_setup_plan_for_a_godot_project(tmp_path, forjia, monkeypatch):
    (tmp_path / "game.yaml").write_text(
        "engine:\n  name: godot\n  access: [cli, mcp]\n"
        "tools:\n  modeling: {name: blender}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    code, envelope = forjia("setup", "plan")
    assert code == 0
    actions = envelope["data"]["actions"]
    plugins = {a["name"] for a in actions if a["kind"] == "plugin"}
    assert {"GUT", "Export templates"} <= plugins
    assert all(a["safe"] for a in actions if a["kind"] == "plugin")
    files = {Path(a["file"]).name for a in actions if a["kind"] == "repo-file"}
    assert files == {".gitattributes", ".gitignore"}
    code, envelope = forjia("setup", "apply")
    assert code == 0
    assert not (tmp_path / ".gitattributes").exists()  # nothing changes without --yes
