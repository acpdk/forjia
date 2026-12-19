import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "open-world-streaming" / "scripts"
          / "stream_plan.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "streaming.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "s.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    data = report["data"]
    assert data["resident_cells"] == 25 and data["resident_mb"] == 1000
    assert data["row_cells"] == 5


def test_fast_vehicle_outruns_loading(tmp_path):
    code, report = run(plan(tmp_path, max_speed_mps=120, parallel_loads=1))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "lead time" in problems and "falls behind" in problems


def test_memory_over_budget(tmp_path):
    code, report = run(plan(tmp_path, loading_range_m=640))
    assert code == 1
    assert any("resident cells" in p for p in report["data"]["problems"])


def test_precision(tmp_path):
    code, report = run(plan(tmp_path, world_size_m=40000))
    assert code == 1
    assert any("float spacing" in p for p in report["data"]["problems"])
    assert run(plan(tmp_path, world_size_m=40000, precision="double"))[0] == 0
    code, report = run(plan(tmp_path, world_size_m=40000, precision="rebase",
                            rebase_distance_m=4000))
    assert code == 0
    code, report = run(plan(tmp_path, world_size_m=20000))
    assert code == 0 and "float spacing" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, cell_size_m=0))[0] == 2
    assert run(plan(tmp_path, precision="rebase"))[0] == 2
    assert run(plan(tmp_path, precision="half"))[0] == 2
