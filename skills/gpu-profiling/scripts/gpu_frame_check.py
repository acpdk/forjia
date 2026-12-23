#!/usr/bin/env python3
"""Check GPU pass timings from a frame capture against the device's frame budget.

    gpu_frame_check.py timings.csv --budget gpu-budget.json --device pc [--cpu-ms 9.5] [--json]

`timings.csv` has the columns `frame,pass,gpu_ms`: one row per render pass per captured
frame, copied from RenderDoc, PIX, Xcode, Nsight, Android GPU Inspector or the engine's own
GPU profiler (`references/tools.md` says where each shows pass timings). Capture several
frames: the check uses the median per pass and the worst whole frame.

The budget file gives, per device, `frame_ms` (16.67 for 60 fps, 33.33 for 30 fps),
`headroom` (the share kept free for spikes and thermal throttling) and `passes`, a maximum in
ms for each named pass. The check fails when:
- the median GPU frame exceeds frame_ms x (1 - headroom);
- any captured frame exceeds frame_ms (a visible hitch at that frame rate);
- a budgeted pass's median exceeds its maximum.

Warnings: passes captured with no budget, budgeted passes missing from the capture. With
`--cpu-ms` (the CPU frame time from the same run) it reports which side bounds the frame.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import traceback
from collections import defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class InputError(Exception):
    pass


def load_timings(path: Path) -> dict[str, dict[str, float]]:
    """frame -> pass -> ms (repeated passes in one frame are summed)."""
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    frames: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not {"frame", "pass", "gpu_ms"} <= set(reader.fieldnames or []):
            raise InputError("CSV needs the columns frame, pass, gpu_ms")
        for row in reader:
            try:
                ms = float(row["gpu_ms"])
            except ValueError as exc:
                raise InputError(f"gpu_ms {row['gpu_ms']!r} is not a number") from exc
            if ms < 0:
                raise InputError("gpu_ms cannot be negative")
            frames[row["frame"].strip()][row["pass"].strip()] += ms
    if not frames:
        raise InputError("CSV has no timings")
    return frames


def load_budget(path: Path, device: str) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    budget = (data.get("devices") or {}).get(device)
    if not isinstance(budget, dict) or not isinstance(budget.get("frame_ms"), (int, float)):
        raise InputError(f"budget file has no device {device!r} with a frame_ms")
    headroom = budget.get("headroom", 0.1)
    if not isinstance(headroom, (int, float)) or not 0 <= headroom < 1:
        raise InputError("headroom must be a share in 0-1")
    return budget


def check(frames, budget, cpu_ms) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    frame_ms = float(budget["frame_ms"])
    target = frame_ms * (1 - float(budget.get("headroom", 0.1)))
    totals = {f: sum(p.values()) for f, p in frames.items()}
    median_total = statistics.median(totals.values())
    worst_frame = max(totals, key=totals.get)
    per_pass: dict[str, list[float]] = defaultdict(list)
    for passes in frames.values():
        for name, ms in passes.items():
            per_pass[name].append(ms)
    medians = {n: statistics.median(v) for n, v in per_pass.items()}
    if median_total > target:
        problems.append(f"median GPU frame {median_total:.2f} ms exceeds {target:.2f} ms "
                        f"({frame_ms} ms less headroom)")
    if totals[worst_frame] > frame_ms:
        problems.append(f"frame {worst_frame} takes {totals[worst_frame]:.2f} ms, over the "
                        f"{frame_ms} ms frame: a visible hitch")
    limits = budget.get("passes") or {}
    for name, cap in limits.items():
        if name not in medians:
            warnings.append(f"budgeted pass {name!r} is not in the capture")
        elif medians[name] > cap:
            problems.append(f"{name}: median {medians[name]:.2f} ms exceeds {cap} ms")
    for name in medians:
        if limits and name not in limits:
            warnings.append(f"pass {name!r} has no budget")
    top = sorted(medians.items(), key=lambda kv: -kv[1])[:5]
    data = {"frames": len(frames), "median_gpu_ms": round(median_total, 3),
            "worst_frame": worst_frame, "worst_gpu_ms": round(totals[worst_frame], 3),
            "target_ms": round(target, 3),
            "top_passes": [{"pass": n, "median_ms": round(ms, 3),
                            "share": round(ms / median_total, 3) if median_total else 0}
                           for n, ms in top]}
    if cpu_ms is not None:
        data["bound"] = "gpu" if median_total >= cpu_ms else "cpu"
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check GPU pass timings against a budget.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("timings", help="CSV with frame,pass,gpu_ms")
    parser.add_argument("--budget", required=True, help="gpu-budget.json")
    parser.add_argument("--device", default="pc")
    parser.add_argument("--cpu-ms", type=float, help="CPU frame time of the same run")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load_timings(Path(args.timings)),
                                         load_budget(Path(args.budget), args.device),
                                         args.cpu_ms)
    except (InputError, OSError, csv.Error) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"GPU frame {data['median_gpu_ms']} ms (median) within {data['target_ms']} ms."
                   if ok else f"{len(problems)} GPU budget problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("top_passes", []):
            print(f"  {row['pass']}: {row['median_ms']} ms ({row['share']:.0%})")
        if "bound" in data:
            print(f"  frame is {data['bound'].upper()}-bound")
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
