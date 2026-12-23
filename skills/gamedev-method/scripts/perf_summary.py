#!/usr/bin/env python3
"""Summarise frame-time runs: fastest, mean and slowest across runs, judged on the worst case.

Each input file is one run, read by performance-budgets' frame_stats.py: milliseconds one per
line or comma separated with an optional header line, a CSV with a frame-time column, or JSON.
Per run it computes the mean, the 99th percentile and the worst 1 % average. Across runs it
reports fastest, mean and slowest of each metric and judges the slowest run's worst 1 % against
--budget-ms.
With --before/--after it compares two sets.

Exit codes: 0 pass, 1 over budget, worse than before or fewer than --min-runs runs, 2 bad input.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

METRICS = ("mean_ms", "p99_ms", "worst_1pct_ms")
FRAME_STATS = Path(__file__).resolve().parents[2] / "performance-budgets/scripts/frame_stats.py"


def _frame_stats():
    """performance-budgets' frame_stats.py: the one reader and per-run statistics for both."""
    if not FRAME_STATS.is_file():
        raise ValueError("perf_summary.py needs the performance-budgets skill installed next to "
                         "gamedev-method; its scripts/frame_stats.py reads the runs.")
    spec = importlib.util.spec_from_file_location("frame_stats", FRAME_STATS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_run(path: Path) -> list[float]:
    stats = _frame_stats()
    try:
        return stats.read_run(path, None, 0)
    except stats.InputError as exc:
        raise ValueError(str(exc)) from exc


def run_stats(values: list[float]) -> dict:
    ordered = sorted(values)
    p99_index = min(len(ordered) - 1, math.ceil(0.99 * len(ordered)) - 1)
    stats = _frame_stats().run_stats(values)
    return {"frames": stats["frames"], "mean_ms": stats["mean_ms"],
            "p99_ms": ordered[p99_index], "worst_1pct_ms": stats["worst_1pct_ms"],
            "max_ms": stats["max_ms"]}


def across(runs: list[dict]) -> dict:
    summary = {}
    for metric in METRICS:
        values = [r[metric] for r in runs]
        summary[metric] = {"fastest": min(values), "mean": sum(values) / len(values),
                           "slowest": max(values)}
    return summary


def summarise(files: list[Path]) -> dict:
    runs = [{"file": str(f), **run_stats(read_run(f))} for f in files]
    return {"runs": runs, "summary": across(runs),
            "worst_case_ms": max(r["worst_1pct_ms"] for r in runs)}


def verdict(result: dict, budget: float | None, min_runs: int, before: dict | None) -> list[str]:
    problems = []
    if len(result["runs"]) < min_runs:
        problems.append(f"only {len(result['runs'])} run(s); measure at least {min_runs}")
    if budget is not None and result["worst_case_ms"] > budget:
        problems.append(f"worst 1 % frame time {result['worst_case_ms']:.2f} ms exceeds "
                        f"budget {budget:.2f} ms")
    if before is not None and result["worst_case_ms"] > before["worst_case_ms"]:
        problems.append(f"worst case got worse: {before['worst_case_ms']:.2f} ms -> "
                        f"{result['worst_case_ms']:.2f} ms")
    return problems


def render(result: dict, before: dict | None, problems: list[str]) -> str:
    lines = []
    for label, data in (("before", before), ("after" if before else "runs", result)):
        if data is None:
            continue
        lines.append(f"{label}: {len(data['runs'])} run(s)")
        for metric, values in data["summary"].items():
            lines.append(f"  {metric}: fastest {values['fastest']:.2f}  mean "
                         f"{values['mean']:.2f}  slowest {values['slowest']:.2f}")
        lines.append(f"  worst case (slowest run, worst 1 %): {data['worst_case_ms']:.2f} ms")
    lines += [f"problem: {p}" for p in problems]
    lines.append("PASS" if not problems else "FAIL")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", help="one file per run (frame times in ms)")
    parser.add_argument("--before", nargs="+", default=None, help="runs before the change")
    parser.add_argument("--after", nargs="+", default=None, help="runs after the change")
    parser.add_argument("--budget-ms", type=float, help="frame budget, e.g. 16.7 for 60 fps")
    parser.add_argument("--min-runs", type=int, default=10, help="runs required (default 10)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    after_files = args.after or args.files
    try:
        if not after_files:
            raise ValueError("give run files, or --before and --after")
        if args.before is not None and not args.after:
            raise ValueError("--before needs --after")
        before = summarise([Path(f) for f in args.before]) if args.before else None
        result = summarise([Path(f) for f in after_files])
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    problems = verdict(result, args.budget_ms, args.min_runs, before)
    if args.json:
        print(json.dumps({"ok": not problems, "before": before, "after": result,
                          "budget_ms": args.budget_ms, "problems": problems}, indent=2))
    else:
        print(render(result, before, problems))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
