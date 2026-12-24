import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "strategy-rts" / "scripts"
          / "counter_check.py")
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "units.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def roster(tmp_path, data):
    path = tmp_path / "units.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_triangle_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    matrix = report["data"]["matrix"]
    assert "worker" not in matrix
    assert matrix["spearman"]["cavalry"] > 3
    assert matrix["archer"]["spearman"] >= 1.5
    assert matrix["cavalry"]["archer"] > 3


def test_dominant_unit_fails(tmp_path):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["units"].append({"id": "knight", "cost": 60, "hp": 400, "dps": 20, "tags": ["armour"]})
    code, report = run(roster(tmp_path, data))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "knight wins against every unit" in problems
    assert "knight has no counter" in problems


def test_useless_unit_warns(tmp_path):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["units"].append({"id": "peasant", "cost": 200, "hp": 50, "dps": 2, "tags": ["light"]})
    _, report = run(roster(tmp_path, data))
    assert any("peasant loses to every unit" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(roster(tmp_path, {"units": [{"id": "a", "cost": 1, "hp": 1, "dps": 1}]}))[0] == 2
    assert run(roster(tmp_path, {"units": [{"id": "a", "cost": 0, "hp": 1, "dps": 1}]}))[0] == 2
    assert run(SAMPLE, "--hard", "0.5")[0] == 2
