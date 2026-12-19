import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "stealth" / "scripts"
          / "detection_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "stealth.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def perception(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "stealth.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    table = report["data"]["seconds_to_detect"]
    assert report["data"]["close_detect_s"] == 0.69
    assert table["dark/crouching"] == [None, None, None, None]
    assert table["lit/standing"][0] < table["lit/standing"][2]


def test_instant_detection_and_unsafe_darkness_fail(tmp_path):
    code, report = run(perception(tmp_path, fill_per_s=5, min_visibility=0.01))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "under 0.5 s" in problems and "safe case" in problems


def test_slow_unsafe_case_fails(tmp_path):
    code, report = run(perception(tmp_path, fill_per_s=0.5))
    assert code == 1
    assert any("unsafe case" in p for p in report["data"]["problems"])


def test_peripheral_warning(tmp_path):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data["vision"]["peripheral_factor"] = 0.9
    code, report = run(perception(tmp_path, vision=data["vision"]))
    assert code == 0
    assert "peripheral" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(perception(tmp_path, fill_per_s=0))[0] == 2
    targets = {"safe": [{"light": "moonlit", "stance": "crouching", "distance_m": 5}]}
    assert run(perception(tmp_path, targets=targets))[0] == 2
