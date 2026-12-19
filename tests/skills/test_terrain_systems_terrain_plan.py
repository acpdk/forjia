import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "terrain-systems" / "scripts"
          / "terrain_plan.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "terrain.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "terrain.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["metres_per_vertex"] == 1.0
    assert report["data"]["height_step_cm"] < 1


def test_unity_resolution_and_terracing(tmp_path):
    code, report = run(plan(tmp_path, engine="unity", heightmap_px=4096, bits=8))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "2^n + 1" in problems and "terracing" in problems
    assert run(plan(tmp_path, engine="unity", heightmap_px=4097))[0] == 0


def test_memory_and_warnings(tmp_path):
    code, report = run(plan(tmp_path, heightmap_px=4000, memory_budget_mb=50,
                            layers_per_component=6, size_m=20000))
    assert code == 1
    assert any("MB" in p for p in report["data"]["problems"])
    text = " ".join(report["warnings"])
    assert "recommended" in text and "layers per component" in text and "16 km" in text


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, engine="cryengine"))[0] == 2
    assert run(plan(tmp_path, bits=12))[0] == 2
