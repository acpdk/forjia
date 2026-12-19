import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "deterministic-simulation"
          / "scripts" / "desync_check.py")
A = SCRIPT.parents[1] / "assets" / "checksums-a.csv"
B = SCRIPT.parents[1] / "assets" / "checksums-b.csv"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_identical_logs_pass():
    code, report = run(A, A)
    assert code == 0, report
    assert report["data"]["rows_compared"] == 18


def test_sample_diverges_at_tick_4_in_ai():
    code, report = run(A, B)
    assert code == 1
    assert report["data"]["first_divergent_tick"] == 4
    assert report["data"]["systems"] == ["ai"]


def test_short_log_warns(tmp_path):
    short = tmp_path / "short.csv"
    short.write_text("\n".join(A.read_text(encoding="utf-8").splitlines()[:7]) + "\n",
                     encoding="utf-8")
    code, report = run(A, short)
    assert code == 0
    assert "only one log" in report["warnings"][0]


def test_scan_finds_hazards(tmp_path):
    (tmp_path / "Sim.cs").write_text("var r = Random.Range(0, 3);\nx += v * Time.deltaTime;\n",
                                     encoding="utf-8")
    (tmp_path / "ok.gd").write_text("var rng = RandomNumberGenerator.new()\n", encoding="utf-8")
    code, report = run("--scan", tmp_path)
    assert code == 0
    hazards = {h["hazard"] for h in report["data"]["hazards"]}
    assert hazards == {"global random", "frame delta"}
    assert run("--scan", tmp_path, "--strict")[0] == 1


def test_bad_input_exit_2(tmp_path):
    assert run(A)[0] == 2
    assert run(A, tmp_path / "missing.csv")[0] == 2
    bad = tmp_path / "bad.csv"
    bad.write_text("frame,hash\n1,a\n", encoding="utf-8")
    assert run(A, bad)[0] == 2
    assert run("--scan", tmp_path / "nowhere")[0] == 2
