"""Tests for skills/level-design/scripts/check_level.py."""

import json
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills/level-design"
SCRIPT = SKILL / "scripts/check_level.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def spec(tmp_path, **changes):
    data = json.loads((DESIGN / "level-spec.json").read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "level.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_template_passes(tmp_path):
    code, out = run(spec(tmp_path), "--json")
    assert code == 0, out


def test_key_behind_its_own_door_and_one_way_trap(tmp_path):
    rooms = {
        "dock": {"exits": [{"to": "market"}, {"to": "pit"}]},
        "market": {"exits": [{"to": "lighthouse", "needs": "rope"},
                             {"to": "vault", "needs": "rope"}]},
        "vault": {"exits": [], "grants": "rope"},
        "pit": {"exits": []},
        "lighthouse": {"exits": []},
    }
    code, out = run(spec(tmp_path, rooms=rooms, beats=[], traversals=[]), "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "cannot be reached" in problems


def test_soft_lock_pacing_teaching_and_metrics(tmp_path):
    rooms = {
        "dock": {"exits": [{"to": "market"}, {"to": "pit"}]},
        "market": {"exits": [{"to": "lighthouse"}]},
        "pit": {"exits": []},
        "lighthouse": {"exits": []},
    }
    beats = [
        {"room": "dock", "type": "combat", "intensity": 0.8, "mechanic": "dash"},
        {"room": "market", "type": "combat", "intensity": 0.8},
        {"room": "market", "type": "combat", "intensity": 0.9},
        {"room": "lighthouse", "type": "climax", "intensity": 1.0},
    ]
    traversals = [{"room": "market", "kind": "gap", "size": 4.0, "required": True}]
    code, out = run(spec(tmp_path, rooms=rooms, beats=beats, traversals=traversals), "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "soft-lock" in problems and "'pit'" in problems
    assert "not a teach beat" in problems
    assert "3 high-intensity beats in a row" in problems
    assert "no rest beat right before the climax" in problems
    assert "'dash' is tested before it is taught" in problems
    assert "exceeds 0.7 x measured 4.2" in problems


def test_bad_input(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"start": "a", "goal": "b", "rooms": {"a": {}}}))
    assert run(path)[0] == 2


def bot_log(tmp_path, runs=10, fails=(), stuck=()):
    lines = []
    for i in range(runs):
        lines.append({"run": f"r{i}", "t": 0, "event": "run_start", "policy": "random"})
        lines += [{"run": f"r{i}", "t": 5, "event": "fail", "what": "fell", "room": room}
                  for room, every in fails if i % every == 0]
        lines += [{"run": f"r{i}", "t": 9, "event": "stuck", "where": room, "room": room}
                  for room, every in stuck if i % every == 0]
        lines.append({"run": f"r{i}", "t": 60, "event": "run_end", "result": "win"})
    path = tmp_path / "bot.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
    return path


def test_bot_log_finds_spikes_stuck_rooms_and_trivial_peaks(tmp_path):
    # dock is calm (0.1): a fail every run there is a spike; warehouse stuck in half the runs;
    # lighthouse is the 0.9 climax but nobody fails there
    log = bot_log(tmp_path, fails=[("dock", 1)], stuck=[("warehouse", 2)])
    code, out = run(spec(tmp_path), "--bot-log", log, "--json")
    result = json.loads(out)
    problems = "\n".join(result["data"]["problems"])
    assert code == 1
    assert "room 'dock' is planned calm" in problems
    assert "stuck in 'warehouse' in 5 of 10 runs" in problems
    assert any("'lighthouse' is a planned peak" in w for w in result["warnings"])
    assert result["data"]["play"]["fails_per_run"] == {"dock": 1.0}


def test_bot_log_that_matches_the_plan_passes(tmp_path):
    log = bot_log(tmp_path, fails=[("lighthouse", 2), ("cliff", 3)])
    code, out = run(spec(tmp_path), "--bot-log", log, "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["play"]["bot_runs"] == 10
    assert run(spec(tmp_path), "--bot-log", tmp_path / "missing.jsonl")[0] == 2


def test_genre_metrics_check_named_traversals(tmp_path):
    metrics = {"unit": "m", "measured": True, "jump_reach": 4.2, "jump_height": 1.3,
               "limits": {"dash": 6.0}}
    traversals = [{"room": "market", "kind": "dash", "size": 5.0, "required": True},
                  {"room": "cliff", "kind": "swim", "size": 3.0}]
    code, out = run(spec(tmp_path, metrics=metrics, traversals=traversals), "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "required dash of 5 in 'market' exceeds 0.7 x measured 6" in problems
    assert "no metric for kind 'swim'" in problems


def test_a_mechanic_may_be_developed_in_a_later_level(tmp_path):
    beats = [{"room": "dock", "type": "teach", "intensity": 0.2, "mechanic": "climb"}]
    first = spec(tmp_path, beats=beats)
    assert any("'climb' is taught" in w for w in json.loads(run(first, "--json")[1])["warnings"])
    (tmp_path / "later.json").write_text(json.dumps({"beats": [
        {"type": "twist", "mechanic": "climb"}]}), encoding="utf-8")
    code, out = run(first, "--levels", tmp_path, "--json")
    assert code == 0 and json.loads(out)["warnings"] == [], out
    assert run(first, "--levels", tmp_path / "none", "--json")[0] == 2
