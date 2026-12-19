import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "netcode-authoritative" / "scripts"
          / "net_budget.py")
SAMPLE = SCRIPT.parents[1] / "assets" / "netcode.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def plan(tmp_path, **changes):
    data = json.loads(SAMPLE.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "netcode.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    assert report["data"]["snapshot_bytes"] == 736
    assert report["data"]["server_up_kbps"] > report["data"]["client_down_kbps"]


def test_short_interpolation_and_rewind_fail(tmp_path):
    code, report = run(plan(tmp_path, interp_delay_ms=40, lag_comp_max_ms=100))
    problems = report["data"]["problems"]
    assert code == 1
    assert any("interp_delay_ms" in p for p in problems)
    assert any("cannot rewind" in p for p in problems)


def test_oversized_snapshot_and_bandwidth_fail(tmp_path):
    code, report = run(plan(tmp_path, entities_in_view=200, client_down_kbps=128))
    problems = report["data"]["problems"]
    assert code == 1
    assert any("over the 1200-byte" in p for p in problems)
    assert any("kbps" in p for p in problems)


def test_warnings(tmp_path):
    code, report = run(plan(tmp_path, tick_hz=64, prediction=False, lag_comp_max_ms=600))
    assert code == 0
    text = " ".join(report["warnings"])
    assert "multiple" in text and "prediction" in text and "500 ms" in text


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(plan(tmp_path, tick_hz=0))[0] == 2
    assert run(plan(tmp_path, packet_loss=2))[0] == 2
