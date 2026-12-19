import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "rollback-netcode" / "scripts"
          / "rollback_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "rollback.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "rollback.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["one_way_frames"] == 6
    assert report["data"]["worst_rollback_frames"] == 4
    assert report["data"]["max_rtt_without_stall_ms"] == 333.3


def test_slow_step_fails(tmp_path):
    code, report = run(plan(tmp_path, step_ms=2.0))
    assert code == 1
    assert any("worst frame costs" in p for p in report["data"]["problems"])


def test_ping_beyond_window_fails(tmp_path):
    code, report = run(plan(tmp_path, max_rtt_ms=400, input_delay_frames=1))
    assert code == 1
    assert any("prediction window" in p for p in report["data"]["problems"])


def test_large_delay_warns(tmp_path):
    code, report = run(plan(tmp_path, input_delay_frames=6, state_bytes=2_000_000))
    assert code == 0
    assert report["data"]["worst_rollback_frames"] == 0
    assert len(report["warnings"]) == 2


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, fps=0))[0] == 2
    assert run(plan(tmp_path, step_ms="fast"))[0] == 2
