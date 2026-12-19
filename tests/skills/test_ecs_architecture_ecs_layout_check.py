import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "ecs-architecture" / "scripts"
          / "ecs_layout_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "ecs.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def table(tmp_path, data):
    path = tmp_path / "ecs.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def sample():
    return json.loads(SAMPLE.read_text(encoding="utf-8"))


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["component_bytes"]["RenderInstance"] == 24
    assert report["warnings"] == []


def test_unordered_writes_fail(tmp_path):
    data = sample()
    data["systems"].append({"name": "knockback", "phase": "simulation", "reads": [],
                            "writes": ["Velocity"]})
    code, report = run(table(tmp_path, data))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "both write Velocity" in problems


def test_read_write_race_and_cycle(tmp_path):
    data = sample()
    data["systems"][2]["after"] = []
    data["systems"][4]["after"] = ["despawn"]
    code, report = run(table(tmp_path, data))
    problems = " ".join(report["data"]["problems"])
    assert code == 1
    assert "write and read" in problems and "cycle" in problems


def test_fat_component_and_unread_warn(tmp_path):
    data = sample()
    data["components"]["Transform"] = {"m": "mat4", "flags": "u32"}
    data["systems"].append({"name": "bake", "phase": "presentation", "reads": [],
                            "writes": ["Transform"], "after": ["draw"]})
    code, report = run(table(tmp_path, data))
    assert code == 0
    text = " ".join(report["warnings"])
    assert "68 bytes" in text and "never read" in text


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(table(tmp_path, {"phases": [], "components": {}}))[0] == 2
    data = sample()
    data["systems"].append(dict(data["systems"][0]))
    assert run(table(tmp_path, data))[0] == 2
