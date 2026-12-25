"""Tests for the gamedev-method scripts: perf_summary.py and check_debt.py."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/gamedev-method"


def run(script, *args):
    result = subprocess.run([sys.executable, str(SKILL / "scripts" / script), *map(str, args),
                             "--json"], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def write_runs(folder, name, frames_per_run, runs=10):
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(runs):
        path = folder / f"{name}{i}.txt"
        path.write_text("frame_ms\n" + "\n".join(str(v) for v in frames_per_run))
        paths.append(path)
    return paths


def test_perf_within_budget(tmp_path):
    files = write_runs(tmp_path, "r", [10.0] * 99 + [15.0])
    code, report = run("perf_summary.py", *files, "--budget-ms", "16.7")
    assert code == 0, report
    assert report["after"]["worst_case_ms"] == 15.0
    assert report["after"]["summary"]["mean_ms"]["fastest"] == 10.05


def test_perf_over_budget_and_too_few_runs(tmp_path):
    files = write_runs(tmp_path, "r", [10.0] * 98 + [40.0, 40.0], runs=3)
    code, report = run("perf_summary.py", *files, "--budget-ms", "16.7")
    assert code == 1
    assert len(report["problems"]) == 2


def test_perf_before_after_regression(tmp_path):
    before = write_runs(tmp_path / "b", "b", [10.0] * 100)
    after = write_runs(tmp_path / "a", "a", [10.0] * 99 + [20.0])
    code, report = run("perf_summary.py", "--before", *before, "--after", *after)
    assert code == 1
    assert "worse" in report["problems"][0]


def test_perf_bad_input(tmp_path):
    empty = tmp_path / "e.txt"
    empty.write_text("no numbers")
    assert run("perf_summary.py", empty)[0] == 2


def test_debt_template_is_valid(tmp_path):
    path = tmp_path / "debt.md"
    shutil.copy(SKILL / "assets/debt-template.md", path)
    code, report = run("check_debt.py", path)
    assert code == 0, report
    assert report["rows"] == 2


def test_debt_problems_and_closing(tmp_path):
    path = tmp_path / "debt.md"
    path.write_text("| ID | What | Reason | Severity | Phase |\n|---|---|---|---|---|\n"
                    "| D-1 | Something real | | huge | someday |\n"
                    "| D-1 | Crash on load | Parser not hardened | critical | beta |\n")
    code, report = run("check_debt.py", path, "--closing", "alpha")
    assert code == 1
    text = " ".join(report["problems"])
    for needle in ("reason", "severity", "phase", "duplicate", "critical"):
        assert needle in text


def test_debt_due_when_closing(tmp_path):
    path = tmp_path / "debt.md"
    path.write_text("| ID | What | Reason | Severity | Phase |\n|---|---|---|---|---|\n"
                    "| D-1 | No fuzzing | Harness missing | high | prototype |\n")
    assert run("check_debt.py", path)[0] == 0
    assert run("check_debt.py", path, "--closing", "vertical-slice")[0] == 1


def test_debt_no_table(tmp_path):
    path = tmp_path / "debt.md"
    path.write_text("# nothing")
    assert run("check_debt.py", path)[0] == 2


def test_no_debt_file_means_no_debt_recorded(tmp_path):
    code, report = run("check_debt.py", tmp_path / "debt.md", "--closing", "alpha")
    assert code == 0 and report["recorded"] is False and report["rows"] == 0
    said = subprocess.run([sys.executable, str(SKILL / "scripts/check_debt.py"), "docs/debt.md"],
                          cwd=tmp_path, capture_output=True, text=True, check=False)
    assert "no debt recorded" in said.stdout and "docs/debt.md" in said.stdout.replace("\\", "/")


def test_perf_reads_runs_with_performance_budgets_reader(tmp_path):
    folder = tmp_path / "runs"
    folder.mkdir()
    files = []
    for i in range(10):
        path = folder / f"r{i}.csv"
        path.write_text("frame,frame_ms\n" + "\n".join(f"{n},10" for n in range(100)))
        files.append(path)
    code, report = run("perf_summary.py", *files, "--budget-ms", "16.7")
    assert code == 0, report
    assert report["after"]["runs"][0]["frames"] == 100
