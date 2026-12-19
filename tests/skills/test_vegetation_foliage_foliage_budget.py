import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "vegetation-foliage" / "scripts"
          / "foliage_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "foliage.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def table(tmp_path, layers):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["layers"] = layers
    path = tmp_path / "f.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes_on_both_devices():
    code, report = run(SAMPLE, "--device", "pc")
    assert code == 0, report
    assert report["data"]["layers"][0]["instances"] == 28274
    code, report = run(SAMPLE, "--device", "mobile")
    assert code == 0, report
    assert report["data"]["instances"] < 15000


def test_dense_grass_over_budget(tmp_path):
    layers = [{"name": "grass", "density_per_m2": 40, "max_distance_m": 100, "shadows": True,
               "lods": [{"until_m": 100, "tris": 30}]}]
    code, report = run(table(tmp_path, layers))
    assert code == 1
    assert any("instances exceed" in p for p in report["data"]["problems"])
    assert "shadows" in report["warnings"][0]


def test_bad_lod_rings(tmp_path):
    layers = [{"name": "bush", "density_per_m2": 0.5, "max_distance_m": 100,
               "lods": [{"until_m": 50, "tris": 200}, {"until_m": 30, "tris": 300}]}]
    code, report = run(table(tmp_path, layers))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "increase" in problems and "before max_distance_m" in problems


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(SAMPLE, "--device", "console")[0] == 2
    assert run(table(tmp_path, []))[0] == 2
