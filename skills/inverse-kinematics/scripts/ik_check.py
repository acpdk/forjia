#!/usr/bin/env python3
"""Check that a two-bone leg can reach the level's steps and slopes with foot IK.

    ik_check.py ik.json [--json]

The file (see assets/ik.json) gives thigh and shin lengths and the hip height when standing
(all m), the knee flexion limit (degrees from straight), the pelvis drop limit (m), the ankle
limit (degrees), the largest step (m), the steepest walkable slope (degrees) and the stride
(m, horizontal distance between the feet while walking; default 0.6 x leg length).

The capsule rests on the higher contact, so the lower foot must reach down by the worst height
difference h = max(step, stride x tan(slope)). The pelvis drops by
max(0, standing distance + h - 0.99 x leg length); then the higher leg's hip-to-foot distance
is the standing distance minus the drop. The check fails when:
- the hip height is not below the leg length (input error);
- the needed pelvis drop exceeds the limit (the foot cannot reach the lower step);
- the higher leg would need more knee bend than the flexion limit.

Warning: the slope is steeper than the ankle limit (the foot cannot lie flat on it).
Knee interior angle = acos((a^2 + b^2 - d^2) / (2ab)); reported per case.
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

KEYS = ("thigh_m", "shin_m", "hip_height_m", "knee_flex_limit_deg", "pelvis_drop_limit_m",
        "ankle_limit_deg", "max_step_m", "max_slope_deg")
REACH = 0.99  # keep the leg just short of straight so the knee never snaps


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        leg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(leg, dict):
        raise InputError("the file must be a JSON object")
    for key in KEYS:
        value = leg.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise InputError(f"{key} must be a number >= 0")
    if leg["thigh_m"] <= 0 or leg["shin_m"] <= 0:
        raise InputError("thigh_m and shin_m must be above 0")
    if leg["hip_height_m"] >= leg["thigh_m"] + leg["shin_m"]:
        raise InputError("hip_height_m must be below the leg length (a straight leg pops)")
    if not 0 < leg["knee_flex_limit_deg"] < 180 or leg["max_slope_deg"] >= 90:
        raise InputError("knee_flex_limit_deg must be in 0-180 and max_slope_deg under 90")
    return leg


def knee_flex(a: float, b: float, d: float) -> float:
    """Knee flexion in degrees from straight for hip-to-foot distance d."""
    cos_inner = (a * a + b * b - d * d) / (2 * a * b)
    inner = math.degrees(math.acos(max(-1.0, min(1.0, cos_inner))))
    return 180 - inner


def check(leg: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    a, b, d0 = leg["thigh_m"], leg["shin_m"], leg["hip_height_m"]
    length = a + b
    stride = leg.get("stride_m", 0.6 * length)
    slope_rise = stride * math.tan(math.radians(leg["max_slope_deg"]))
    rise = max(leg["max_step_m"], slope_rise)
    drop = max(0.0, d0 + rise - REACH * length)
    high_d = d0 - drop
    high_flex = knee_flex(a, b, high_d)
    if drop > leg["pelvis_drop_limit_m"]:
        problems.append(f"lower foot needs a {drop:.3f} m pelvis drop, over the "
                        f"{leg['pelvis_drop_limit_m']} m limit")
    if high_flex > leg["knee_flex_limit_deg"]:
        problems.append(f"higher knee needs {high_flex:.0f} degrees of bend, over the "
                        f"{leg['knee_flex_limit_deg']} degree limit")
    if leg["max_slope_deg"] > leg["ankle_limit_deg"]:
        warnings.append(f"slope {leg['max_slope_deg']} degrees is steeper than the ankle "
                        f"limit {leg['ankle_limit_deg']}: feet will not lie flat")
    data = {"leg_length_m": round(length, 3), "worst_rise_m": round(rise, 3),
            "slope_rise_m": round(slope_rise, 3), "pelvis_drop_m": round(drop, 3),
            "standing_knee_deg": round(knee_flex(a, b, d0), 1),
            "high_knee_deg": round(high_flex, 1)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check two-bone leg IK reach.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("leg", help="ik.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.leg)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Legs reach every step and slope." if ok
                   else f"{len(problems)} leg IK problem(s).")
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
