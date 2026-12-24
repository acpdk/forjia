"""Tests for skills/economy-and-balancing/scripts/simulate_economy.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/economy-and-balancing"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts/simulate_economy.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_template_passes_and_slow_player_is_late():
    path = FIXTURES / "economy.json"
    code, out = run(path, "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["bought_at_hour"]["iron sword"] == 2
    code, out = run(path, "--earn-scale", "0.5", "--json")
    assert code == 1
    assert "too late" in "\n".join(json.loads(out)["data"]["problems"])


def test_inflation_and_negative_mandatory_sink(tmp_path):
    spec = {
        "hours": 9,
        "sources": [{"name": "drops", "currency": "gold", "per_hour": 100,
                     "growth_per_hour": 0.3}],
        "sinks": [{"name": "rent", "currency": "gold", "per_hour": 150, "until_hour": 1,
                   "mandatory": True}],
        "items": [{"name": "hat", "currency": "gold", "price": 50, "target_hour": 2}],
    }
    path = tmp_path / "economy.json"
    path.write_text(json.dumps(spec))
    code, out = run(path, "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "mandatory sink 'rent'" in problems
    assert "currency piles up" in problems
    assert "nothing left worth buying" in problems


def test_bad_input(tmp_path):
    path = tmp_path / "economy.json"
    path.write_text(json.dumps({"sources": []}))
    assert run(path)[0] == 2
