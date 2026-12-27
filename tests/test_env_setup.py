import subprocess
from pathlib import Path

import pytest

from forjia.env import browser
from forjia.locations import data_path
from forjia.setup import plan as plan_module
from forjia.setup import repo_files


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
                isinstance(c, list) for m, c in options.items() if m not in plan_module.DOWNLOADS)
            if isinstance(options, dict) and "archive" in options:
                assert options["archive"].startswith("https://"), name
            if isinstance(options, dict) and "binary" in options:
                for arch, source in options["binary"].items():
                    assert arch in ("x64", "arm64"), name
                    assert source["url"].startswith("https://"), name
                    assert len(source["sha256"]) == 64, name
            if isinstance(options, dict) and "github" in options:
                assert {"repo", "asset"} <= set(options["github"]), name
                assets = options["github"]["asset"]
                assert isinstance(assets, str) or set(assets) <= {"x64", "arm64"}, name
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
                        "uv", "node", "bun", "godot-mono"):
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


def plan_of(tmp_path, monkeypatch, forjia, game):
    (tmp_path / "game.yaml").write_text(game, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    code, envelope = forjia("setup", "plan")
    assert code == 0
    return [c for a in envelope["data"]["actions"] for c in a.get("commands", [])]


def test_the_plan_lists_nothing_already_done_or_not_needed(tmp_path, forjia, monkeypatch):
    monkeypatch.delenv("FORJIA_CHROMIUM", raising=False)
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path / "browsers"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    chromium, lfs, gltf = ("bun x playwright install chromium", "git lfs install",
                           "bun add -d @gltf-transform/cli@4")
    flat, solid = (f"engine: {{name: threejs}}\ngame: {{dims: {d}}}\n" for d in ("2d", "3d"))
    assert {chromium, lfs, gltf} <= set(plan_of(tmp_path, monkeypatch, forjia, solid))
    assert gltf not in plan_of(tmp_path, monkeypatch, forjia, flat)
    (tmp_path / "gitconfig").write_text('[filter "lfs"]\n\tprocess = git-lfs filter-process\n')
    monkeypatch.setenv("FORJIA_CHROMIUM", "/any/chrome")
    assert not {chromium, lfs} & set(plan_of(tmp_path, monkeypatch, forjia, solid))


def test_a_chromium_of_another_playwright_is_found(tmp_path, monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", str(tmp_path))
    assert browser.downloaded_chromium() is None
    for build, name in (("chromium_headless_shell-1300/chrome-headless-shell-linux64",
                         "chrome-headless-shell"), ("chromium-900/chrome-linux", "chrome"),
                        ("chromium-1200/chrome-mac-arm64/Google Chrome for Testing.app/Contents/"
                         "MacOS", "Google Chrome for Testing"),
                        ("firefox-2000/firefox", "firefox")):
        (tmp_path / build).mkdir(parents=True)
        (tmp_path / build / name).write_text("", encoding="utf-8")
    assert Path(browser.downloaded_chromium()).name == "Google Chrome for Testing"


@pytest.mark.parametrize("engine", plan_module.TEMPLATE_ENGINES)
def test_a_binary_file_is_never_text_whatever_the_order_of_the_rules(tmp_path, engine):
    # `* text=auto` came after the engine's rules and gave *.gltf its text conversion back
    (tmp_path / ".gitattributes").write_text(repo_files.compose(
        repo_files.templates("gitattributes", engine)), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    engine_file = Path(data_path(f"env/gitattributes/{engine}.gitattributes"))
    binary = [line.split()[0].replace("*", "a") for line in
              engine_file.read_text(encoding="utf-8").splitlines() if " -text" in line]
    done = subprocess.run(["git", "check-attr", "text", *binary, "a.woff", "a.woff2", "a.js"],
                          cwd=tmp_path, capture_output=True, text=True, check=True)
    values = [line.rsplit(": ", 1)[1] for line in done.stdout.splitlines()]
    assert set(values[:-1]) == {"unset"} and values[-1] != "unset", done.stdout
