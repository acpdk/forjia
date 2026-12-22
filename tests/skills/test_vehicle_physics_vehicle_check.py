import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "vehicle-physics" / "scripts"
          / "vehicle_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "vehicle.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def car(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "car.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    axles = report["data"]["axles"]
    assert 1.4 < axles["front"]["frequency_hz"] < 1.6
    assert axles["rear"]["frequency_hz"] > axles["front"]["frequency_hz"]
    assert report["data"]["static_stability_factor"] == 1.6


def test_high_centre_of_mass_rolls_over(tmp_path):
    code, report = run(car(tmp_path, cg_height_m=0.9))
    assert code == 1
    assert any("rolls over" in p for p in report["data"]["problems"])


def test_bouncy_and_stiff_fail(tmp_path):
    code, report = run(car(tmp_path, dampers_ns_per_m={"front": 100, "rear": 2350},
                           springs_n_per_m={"front": 33300, "rear": 900000}))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "bounces" in problems and "too stiff" in problems


def test_an_arcade_kart_may_ride_as_stiff_as_the_skill_says(tmp_path):
    # 3 to 5 Hz is the kart row of vehicle-recipes.md; the same springs are too stiff for simcade.
    stiff = {"springs_n_per_m": {"front": 135000, "rear": 160000},
             "dampers_ns_per_m": {"front": 6000, "rear": 6500}}
    code, report = run(car(tmp_path, feel="arcade", **stiff))
    assert code == 0, report
    assert 3 < report["data"]["axles"]["front"]["frequency_hz"] < 5
    code, report = run(car(tmp_path, feel="simcade", **stiff))
    assert code == 1
    assert any("ride frequency" in p for p in report["data"]["problems"])


def test_fast_car_tunnels(tmp_path):
    code, report = run(car(tmp_path, max_speed_kmh=300, physics_hz=30, feel="sim"))
    assert code == 1
    assert any("per physics step" in p for p in report["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(car(tmp_path, mass_kg=-1))[0] == 2
    assert run(car(tmp_path, feel="kart"))[0] == 2
    assert run(car(tmp_path, cg_behind_front_m=3.0))[0] == 2
