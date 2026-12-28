"""Tests for skills/gamedev-start/scripts/recommend_engine.py."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/gamedev-start/scripts/recommend_engine.py"


LACKS = ("--needs", "saves")  # the default does not cover it: what orders the other engines shows


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_small_3d_on_weak_linux_picks_godot():
    code, report = run(*LACKS, "--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d",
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
                           "--scope", scope, "--targets", "windows", *LACKS)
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


STRONG = ("--os", "windows", "--ram-gb", "64", "--gpu", "yes")


def test_forjia_engine_is_the_default_for_a_finished_game():
    for system in ("windows", "macos", "linux"):
        for dims, scope, style in (("2d", "jam", "pixel-art"), ("3d", "indie", "realistic")):
            for deliverable in ("full-game", "demo", "tech-demo"):
                game = ("--os", system, "--dims", dims, "--scope", scope, "--style", style,
                        "--targets", "windows,linux,macos,steamdeck", "--deliverable", deliverable)
                for extra in ((), ("--knows", "unity", "--installed", "unity")):
                    report = run(*game, *extra)[1]
                    assert report["recommended"] == "forjia", (system, dims, deliverable, extra)
                    assert report["default_engine"] == {"engine": "forjia", "missing": []}
                assert report["ranking"][1]["engine"] == "unity"
                assert run(*game, "--prefer", "godot")[1]["recommended"] == "godot"


def test_what_the_default_lacks_is_said_and_another_engine_goes_first():
    game = ("--dims", "3d", "--scope", "indie", "--targets")
    cases = [((*game, target), target) for target in
             ("web", "android", "ios", "switch", "playstation", "xbox")]
    cases += [((*game, "windows", "--needs", need), word) for need, word in (
        ("saves", "save"), ("pathfinding", "navigation"), ("ragdolls", "joints"),
        ("streamed-world", "level"), ("server-netcode", "network"), ("rollback", "network"))]
    cases += [(("--dims", "3d", "--scope", scope, "--targets", "windows"), scope)
              for scope in ("aa", "aaa")]
    for args, word in cases:
        code, report = run(*STRONG, *args)
        assert code == 0 and report["recommended"] not in ("forjia", "threejs"), args
        assert word in " ".join(report["default_engine"]["missing"]), args
    # a misspelt need is refused instead of ignored, and the person may still want the default
    assert run(*STRONG, *game, "windows", "--needs", "save")[0] == 2
    named = run(*STRONG, *game, "windows", *LACKS, "--prefer", "forjia")[1]
    assert named["recommended"] == "forjia" and named["default_engine"]["missing"]
    assert run(*STRONG, *game, "switch", "--prefer", "forjia")[1]["recommended"] != "forjia"


def test_the_needs_the_default_lacks_are_technologies_of_the_plan():
    known = json.loads((SCRIPT.parents[2] / "game-orchestrator/assets/technology.json")
                       .read_text(encoding="utf-8"))["technologies"]
    spec = importlib.util.spec_from_file_location("recommend_engine", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.DEFAULT_LACKS) - {"saves"} <= set(known)


def test_threejs_is_recommended_only_for_a_prototype():
    for targets in ("web", "windows,linux,steamdeck", "web,android", "ios", ""):
        for dims, scope, style in (("3d", "jam", "low-poly"), ("2d", "indie", "pixel-art"),
                                   ("3d", "aaa", "realistic")):
            game = (*STRONG, "--dims", dims, "--scope", scope, "--targets", targets,
                    "--style", style)
            code, report = run(*game, "--installed", "godot,unity,unreal",
                               "--deliverable", "prototype")
            assert code == 0 and report["recommended"] == "threejs", (targets, dims, scope)
            for extra in ((), ("--deliverable", "demo"), ("--deliverable", "tech-demo")):
                code, report = run(*game, *extra)
                assert code == 0 and report["recommended"] in {"forjia", "godot", "unity", "unreal"}
                fits = [r["engine"] for r in report["ranking"] if not r["blockers"]]
                assert fits[-1] == "threejs", (targets, dims, scope, extra)


def test_a_named_engine_wins_for_any_deliverable():
    base = (*STRONG, "--dims", "3d", "--scope", "jam", "--targets", "windows")
    for engine in ("godot", "unity", "unreal", "o3de", "cryengine", "threejs"):
        for deliverable in ("full-game", "prototype"):
            report = run(*base, "--prefer", engine, "--deliverable", deliverable)[1]
            assert report["recommended"] == engine


def test_a_console_target_blocks_threejs_even_for_a_prototype():
    base = (*STRONG, "--dims", "3d", "--scope", "jam", "--targets", "windows,switch")
    for extra in ((), ("--prefer", "threejs"), ("--deliverable", "prototype")):
        report = run(*base, *extra)[1]
        three = next(r for r in report["ranking"] if r["engine"] == "threejs")
        assert three["blockers"] and report["recommended"] == "godot"


def test_the_engine_the_team_knows_wins_a_close_call():
    def pick(dims, targets, knows, *more):
        return run(*STRONG, "--dims", dims, "--scope", "indie", "--targets", targets,
                   "--knows", knows, *LACKS, *more)[1]["recommended"]
    assert pick("3d", "windows", "unity") == pick("2d", "android,ios", "unity") == "unity"
    assert pick("3d", "windows", "unreal") == "unreal"
    # never over a blocker, a much better fit, or the rule for finished games
    assert pick("3d", "web", "unreal") == pick("2d", "windows", "unreal") == "godot"
    assert pick("3d", "windows", "threejs") == "godot"
    weak = run("--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d", "--scope",
               "indie", "--targets", "linux", "--knows", "unreal", *LACKS)[1]
    assert weak["recommended"] == "godot"


def test_preferred_engine_wins_when_possible():
    _code, report = run("--os", "linux", "--ram-gb", "32", "--gpu", "yes", "--dims", "2d",
                       "--scope", "indie", "--prefer", "unity")
    assert report["recommended"] == "unity"


def test_bad_input_exit_2():
    result = subprocess.run([sys.executable, str(SCRIPT), "--dims", "3d", "--scope", "jam"],
                            capture_output=True, text=True)
    assert result.returncode == 2


def test_an_unknown_engine_in_knows_exits_2():
    result = subprocess.run([sys.executable, str(SCRIPT), "--os", "linux", "--dims", "3d",
                             "--scope", "jam", "--knows", "frostbite"],
                            capture_output=True, text=True)
    assert result.returncode == 2 and "frostbite" in result.stderr


def test_realistic_style_leans_to_unreal_at_aa_on_strong_windows():
    code, report = run("--os", "windows", "--ram-gb", "32", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aa", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert report["recommended"] == "unreal"


def test_realistic_style_never_overrides_weak_hardware():
    code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert report["recommended"] != "unreal"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("realistic look kept" in reason for reason in unreal["reasons"])
    assert not any("stylised" in reason for r in report["ranking"] for reason in r["reasons"])


def test_aaa_3d_on_weak_host_falls_back_to_godot():
    for style in ([], ["--style", "realistic"]):
        code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                           "--scope", "aaa", "--targets", "windows", *style)
        assert code == 0
        assert report["recommended"] == "godot"


def test_realistic_style_at_indie_keeps_godot():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows", "--style", "realistic", *LACKS)
    assert code == 0
    assert report["recommended"] == "godot"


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
    assert code == 0 and report["recommended"] != "unreal"
