import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "crowd-simulation" / "scripts"
          / "crowd_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "crowd.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "crowd.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["level_of_service"] == "B"
    assert report["data"]["agents_updated_per_tick"] == 380


def test_packed_crowd_fails(tmp_path):
    code, report = run(plan(tmp_path, area_m2=150))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "cannot fit" in problems and "crush" in problems


def test_brute_force_over_budget(tmp_path):
    code, report = run(plan(tmp_path, query="brute", agents=3000, area_m2=20000))
    assert code == 1
    assert any("neighbour queries" in p for p in report["data"]["problems"])
    assert any("brute-force" in w for w in report["warnings"])


def test_lod_shares_must_add_up(tmp_path):
    code, report = run(plan(tmp_path, lod=[{"share": 0.5, "update_every": 1}]))
    assert code == 1
    assert "lod shares" in report["data"]["problems"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, agents=0))[0] == 2
    assert run(plan(tmp_path, query="octree"))[0] == 2
    assert run(plan(tmp_path, lod=[{"share": 1}]))[0] == 2
