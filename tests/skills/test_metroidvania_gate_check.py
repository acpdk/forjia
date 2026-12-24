import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "metroidvania" / "scripts"
          / "gate_check.py")
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "world-graph.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def graph(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "g.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes_in_order():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["ability_order"] == [["double-jump"], ["dash"], ["bomb"]]
    assert report["data"]["rooms_reached"] == 9


def test_one_way_drop_without_return_softlocks(tmp_path):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["connections"][3]["requires"] = ["dash"]
    code, report = run(graph(tmp_path, connections=data["connections"]))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "softlock: from pit" in problems


def test_unreachable_room_and_pickup(tmp_path):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["connections"][6]["requires"] = ["bomb"]
    code, report = run(graph(tmp_path, connections=data["connections"]))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "room garden is never reached" in problems
    assert "end room throne" in problems


def test_save_distance_warning():
    code, report = run(SAMPLE, "--max-save-distance", "1")
    assert code == 0
    assert "from a save" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(graph(tmp_path, start="nowhere"))[0] == 2
    assert run(graph(tmp_path, pickups={"attic": "key"}))[0] == 2
