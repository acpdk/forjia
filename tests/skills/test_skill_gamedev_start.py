"""Tests for skills/gamedev-start/scripts/recommend_engine.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/gamedev-start/scripts/recommend_engine.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_small_3d_on_weak_linux_picks_godot():
    code, report = run("--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows,linux")
    assert code == 0
    assert report["recommended"] == "godot"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("deprioritised" in reason for reason in unreal["reasons"])


def test_aaa_3d_on_strong_windows_picks_unreal():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows,playstation")
    assert code == 0
    assert report["recommended"] == "unreal"


def test_aa_and_indie_3d_on_strong_windows_pick_godot():
    for scope in ("indie", "aa"):
        code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                           "--scope", scope, "--targets", "windows")
        assert code == 0
        assert report["recommended"] == "godot", scope


def test_cryengine_blocked_on_mac_even_when_preferred():
    _code, report = run("--os", "macos", "--dims", "3d", "--scope", "aa", "--prefer", "cryengine")
    cry = next(r for r in report["ranking"] if r["engine"] == "cryengine")
    assert cry["blockers"]
    assert report["recommended"] != "cryengine"


def test_web_target_blocks_unreal_and_env_file(tmp_path):
    env = {"ok": True, "data": {"host": {"os": "windows", "ram_gb": 32, "gpus": [{"name": "x"}]}}}
    path = tmp_path / "env.json"
    path.write_text(json.dumps(env))
    _code, report = run("--env", path, "--dims", "3d", "--scope", "aa", "--targets",
                        "web,windows")
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert unreal["blockers"]
    assert report["recommended"] in {"godot", "unity"}


def test_browser_only_game_picks_threejs():
    for dims, scope in (("3d", "jam"), ("2d", "indie"), ("3d", "aaa")):
        code, report = run("--os", "linux", "--ram-gb", "16", "--gpu", "yes", "--dims", dims,
                           "--scope", scope, "--targets", "web")
        assert code == 0
        assert report["recommended"] == "threejs", (dims, scope)


def test_threejs_blocked_unless_web_is_the_only_target():
    for targets in ("web,android", "windows", "steamdeck", ""):
        _code, report = run("--os", "windows", "--dims", "3d", "--scope", "jam", "--targets",
                            targets, "--prefer", "threejs")
        three = next(r for r in report["ranking"] if r["engine"] == "threejs")
        assert three["blockers"], targets
        assert report["recommended"] != "threejs"


def test_preferred_engine_wins_when_possible():
    _code, report = run("--os", "linux", "--ram-gb", "32", "--gpu", "yes", "--dims", "2d",
                       "--scope", "indie", "--prefer", "unity")
    assert report["recommended"] == "unity"


def test_bad_input_exit_2():
    result = subprocess.run([sys.executable, str(SCRIPT), "--dims", "3d", "--scope", "jam"],
                            capture_output=True, text=True)
    assert result.returncode == 2
