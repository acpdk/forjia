#!/usr/bin/env python3
"""Check that the worst rollback at the supported ping fits one frame.

    rollback_budget.py rollback.json [--json]

The plan (see assets/rollback.json) gives the fixed simulation frame rate, the input delay in
frames, the worst round trip the game supports, the maximum prediction window and measured
costs: one simulation step, one state save, one state load and rendering, all in ms.

The remote input for a frame arrives about half a round trip later; input delay hides that
many frames, the rest are predicted and rolled back. Worst rollback frames =
ceil(one_way_ms / frame_ms) - input_delay, at least 0. The worst frame then costs
load + rollback x (step + save) + step + save + render. The check fails when:
- the worst rollback exceeds the prediction window (the game stalls at the supported ping);
- the worst frame cost exceeds the frame time (rollbacks drop frames).

Warnings: input delay above 4 frames (feels sluggish), state above 1 MB (save cost grows),
a worst frame above 90 % of the frame time.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("fps", "input_delay_frames", "max_rtt_ms", "max_prediction_frames", "step_ms",
            "save_ms", "load_ms", "render_ms")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise InputError("the plan must be a JSON object")
    for key in REQUIRED:
        value = plan.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise InputError(f"{key} must be a number >= 0")
    if plan["fps"] <= 0:
        raise InputError("fps must be above 0")
    return plan


def check(plan: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    frame_ms = 1000 / plan["fps"]
    one_way_frames = math.ceil(plan["max_rtt_ms"] / 2 / frame_ms)
    rollback = max(0, one_way_frames - int(plan["input_delay_frames"]))
    per_frame = plan["step_ms"] + plan["save_ms"]
    worst = plan["load_ms"] + rollback * per_frame + per_frame + plan["render_ms"]
    if rollback > plan["max_prediction_frames"]:
        problems.append(f"worst rollback is {rollback} frames, over the "
                        f"{plan['max_prediction_frames']}-frame prediction window: the game "
                        "stalls at the supported ping")
    if worst > frame_ms:
        problems.append(f"worst frame costs {worst:.2f} ms, over the {frame_ms:.2f} ms frame: "
                        "speed up step or save, or raise input delay")
    elif worst > frame_ms * 0.9:
        warnings.append("worst frame uses over 90 % of the frame time")
    if plan["input_delay_frames"] > 4:
        warnings.append("input delay above 4 frames feels sluggish")
    if plan.get("state_bytes", 0) > 1_000_000:
        warnings.append("game state above 1 MB: saving it every frame gets expensive")
    max_rtt_ok = 2 * frame_ms * (plan["input_delay_frames"] + plan["max_prediction_frames"])
    data = {"frame_ms": round(frame_ms, 3), "one_way_frames": one_way_frames,
            "worst_rollback_frames": rollback, "worst_frame_ms": round(worst, 3),
            "max_rtt_without_stall_ms": round(max_rtt_ok, 1)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a rollback netcode budget.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("plan", help="rollback.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.plan)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Worst rollback ({data['worst_rollback_frames']} frames) fits the frame."
                   if ok else f"{len(problems)} rollback budget problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            print(f"  {key}: {value}")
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
