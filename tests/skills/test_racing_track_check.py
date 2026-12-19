import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "racing" / "scripts"
          / "track_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "track.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def track(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "track.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert 1800 < report["data"]["length_m"] < 2000
    assert report["data"]["slowest_corner_kmh"] < 100


def test_tight_corner_and_narrow_fail(tmp_path):
    code, report = run(track(tmp_path, min_turn_radius_m=80, width_m=8))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "tighter" in problems and "under 10" in problems


def test_crossing_and_checkpoints(tmp_path):
    figure_eight = [[0, 0], [100, 100], [200, 0], [100, -100], [0, 0.5], [-100, 100],
                    [-200, 0], [-100, -100]]
    code, report = run(track(tmp_path, points=figure_eight, width_m=12, min_turn_radius_m=5,
                             checkpoints=[0, 4]))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "cross" in problems and "quarter" in problems
    code, report = run(track(tmp_path, checkpoints=[6, 0, 12]))
    assert "increasing" in " ".join(report["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(track(tmp_path, points=[[0, 0], [1, 1]]))[0] == 2
    assert run(track(tmp_path, width_m=[12, 12]))[0] == 2
    assert run(track(tmp_path, checkpoints=[99]))[0] == 2
