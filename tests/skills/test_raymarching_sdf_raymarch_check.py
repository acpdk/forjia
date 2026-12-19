import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "raymarching-sdf" / "scripts"
          / "raymarch_check.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "raymarch.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def spec(path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes_with_evaluation_counts():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["devices"]["pc"]["worst_evaluations"] == 1920 * 1080 // 4 * 96


def test_unbounded_and_unsafe_settings_fail(tmp_path):
    code, report = run(spec(tmp_path / "s.json", max_steps=2000, step_scale=1.5,
                            on_exhaust=None))
    problems = report["data"]["problems"]
    assert code == 1
    assert any("max_steps" in p for p in problems)
    assert any("step_scale" in p for p in problems)
    assert any("on_exhaust" in p for p in problems)


def test_fixed_epsilon_over_long_range_fails(tmp_path):
    code, report = run(spec(tmp_path / "s.json", epsilon_mode="absolute", epsilon=0.0001,
                            max_distance=500.0))
    assert code == 1 and any("relative" in p for p in report["data"]["problems"])


def test_device_budget_and_mobile_scale(tmp_path):
    devices = {"mobile": {"resolution": "2400x1080", "render_scale": 1.0,
                          "max_evaluations": 1000000}}
    code, report = run(spec(tmp_path / "s.json", devices=devices))
    assert code == 1
    assert any("exceeds" in p for p in report["data"]["problems"])
    assert any("phone" in w for w in report["warnings"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(spec(tmp_path / "s.json", devices={}))[0] == 2
    assert run(spec(tmp_path / "t.json", devices={"pc": {"resolution": "big"}}))[0] == 2
