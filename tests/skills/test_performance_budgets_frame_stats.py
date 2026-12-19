"""Tests for skills/performance-budgets/scripts/frame_stats.py."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/performance-budgets/scripts/frame_stats.py"


def run(*args, cwd=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, cwd=cwd)
    return result.returncode, result.stdout


def runs(tmp_path, frames, count=10, kind="txt"):
    paths = []
    for i in range(count):
        path = tmp_path / f"run{i}.{kind}"
        if kind == "csv":
            path.write_text("frame,frame_ms\n" + "\n".join(f"{n},{v}" for n, v in
                                                           enumerate(frames)))
        else:
            path.write_text("\n".join(str(v) for v in frames))
        paths.append(path)
    return paths


def test_within_budget_from_game_yaml(tmp_path):
    (tmp_path / "game.yaml").write_text("game:\n  name: x\nbudgets:\n  target_fps: 60\n"
                                        "  build_size_mb: 500\nmilestone: alpha\n")
    paths = runs(tmp_path, [12.0] * 200, kind="csv")
    code, out = run(*paths, "--json", cwd=tmp_path)
    data = json.loads(out)["data"]
    assert code == 0, out
    assert data["budget_ms"] == 16.67
    assert data["median_worst_1pct_ms"] == 12.0


def test_stutter_and_too_few_runs(tmp_path):
    frames = [10.0] * 198 + [50.0, 50.0]
    code, out = run(*runs(tmp_path, frames, count=3), "--budget-ms", "16.6", "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "3 run(s)" in problems
    assert "the game stutters" in problems


def test_no_budget_is_bad_input(tmp_path):
    assert run(*runs(tmp_path, [10.0], count=1), cwd=tmp_path)[0] == 2


def test_help():
    assert run("--help")[0] == 0


def test_headerless_csv_and_comments_are_read(tmp_path):
    path = tmp_path / "run.csv"
    path.write_text("# route: harbour\n16.0\n\n16.2\n")
    code, out = run(path, "--budget-ms", "16.6", "--min-runs", "1", "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["per_run"][0]["frames"] == 2


def test_nan_and_negative_frame_times_are_bad_input(tmp_path):
    for text in ("16.0\nnan\n", "16.0\n-3\n", "frame_ms\ninf\n"):
        path = tmp_path / "run.csv"
        path.write_text(text)
        code, out = run(path, "--budget-ms", "16.6", "--json")
        assert code == 2, text
        assert "finite" in json.loads(out)["summary"]


def test_comma_separated_text_with_a_header_is_read(tmp_path):
    paths = []
    for i in range(10):
        path = tmp_path / f"run{i}.txt"
        path.write_text("frame_ms\n10, 10; 10 12\n", encoding="utf-8")
        paths.append(path)
    code, out = run(*paths, "--budget-ms", "16.7", "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["per_run"][0]["frames"] == 4


def test_decimal_comma_is_refused_not_split(tmp_path):
    path = tmp_path / "run.txt"
    path.write_text("16,6\n16,7\n", encoding="utf-8")
    code, out = run(path, "--budget-ms", "16.7", "--min-runs", "1", "--json")
    assert code == 2
    assert "decimal comma" in json.loads(out)["summary"]
    path.write_text("16.6,16.7\n", encoding="utf-8")
    assert run(path, "--budget-ms", "16.7", "--min-runs", "1")[0] == 0
