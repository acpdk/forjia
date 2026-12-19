import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "ragdoll-physics" / "scripts"
          / "ragdoll_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "ragdoll.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def write(tmp_path, data):
    path = tmp_path / "r.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["root"] == "pelvis"
    assert abs(report["data"]["segment_shares"]["trunk"] - 0.497) < 0.01
    assert report["warnings"] == []


def test_light_head_ratio_and_missing_limit_fail(tmp_path):
    data = sample()
    for body in data["bodies"]:
        if body["name"] == "head":
            body["mass_kg"] = 0.5
    data["joints"][1].pop("swing_deg")
    code, report = run(write(tmp_path, data))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "mass ratio" in problems and "needs swing_deg" in problems
    assert any("head" in w for w in report["warnings"])


def test_not_a_tree_fails(tmp_path):
    data = sample()
    data["joints"].append({"parent": "pelvis", "child": "head", "type": "cone",
                           "swing_deg": 10, "twist_deg": 10})
    code, report = run(write(tmp_path, data))
    assert code == 1
    assert any("one tree" in p for p in report["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    data = sample()
    data["bodies"][0]["segment"] = "tail"
    assert run(write(tmp_path, data))[0] == 2
    data = sample()
    data["joints"][0]["child"] = "ghost"
    assert run(write(tmp_path, data))[0] == 2
