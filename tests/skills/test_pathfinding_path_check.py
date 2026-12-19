import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "pathfinding" / "scripts"
          / "path_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "level.txt"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def level(tmp_path, text):
    path = tmp_path / "level.txt"
    path.write_text(text, encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert len(report["data"]["pairs"]) == 2
    assert report["data"]["flow_reachable"] == report["data"]["floor_cells"]


def test_optimal_costs_on_open_grid(tmp_path):
    code, report = run(level(tmp_path, "S...G\n"))
    assert code == 0
    assert report["data"]["pairs"][0]["cost"] == 4
    code, report = run(level(tmp_path, "S..\n...\n..G\n"))
    assert report["data"]["pairs"][0]["cost"] == 2.83
    assert run(level(tmp_path, "S..\n...\n..G\n"), "--four")[1]["data"]["pairs"][0]["cost"] == 4


def test_no_corner_cutting_and_unreachable(tmp_path):
    code, report = run(level(tmp_path, "S#\n#G\n"))
    assert code == 1
    assert "cannot reach" in report["data"]["problems"][0]


def test_island_warns_and_budget_fails(tmp_path):
    code, report = run(level(tmp_path, "S...G#.\n"), "--max-expanded", "2")
    assert code == 1
    assert "expands" in report["data"]["problems"][0]
    assert "cannot reach any goal" in report["warnings"][0]


def test_roads_are_preferred(tmp_path):
    text = "S.....G\n=======\n"
    code, report = run(level(tmp_path, text))
    assert code == 0
    assert report["data"]["pairs"][0]["cost"] < 6


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.txt")[0] == 2
    assert run(level(tmp_path, "S..X\n"))[0] == 2
    assert run(level(tmp_path, "....\n"))[0] == 2
