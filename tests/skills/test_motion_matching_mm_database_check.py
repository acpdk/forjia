import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "motion-matching" / "scripts"
          / "mm_database_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "motion-matching.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "mm.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["poses"] == 43200
    assert report["data"]["floats_per_pose"] == 30


def test_missing_tag_and_root_motion_fail(tmp_path):
    clips = [{"name": "walk", "duration_s": 30, "tags": ["walk"], "root_motion": False}]
    code, report = run(plan(tmp_path, clips=clips))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "no clip covers" in problems and "root motion" in problems


def test_slow_search_fails(tmp_path):
    code, report = run(plan(tmp_path, ns_per_float=2))
    assert code == 1
    assert "KD-tree" in report["data"]["problems"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, clips=[]))[0] == 2
    assert run(plan(tmp_path, features={"bones": 2.5, "trajectory_points": 3}))[0] == 2
