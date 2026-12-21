"""Tests for skills/build-and-ship/scripts/ship_check.py."""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from delivery_project import make_project

SCRIPT = Path(__file__).resolve().parents[2] / "skills/build-and-ship/scripts/ship_check.py"


@pytest.fixture(scope="module")
def game(tmp_path_factory):
    """A finished game that passes the delivery gate; each build ships its CREDITS.md."""
    return make_project(tmp_path_factory.mktemp("game"))


def run(*args, project=None):
    extra = ["--project", project] if project else []
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), *map(str, extra),
                             "--json"], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def credits(build: Path) -> None:
    (build / "CREDITS.md").write_text("Music: Lantern Keeper OST, CC0.\n", encoding="utf-8")


def test_clean_windows_build_with_manifest(tmp_path, game):
    build = tmp_path / "windows"
    build.mkdir()
    (build / "Game.exe").write_bytes(b"MZ" + bytes(100))
    (build / "Game.pck").write_bytes(bytes(1000))
    credits(build)
    manifest = tmp_path / "manifest.json"
    code, report = run(build, "--platform", "windows", "--budget-mb", "1",
                       "--manifest", manifest, project=game)
    assert code == 0, report
    assert report["delivery_gate"] is True
    data = json.loads(manifest.read_text())
    assert {f["path"] for f in data["files"]} == {"CREDITS.md", "Game.exe", "Game.pck"}
    assert len(data["files"][0]["sha256"]) == 64


def test_forbidden_files_and_missing_launcher(tmp_path):
    build = tmp_path / "linux"
    (build / ".git").mkdir(parents=True)
    (build / ".git" / "HEAD").write_text("ref")
    (build / "hero.blend").write_bytes(b"x")
    (build / ".env").write_text("TOKEN=1")
    (build / "game.pdb").write_bytes(b"x")
    code, report = run(build, "--platform", "linux")
    text = "\n".join(report["problems"])
    assert code == 1
    assert "no Linux executable" in text
    assert "editor or VCS data" in text and "source art" in text and "secret" in text
    assert any("debug symbols" in w for w in report["warnings"])


def test_web_build_and_budget(tmp_path, game):
    build = tmp_path / "web"
    build.mkdir()
    (build / "index.html").write_text("<html></html>")
    (build / "index.wasm").write_bytes(bytes(2 * 1024 * 1024))
    credits(build)
    code, report = run(build, "--platform", "web", "--budget-mb", "1", project=game)
    assert code == 1
    assert report["problems"] == ["build is 2.0 MB, budget 1 MB"]


def test_missing_build(tmp_path):
    assert run(tmp_path / "none", "--platform", "web")[0] == 2


def test_web_itch_limits_warn(tmp_path, game):
    build = tmp_path / "web"
    build.mkdir()
    (build / "index.html").write_text("<html></html>")
    (build / "index.js").write_text("x")
    credits(build)
    for i in range(1001):
        (build / f"a{i}.bin").write_bytes(b"x")
    code, report = run(build, "--platform", "web", project=game)
    assert code == 0
    assert any("itch.io HTML5 allows 1000" in w for w in report["warnings"])


def test_no_build_ships_past_the_delivery_gate(tmp_path, game):
    """A web zip for itch.io from a game with no feature-qa coverage, no music and no CREDITS
    fails, and so does a build from a finished game that leaves CREDITS out."""
    bare = tmp_path / "stack"
    (bare / "build").mkdir(parents=True)
    (bare / "game.yaml").write_text("name: stack\n", encoding="utf-8")
    upload = bare / "build" / "stack-web.zip"
    with zipfile.ZipFile(upload, "w") as archive:
        archive.writestr("index.html", "<html></html>")
        archive.writestr("game.js", "x")
    code, report = run(upload, "--platform", "web")
    assert code == 1 and report["delivery_gate"] is False
    text = "\n".join(report["problems"])
    assert "coverage" in text or "test-plan.json is missing" in text
    assert "audio-map.json is missing" in text and "no CREDITS file" in text
    code, report = run(tmp_path / "elsewhere.zip", "--platform", "web")
    assert code == 2
    shipped = tmp_path / "game-web.zip"
    with zipfile.ZipFile(shipped, "w") as archive:
        archive.writestr("index.html", "<html></html>")
        archive.writestr("game.js", "x")
    code, report = run(shipped, "--platform", "web", project=game)
    assert code == 1 and any("has no CREDITS file" in p for p in report["problems"])
    with zipfile.ZipFile(shipped, "a") as archive:
        archive.writestr("CREDITS.md", "Music: Lantern Keeper OST, CC0.\n")
    code, report = run(shipped, "--platform", "web", project=game)
    assert report["delivery_gate"] is True, report
    assert not any(p.startswith("delivery gate") for p in report["problems"])


def test_a_build_outside_any_game_is_refused(tmp_path):
    build = tmp_path / "windows"
    build.mkdir()
    (build / "Game.exe").write_bytes(b"MZ")
    code, report = run(build, "--platform", "windows")
    assert code == 1 and any("no game.yaml above the build" in p for p in report["problems"])
