"""Tests for skills/build-and-ship/scripts/ship_check.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/build-and-ship/scripts/ship_check.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_clean_windows_build_with_manifest(tmp_path):
    build = tmp_path / "windows"
    build.mkdir()
    (build / "Game.exe").write_bytes(b"MZ" + bytes(100))
    (build / "Game.pck").write_bytes(bytes(1000))
    manifest = tmp_path / "manifest.json"
    code, report = run(build, "--platform", "windows", "--budget-mb", "1",
                       "--manifest", manifest)
    assert code == 0, report
    data = json.loads(manifest.read_text())
    assert {f["path"] for f in data["files"]} == {"Game.exe", "Game.pck"}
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


def test_web_build_and_budget(tmp_path):
    build = tmp_path / "web"
    build.mkdir()
    (build / "index.html").write_text("<html></html>")
    (build / "index.wasm").write_bytes(bytes(2 * 1024 * 1024))
    code, report = run(build, "--platform", "web", "--budget-mb", "1")
    assert code == 1
    assert report["problems"] == ["build is 2.0 MB, budget 1 MB"]


def test_missing_build(tmp_path):
    assert run(tmp_path / "none", "--platform", "web")[0] == 2


def test_web_itch_limits_warn(tmp_path):
    build = tmp_path / "web"
    build.mkdir()
    (build / "index.html").write_text("<html></html>")
    (build / "index.js").write_text("x")
    for i in range(1001):
        (build / f"a{i}.bin").write_bytes(b"x")
    code, report = run(build, "--platform", "web")
    assert code == 0
    assert any("itch.io HTML5 allows 1000" in w for w in report["warnings"])
