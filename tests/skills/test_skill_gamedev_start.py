"""Tests for skills/gamedev-start/scripts/recommend_engine.py."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/gamedev-start/scripts/recommend_engine.py"




def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def alternative(report):
    """The first engine to offer to a person who does not want the default."""
    return next(r["engine"] for r in report["ranking"]
                if r["engine"] != "forjia" and not r["blockers"])


def test_small_3d_on_weak_linux_picks_godot():
    code, report = run("--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows,linux")
    assert code == 0
    assert alternative(report) == "godot"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("deprioritised" in reason for reason in unreal["reasons"])


def test_aaa_3d_on_strong_windows_picks_unreal():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows,playstation")
    assert code == 0
    assert alternative(report) == "unreal"


def test_aa_and_indie_3d_on_strong_windows_pick_godot():
    for scope in ("indie", "aa"):
        code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                           "--scope", scope, "--targets", "windows")
        assert code == 0
        assert alternative(report) == "godot", scope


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
    assert alternative(report) in {"godot", "unity"}


STRONG = ("--os", "windows", "--ram-gb", "64", "--gpu", "yes")


def test_forjia_engine_is_the_default_for_everything():
    for system in ("windows", "macos", "linux"):
        for dims, scope, style in (("2d", "jam", "pixel-art"), ("3d", "indie", "low-poly"),
                                   ("3d", "aaa", "realistic")):
            for deliverable in ("full-game", "demo", "tech-demo", "prototype"):
                game = ("--os", system, "--dims", dims, "--scope", scope, "--style", style,
                        "--targets", "windows,linux,macos,steamdeck", "--deliverable", deliverable)
                report = run(*game, "--knows", "unity", "--installed", "unity,unreal")[1]
                assert report["recommended"] == "forjia", (system, dims, deliverable)
                assert report["ask_person"] is None
                assert run(*game, "--prefer", "godot")[1]["recommended"] == "godot"


def test_what_the_default_lacks_is_said_and_it_stays():
    game = (*STRONG, "--dims", "3d", "--targets", "windows", "--scope")
    for need, word in (("saves", "progress"), ("pathfinding", "navigation"),
                       ("ragdolls", "joints"), ("streamed-world", "level"),
                       ("server-netcode", "find other players"), ("rollback", "keep the server")):
        report = run(*game, "indie", "--needs", need)[1]
        assert report["recommended"] == "forjia"
        assert word in " ".join(report["default_engine"]["missing"]), need
    assert "aaa size" in str(run(*game, "aaa")[1]["default_engine"]["missing"])
    assert run(*game, "indie")[1]["default_engine"]["missing"] == []
    # a misspelt need is refused instead of ignored
    assert run(*game, "indie", "--needs", "save")[0] == 2


def test_the_person_chooses_when_the_default_cannot_reach_a_platform():
    game = (*STRONG, "--dims", "3d", "--scope", "indie", "--targets")
    for target in ("android", "ios", "switch", "playstation", "xbox"):
        for extra in ((), ("--prefer", "forjia"), ("--deliverable", "prototype")):
            code, report = run(*game, f"windows,{target}", *extra)
            asked = report["ask_person"]
            assert code == 0 and report["recommended"] is None, (target, extra)
            assert asked["cannot_reach"] == [target]
            default, other = asked["options"]
            assert default == {"engine": "forjia", "targets": ["windows"]}
            assert other["engine"] != "forjia" and target in other["targets"]
        assert run(*game, target)[1]["ask_person"]["options"][0]["targets"]
    assert run(*game, "ios", "--prefer", "godot")[1]["recommended"] == "godot"


def test_a_web_game_stays_in_the_default_and_its_limits_are_said():
    game = (*STRONG, "--dims", "3d", "--scope", "indie", "--targets")
    for targets in ("web", "windows,web"):
        report = run(*game, targets)[1]
        assert report["recommended"] == "forjia" and report["ask_person"] is None
        assert "WebGPU" in " ".join(report["default_engine"]["missing"])


def test_the_needs_the_default_lacks_are_technologies_of_the_plan():
    known = json.loads((SCRIPT.parents[2] / "game-orchestrator/assets/technology.json")
                       .read_text(encoding="utf-8"))["technologies"]
    spec = importlib.util.spec_from_file_location("recommend_engine", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module.DEFAULT_LACKS) - {"saves"} <= set(known)


def test_threejs_is_the_first_alternative_only_for_a_prototype():
    for targets in ("web", "windows,linux,steamdeck", "web,android", "ios", ""):
        for dims, scope in (("3d", "jam"), ("2d", "indie"), ("3d", "aaa")):
            game = (*STRONG, "--dims", dims, "--scope", scope, "--targets", targets)
            assert alternative(run(*game, "--deliverable", "prototype")[1]) == "threejs"
            for extra in ((), ("--deliverable", "demo"), ("--deliverable", "tech-demo")):
                fits = [r["engine"] for r in run(*game, *extra)[1]["ranking"] if not r["blockers"]]
                assert fits[-1] == "threejs", (targets, dims, scope, extra)


def test_a_named_engine_wins_for_any_deliverable():
    base = (*STRONG, "--dims", "3d", "--scope", "jam", "--targets", "windows")
    for engine in ("godot", "unity", "unreal", "o3de", "cryengine", "threejs"):
        for deliverable in ("full-game", "prototype"):
            report = run(*base, "--prefer", engine, "--deliverable", deliverable)[1]
            assert report["recommended"] == engine


def test_the_engine_the_team_knows_is_the_first_alternative():
    def pick(dims, targets, knows, *more):
        return alternative(run(*STRONG, "--dims", dims, "--scope", "indie", "--targets", targets,
                               "--knows", knows, *more)[1])
    assert pick("3d", "windows", "unity") == pick("2d", "android,ios", "unity") == "unity"
    assert pick("3d", "windows", "unreal") == "unreal"
    # never over a blocker, a much better fit, or the rule for finished games
    assert pick("3d", "web", "unreal") == pick("2d", "windows", "unreal") == "godot"
    assert pick("3d", "windows", "threejs") == "godot"
    weak = run("--os", "linux", "--ram-gb", "8", "--gpu", "no", "--dims", "3d", "--scope",
               "indie", "--targets", "linux", "--knows", "unreal")[1]
    assert alternative(weak) == "godot"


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
    assert alternative(report) == "unreal"


def test_realistic_style_never_overrides_weak_hardware():
    code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                       "--scope", "aaa", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert alternative(report) != "unreal"
    unreal = next(r for r in report["ranking"] if r["engine"] == "unreal")
    assert any("realistic look kept" in reason for reason in unreal["reasons"])
    assert not any("stylised" in reason for r in report["ranking"] for reason in r["reasons"])


def test_aaa_3d_on_weak_host_falls_back_to_godot():
    for style in ([], ["--style", "realistic"]):
        code, report = run("--os", "windows", "--ram-gb", "16", "--gpu", "no", "--dims", "3d",
                           "--scope", "aaa", "--targets", "windows", *style)
        assert code == 0
        assert alternative(report) == "godot"


def test_realistic_style_at_indie_keeps_godot():
    code, report = run("--os", "windows", "--ram-gb", "64", "--gpu", "yes", "--dims", "3d",
                       "--scope", "indie", "--targets", "windows", "--style", "realistic")
    assert code == 0
    assert alternative(report) == "godot"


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
    assert code == 0 and alternative(report) != "unreal"
