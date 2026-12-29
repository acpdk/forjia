"""Shared fixtures: an isolated home folder and a helper that runs the CLI in-process."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from forjia.cli import main
from forjia.env import tools

# their failed asserts show the values, as in a test file
pytest.register_assert_rewrite("flow_games", "forjia_games", "play_games", "threejs_games",
                               "gate_runs", "plan_runs", "story_reviews")

CODEX_CONFIG = 'model = "o3"\n\n[mcp_servers.other]\ncommand = "foo"\n'
GEMINI_SETTINGS = {"theme": "Dark", "mcpServers": {"other": {"command": "bar"}}}


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test gets its own HOME, FORJIA_HOME and working folder."""
    home = tmp_path / "home"
    home.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("APPDATA", str(home / "AppData" / "Roaming"))
    monkeypatch.delenv("FORJIA_HOME", raising=False)
    monkeypatch.delenv("FORJIA_SKILLS_DIR", raising=False)
    monkeypatch.chdir(work)
    tools.locate.cache_clear()
    return home


@pytest.fixture
def forjia(capsys: pytest.CaptureFixture):
    """Run `forjia ARGS...` and return (exit code, envelope dict)."""

    def run(*args: str) -> tuple[int, dict]:
        code = main([str(a) for a in args])
        out = capsys.readouterr().out
        return code, json.loads(out)

    return run


@pytest.fixture
def agents_home(isolated_home: Path, tmp_path: Path) -> tuple[Path, Path]:
    """Codex and Gemini CLI with settings of their own, and a source with two skills."""
    (isolated_home / ".codex").mkdir()
    (isolated_home / ".codex" / "config.toml").write_text(CODEX_CONFIG, encoding="utf-8")
    (isolated_home / ".gemini").mkdir()
    (isolated_home / ".gemini" / "settings.json").write_text(json.dumps(GEMINI_SETTINGS))
    source = tmp_path / "src-skills"
    write_skill(source, "alpha")
    write_skill(source, "beta")
    return isolated_home, source


def write_skill(root: Path, name: str, description: str | None = None, body: str = "") -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    description = description or (
        "Builds test things for the forjia test suite with enough words to look like a real "
        "description that a model would read when it chooses skills. It covers fixtures, "
        "temporary folders and assertions, and it answers when the user asks for testing "
        "help in plain words. Not for production code (use another skill).")
    text = f"---\nname: {name}\ndescription: {description}\n---\n# {name}\n\n{body}"
    (folder / "SKILL.md").write_text(text, encoding="utf-8")
    return folder


def run_script_with_limits(script: Path, args: list, capsys: pytest.CaptureFixture,
                           **limits) -> tuple[int, str]:
    """Run a skill script's main() in this process with module constants replaced.

    Size-limit tests set a small MAX_BYTES instead of writing files over 2 MB, which fail where
    the file size is capped (`ulimit -f`, small temporary disks).
    """
    if str(script.parent) not in sys.path:  # it imports modules of its own folder
        sys.path.append(str(script.parent))
    spec = importlib.util.spec_from_file_location(f"limited_{script.stem}", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name, value in limits.items():
        assert hasattr(module, name), f"{script.name} has no {name}"
        setattr(module, name, value)
    capsys.readouterr()
    code = module.main([str(a) for a in args])
    return code, capsys.readouterr().out
