import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "inverse-kinematics" / "scripts"
          / "ik_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "ik.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def leg(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "ik.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    data = report["data"]
    assert data["worst_rise_m"] == 0.289
    assert 0.25 < data["pelvis_drop_m"] < 0.3
    assert 90 < data["high_knee_deg"] < 100


def test_big_step_needs_too_much_drop(tmp_path):
    code, report = run(leg(tmp_path, max_step_m=0.45))
    assert code == 1
    assert any("pelvis drop" in p for p in report["data"]["problems"])


def test_knee_limit_and_ankle_warning(tmp_path):
    code, report = run(leg(tmp_path, knee_flex_limit_deg=60, max_slope_deg=35, stride_m=0.3))
    assert code == 1
    assert any("knee" in p for p in report["data"]["problems"])
    assert "ankle" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(leg(tmp_path, hip_height_m=0.95))[0] == 2
    assert run(leg(tmp_path, thigh_m=0))[0] == 2
