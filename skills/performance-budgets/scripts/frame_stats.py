#!/usr/bin/env python3
"""Judge frame-time captures against the frame budget: mean and worst 1 % over 10+ runs.

Each input file is one run of the same route on the same machine and build. Accepted formats:
- CSV with a frame-time column in milliseconds (frame_ms, frametime_ms, frame_time_ms, ms,
  FrameTime; or --column NAME);
- plain text (or a .csv without a header) with millisecond values separated by new lines,
  spaces, commas or semicolons, and an optional one-line header; a line such as "16,6" with
  no "." is refused as a possible decimal comma;
Blank lines and lines starting with # are skipped; NaN, infinity and negative values are refused.
- JSON list of milliseconds, or an object with a `frames_ms` list.

Per run: frames, mean, median, worst 1 % (mean of the slowest 1 % of frames) and the slowest
frame. Across runs: the median of each, the worst run, and the spread of the means.

Budget, in this order: --budget-ms, --target-fps, then game.yaml `budgets.frame_ms` or
`budgets.target_fps`. The worst-1 % budget is --worst-ms or `budgets.frame_ms_worst_1pct`,
else the frame budget itself.

Pass: at least --min-runs runs (default 10), median mean <= budget and median worst 1 % <=
worst budget. Spread of means over 10 % is a warning (noisy machine or route).
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_BYTES = 512_000_000  # about 40 hours at 60 fps as text; more is a wrong file
SEPARATORS = re.compile(r"[\s,;]+")
DECIMAL_COMMA = re.compile(r"\d,\d")  # "16,6" with no "." on the line: ambiguous, refused
COLUMNS = ("frame_ms", "frametime_ms", "frame_time_ms", "ms", "frametime", "FrameTime")


class InputError(Exception):
    pass


def read_run(path: Path, column: str | None, warmup: int) -> list[float]:
    """Frame times in ms from one run file; also used by loading-and-streaming and by
    gamedev-method's perf_summary.py."""
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than {MAX_BYTES // 1_000_000} MB; split the run")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        raise InputError(f"{path.name}: cannot read as UTF-8 text: {exc}") from exc
    lines = [line for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    values: list[float] = []
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        values = [float(v) for v in (data.get("frames_ms", []) if isinstance(data, dict)
                                     else data)]
    elif path.suffix.lower() == ".csv" and lines and not _is_number(lines[0]):
        reader = csv.DictReader(lines)
        fields = reader.fieldnames or []
        name = column or next((c for c in COLUMNS if c in fields), None)
        if name is None or name not in fields:
            raise InputError(f"{path.name}: no frame-time column (tried {', '.join(COLUMNS)}); "
                             "pass --column")
        values = [float(row[name]) for row in reader if (row.get(name) or "").strip()]
    else:
        if lines and not any(_is_number(t) for t in SEPARATORS.split(lines[0].strip()) if t):
            lines = lines[1:]  # a header such as "frame_ms"
        if any(DECIMAL_COMMA.search(line) and "." not in line for line in lines):
            raise InputError(f"{path.name}: '16,6' may be a decimal comma; write 16.6, or put a "
                             "space after each comma that separates values")
        values = [float(value) for line in lines for value in SEPARATORS.split(line.strip())
                  if value]
    if any(not math.isfinite(v) or v < 0 for v in values):
        raise InputError(f"{path.name}: frame times must be finite numbers >= 0 ms")
    values = values[warmup:]
    if not values:
        raise InputError(f"{path.name}: no frames after skipping {warmup} warm-up frames")
    return values


def _is_number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def run_stats(frames: list[float]) -> dict:
    slow = sorted(frames, reverse=True)
    count = max(1, len(frames) // 100)
    return {"frames": len(frames), "mean_ms": statistics.fmean(frames),
            "median_ms": statistics.median(frames),
            "worst_1pct_ms": statistics.fmean(slow[:count]), "max_ms": slow[0]}


def game_budgets(path: Path | None) -> dict[str, float]:
    """Read the flat `budgets:` block of game.yaml without a YAML library."""
    if path is None:
        here = Path.cwd()
        path = next((p / "game.yaml" for p in (here, *here.parents)
                     if (p / "game.yaml").is_file()), None)
    if path is None or not path.is_file():
        return {}
    budgets, inside = {}, False
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.match(r"^budgets:\s*(#.*)?$", line):
            inside = True
            continue
        if inside:
            match = re.match(r"^\s+([A-Za-z0-9_]+):\s*([0-9.]+)\s*(#.*)?$", line)
            if match:
                budgets[match.group(1)] = float(match.group(2))
            elif line.strip() and not line.startswith((" ", "\t", "#")):
                break
    return budgets


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", help="one frame-time file per run")
    parser.add_argument("--budget-ms", type=float)
    parser.add_argument("--target-fps", type=float)
    parser.add_argument("--worst-ms", type=float, help="budget for the worst 1 %% of frames")
    parser.add_argument("--game", help="game.yaml (default: nearest one upwards)")
    parser.add_argument("--column", help="CSV column with frame time in ms")
    parser.add_argument("--warmup", type=int, default=0, help="frames to skip at the start")
    parser.add_argument("--min-runs", type=int, default=10)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        budgets = game_budgets(Path(args.game) if args.game else None)
        budget = args.budget_ms
        if budget is None and args.target_fps:
            budget = 1000.0 / args.target_fps
        if budget is None:
            budget = budgets.get("frame_ms") or (1000.0 / budgets["target_fps"]
                                                 if budgets.get("target_fps") else None)
        if budget is None:
            raise InputError("No frame budget: pass --budget-ms or --target-fps, or set "
                             "budgets.frame_ms or budgets.target_fps in game.yaml")
        worst_budget = args.worst_ms or budgets.get("frame_ms_worst_1pct") or budget
        runs = [run_stats(read_run(Path(p), args.column, args.warmup)) for p in args.runs]
    except (InputError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    problems, warnings = [], []
    means = [r["mean_ms"] for r in runs]
    worst = [r["worst_1pct_ms"] for r in runs]
    result = {"runs": len(runs), "budget_ms": round(budget, 2),
              "worst_budget_ms": round(worst_budget, 2),
              "median_mean_ms": round(statistics.median(means), 2),
              "median_worst_1pct_ms": round(statistics.median(worst), 2),
              "worst_run_worst_1pct_ms": round(max(worst), 2),
              "fastest_run_mean_ms": round(min(means), 2),
              "slowest_run_mean_ms": round(max(means), 2),
              "per_run": [{k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()}
                          for r in runs]}
    if len(runs) < args.min_runs:
        problems.append(f"{len(runs)} run(s); measure at least {args.min_runs} before judging")
    if result["median_mean_ms"] > budget:
        problems.append(f"median frame time {result['median_mean_ms']} ms is over the "
                        f"{budget:.2f} ms budget")
    if result["median_worst_1pct_ms"] > worst_budget:
        problems.append(f"worst 1 % of frames take {result['median_worst_1pct_ms']} ms, over "
                        f"{worst_budget:.2f} ms: the game stutters")
    spread = (max(means) - min(means)) / statistics.median(means) if len(means) > 1 else 0.0
    if spread > 0.10:
        warnings.append(f"run means differ by {spread:.0%}; close other programs, fix the route "
                        "and seed, and measure again")
    result["spread"] = round(spread, 3)
    ok = not problems
    summary = (f"Within budget: median {result['median_mean_ms']} ms, worst 1 % "
               f"{result['median_worst_1pct_ms']} ms over {len(runs)} runs."
               if ok else f"{len(problems)} frame-budget problem(s).")
    result["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": result, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        print(f"  budget {budget:.2f} ms, worst-1% budget {worst_budget:.2f} ms, "
              f"fastest/slowest run mean {result['fastest_run_mean_ms']}/"
              f"{result['slowest_run_mean_ms']} ms")
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
