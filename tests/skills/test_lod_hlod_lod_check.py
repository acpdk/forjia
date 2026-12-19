import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "lod-hlod" / "scripts"
          / "lod_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "lods.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def table(tmp_path, meshes):
    path = tmp_path / "lods.json"
    path.write_text(json.dumps({"meshes": meshes}), encoding="utf-8")
    return path


def test_sample_passes_at_1080():
    code, report = run(SAMPLE)
    assert code == 0, report
    house = report["data"]["meshes"][0]
    assert house["lods"] == 4 and all(p >= 10 for p in house["pixels_per_tri_at_switch"])


def test_sample_fails_on_small_screens():
    code, report = run(SAMPLE, "--height", "720")
    assert code == 1
    assert any("pixels per triangle" in p for p in report["data"]["problems"])


def test_bad_chain(tmp_path):
    meshes = [{"name": "statue", "lods": [{"tris": 10000, "screen_size": 1.0},
                                          {"tris": 9000, "screen_size": 0.8},
                                          {"tris": 9500, "screen_size": 0.9}]}]
    code, report = run(table(tmp_path, meshes))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "keeps 90%" in problems and "does not decrease" in problems
    assert "cull" in report["warnings"][0]


def test_single_heavy_lod_warns(tmp_path):
    meshes = [{"name": "rock", "cull_screen_size": 0.01,
               "lods": [{"tris": 12000, "screen_size": 1.0}]}]
    code, report = run(table(tmp_path, meshes))
    assert code == 0
    assert "single LOD" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(table(tmp_path, []))[0] == 2
    assert run(table(tmp_path, [{"name": "x", "lods": [{"tris": 0, "screen_size": 1}]}]))[0] == 2
    assert run(SAMPLE, "--height", "0")[0] == 2
