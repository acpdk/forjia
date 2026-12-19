import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "water-shaders" / "scripts"
          / "gerstner_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "waves.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def waves(path, items, **extra):
    path.write_text(json.dumps({"waves": items, **extra}), encoding="utf-8")
    return path


def test_sample_passes_and_speed_follows_dispersion():
    code, report = run(SAMPLE)
    assert code == 0, report
    first = report["data"]["waves"][0]
    assert abs(first["speed_m_s"] - 6.121) < 0.01   # sqrt(9.81 * 24 / 2pi)


def test_folding_waves_fail(tmp_path):
    steep = [{"direction": [1, 0], "wavelength": 4, "amplitude": 0.5, "steepness": 1},
             {"direction": [0, 1], "wavelength": 5, "amplitude": 0.5, "steepness": 1}]
    code, report = run(waves(tmp_path / "w.json", steep))
    assert code == 1
    assert any("fold" in p for p in report["data"]["problems"])
    assert any("Stokes" in w for w in report["warnings"])


def test_coarse_mesh_and_wrong_speed_fail(tmp_path):
    items = [{"direction": [1, 0], "wavelength": 2, "amplitude": 0.02, "speed": 5}]
    code, report = run(waves(tmp_path / "w.json", items, mesh_spacing=1.0))
    problems = report["data"]["problems"]
    assert code == 1
    assert any("vertices per shortest" in p for p in problems)
    assert any("deep-water" in p for p in problems)


def test_narrow_directions_and_repeats_warn(tmp_path):
    items = [{"direction": [1, 0.05 * i], "wavelength": 10, "amplitude": 0.05}
             for i in range(3)]
    code, report = run(waves(tmp_path / "w.json", items))
    assert code == 0
    assert any("repeated" in w for w in report["warnings"])
    assert any("degrees" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(waves(tmp_path / "w.json", []))[0] == 2
    assert run(waves(tmp_path / "v.json", [{"direction": "x", "wavelength": 1,
                                            "amplitude": 1}]))[0] == 2
