"""Tests for skills/gamedev-start/scripts/recommend_engine.py."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/gamedev-start/scripts/recommend_engine.py"


def after_default(report):
    """The first engine that fits once three.js, the default, is set aside."""
    return next(r["engine"] for r in report["ranking"]
                if r["engine"] != "threejs" and not r["blockers"])


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_small_3d_on_weak_linux_picks_godot():
    code, report = run("--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows,linux")
    assert code == 0
    assert after_default(report) == "godot"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("deprioritised" in reason for reason in unreal["reasons"])


def test_aaa_3d_on_strong_windows_picks_unreal():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows,playstation")
    assert code == 0
    assert after_default(report) == "unreal"


def test_aa_and_indie_3d_on_strong_windows_pick_godot():
    for scope in ("indie", "aa"):
        code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                           "--scope", scope, "--targets", "windows")
        assert code == 0
        assert after_default(report) == "godot", scope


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
    assert after_default(report) in {"godot", "unity"}


def test_threejs_is_the_default_for_every_game():
    for targets in ("web", "windows,linux,steamdeck", "web,android", "ios", ""):
        for dims, scope, style in (("3d", "jam", "low-poly"), ("2d", "indie", "pixel-art"),
                                   ("3d", "aaa", "realistic")):
            code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims",
                               dims, "--scope", scope, "--targets", targets, "--style", style,
                               "--installed", "godot,unity,unreal")
            assert code == 0
            assert report["recommended"] == "threejs", (targets, dims, scope)


def test_only_a_console_or_the_person_replaces_threejs():
    base = ("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d", "--scope", "jam")
    for engine in ("godot", "unity", "unreal", "o3de", "cryengine"):
        report = run(*base, "--targets", "windows", "--prefer", engine)[1]
        assert report["recommended"] == engine
    for extra in ((), ("--prefer", "threejs")):
        report = run(*base, "--targets", "windows,switch", *extra)[1]
        three = next(r for r in report["ranking"] if r["engine"] == "threejs")
        assert three["blockers"] and report["recommended"] == "godot"


def test_preferred_engine_wins_when_possible():
    _code, report = run("--os", "linux", "--ram-gb", "32", "--gpu", "yes", "--dims", "2d",
                       "--scope", "indie", "--prefer", "unity")
    assert report["recommended"] == "unity"


def test_bad_input_exit_2():
    result = subprocess.run([sys.executable, str(SCRIPT), "--dims", "3d", "--scope", "jam"],
                            capture_output=True, text=True)
    assert result.returncode == 2


def test_realistic_style_leans_to_unreal_at_aa_on_strong_windows():
    code, report = run("--os", "windows", "--ram-gb", "32", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aa", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert after_default(report) == "unreal"


def test_realistic_style_never_overrides_weak_hardware():
    code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert after_default(report) != "unreal"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("realistic look kept" in reason for reason in unreal["reasons"])
    assert not any("stylised" in reason for r in report["ranking"] for reason in r["reasons"])


def test_aaa_3d_on_weak_host_falls_back_to_godot():
    for style in ([], ["--style", "realistic"]):
        code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                           "--scope", "aaa", "--targets", "windows", *style)
        assert code == 0
        assert after_default(report) == "godot"


def test_realistic_style_at_indie_keeps_godot():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert after_default(report) == "godot"


def test_a_style_never_takes_points_from_an_engine():
    base = ("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--scope", "aaa")
    for dims, target, style in (("2d", "windows", "pixel-art"), ("3d", "web", "realistic"),
                                ("3d", "windows", "toon"), ("3d", "windows", "realistic")):
        args = (*base, "--dims", dims, "--targets", target)
        score = {r["engine"]: r["score"] for r in run(*args)[1]["ranking"]}
        styled = {r["engine"]: r["score"] for r in run(*args, "--style", style)[1]["ranking"]}
        assert all(styled[engine] >= score[engine] for engine in score), (style, target)


def test_a_named_engine_wins_with_a_realistic_look():
    for engine in ("godot", "unity"):
        _, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                        "--scope", "aaa", "--targets", "windows", "--style", "realistic",
                        "--prefer", engine)
        assert report["recommended"] == engine


def test_style_list_matches_the_profiles():
    profiles = json.loads((SCRIPT.parents[2] / "art-style-profiles/assets/profiles.json")
                          .read_text(encoding="utf-8"))["families"]
    spec = importlib.util.spec_from_file_location("recommend_engine", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.STYLES) == set(profiles)


def test_new_style_families_reach_the_engine_choice():
    code, report = run("--os", "windows", "--ram-gb", "32", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aa", "--targets", "windows", "--style", "stylized-realism")
    unreal = next(e for e in report["ranking"] if e["engine"] == "unreal")
    assert code == 0 and any("stylised realism" in r for r in unreal["reasons"])
    code, report = run("--os", "windows", "--ram-gb", "32", "--gpu", "yes", "--dims", "2d",
                       "--scope", "indie", "--targets", "windows", "--style", "retro-console")
    assert code == 0 and after_default(report) != "unreal"
