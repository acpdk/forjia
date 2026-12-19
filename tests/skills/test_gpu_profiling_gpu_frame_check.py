import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "gpu-profiling" / "scripts"
          / "gpu_frame_check.py")
BUDGET = SCRIPT.parents[1] / "assets" / "gpu-budget.json"
SAMPLE = SCRIPT.parents[1] / "assets" / "timings.csv"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def timings(path, rows):
    path.write_text("frame,pass,gpu_ms\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_sample_passes_and_reports_bound():
    code, report = run(SAMPLE, "--budget", BUDGET, "--device", "pc", "--cpu-ms", "8")
    assert code == 0, report
    data = report["data"]
    assert data["median_gpu_ms"] == 10.6
    assert data["top_passes"][0]["pass"] == "opaque"
    assert data["bound"] == "gpu"


def test_over_budget_pass_and_hitch_fail(tmp_path):
    rows = ["1,opaque,6.0", "1,post,1.0", "2,opaque,6.5", "2,post,1.0",
            "3,opaque,17.0", "3,post,1.0", "3,water,0.5"]
    code, report = run(timings(tmp_path / "t.csv", rows), "--budget", BUDGET)
    problems = report["data"]["problems"]
    assert code == 1
    assert any("opaque" in p for p in problems)
    assert any("hitch" in p for p in problems)
    assert any("water" in w and "no budget" in w for w in report["warnings"])
    assert any("shadows" in w and "not in the capture" in w for w in report["warnings"])


def test_repeated_markers_are_summed(tmp_path):
    rows = ["1,opaque,3.0", "1,opaque,3.0"]
    code, report = run(timings(tmp_path / "t.csv", rows), "--budget", BUDGET)
    assert code == 1 and any("opaque: median 6.00" in p for p in report["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.csv", "--budget", BUDGET)[0] == 2
    assert run(SAMPLE, "--budget", BUDGET, "--device", "console")[0] == 2
    assert run(timings(tmp_path / "t.csv", ["1,opaque,fast"]), "--budget", BUDGET)[0] == 2
