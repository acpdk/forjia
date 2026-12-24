import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "destruction" / "scripts"
          / "destruction_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "destruction.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def table(tmp_path, items=None, **budget):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["budget"].update(budget)
    if items is not None:
        data["destructibles"] = items
    path = tmp_path / "d.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["worst_bodies"] == 72 + 90 + 40
    assert report["data"]["largest"][0]["id"] == "gameplay-piece"
    assert any("gameplay-piece" in w for w in report["warnings"])


def test_over_budget_fails(tmp_path):
    code, report = run(table(tmp_path, max_active_bodies=100, physics_ms=1.0))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "active bodies" in problems and "physics" in problems


def test_no_lifetime_fails(tmp_path):
    items = [{"id": "vase", "chunks": 70, "tris_per_chunk": 20, "max_simultaneous": 1,
              "debris_lifetime_s": 0}]
    code, report = run(table(tmp_path, items))
    assert code == 1
    assert "piles up" in report["data"]["problems"][0]
    assert any("cluster" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(table(tmp_path, []))[0] == 2
    assert run(table(tmp_path, [{"id": "x", "chunks": -1, "tris_per_chunk": 1,
                                 "max_simultaneous": 1, "debris_lifetime_s": 1}]))[0] == 2
