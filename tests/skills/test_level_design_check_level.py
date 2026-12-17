"""Tests for skills/level-design/scripts/check_level.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/level-design"
SCRIPT = SKILL / "scripts/check_level.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def spec(tmp_path, **changes):
    data = json.loads((SKILL / "assets/level-spec.json").read_text(encoding="utf-8"))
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
