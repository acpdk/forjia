import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "procedural-animation" / "scripts"
          / "spring_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "procedural-animation.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def write(tmp_path, data):
    path = tmp_path / "s.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes_with_wobble_warning():
    code, report = run(SAMPLE)
    assert code == 0, report
    rows = {r["name"]: r for r in report["data"]["springs"]}
    assert rows["camera-follow"]["overshoot"] == 0
    assert 0.15 < rows["tail"]["overshoot"] < 0.17
    assert any("ears" in w for w in report["warnings"])


def test_stiff_spring_unstable_at_low_fps(tmp_path):
    data = {"min_fps": 20, "springs": [{"name": "antenna", "frequency_hz": 6, "damping": 0.5}]}
    code, report = run(write(tmp_path, data))
    assert code == 1
    assert "unstable" in report["data"]["problems"][0]
    data["min_fps"] = 120
    assert run(write(tmp_path, data))[0] == 0


def test_slow_settle_and_zero_damping_fail(tmp_path):
    data = {"min_fps": 30, "springs": [
        {"name": "slow", "frequency_hz": 0.5, "damping": 0.2, "max_settle_s": 1},
        {"name": "dead", "frequency_hz": 2, "damping": 0}]}
    code, report = run(write(tmp_path, data))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "settles" in problems and "dead" in problems


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(write(tmp_path, {"min_fps": 0, "springs": [{"name": "a", "frequency_hz": 1,
                                                          "damping": 1}]}))[0] == 2
    assert run(write(tmp_path, {"min_fps": 30, "springs": []}))[0] == 2
    assert run(write(tmp_path, {"min_fps": 30, "springs": [{"name": "a",
                                                            "frequency_hz": "x",
                                                            "damping": 1}]}))[0] == 2
