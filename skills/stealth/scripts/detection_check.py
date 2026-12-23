#!/usr/bin/env python3
"""Turn stealth perception numbers into time to detect and check fairness targets.

    detection_check.py stealth.json [--json]

The file (see assets/stealth.json) gives `vision` (`range_m`, `fov_deg`, `peripheral_fov_deg`,
`peripheral_factor`), `light` (level -> factor, e.g. lit 1.0, dim 0.5, dark 0.1), `stance`
(stance -> factor), `fill_per_s` (suspicion added per second at full visibility),
`detect_at` (suspicion that means detected, e.g. 1.0), `min_visibility` (below this the guard
notices nothing) and `targets`:
- `min_close_detect_s` at `close_m` in the brightest light, the most visible stance, in the
  main cone (players need time to react);
- `safe` cases ({light, stance, distance_m}) that must never be detected in the main cone;
- `unsafe` cases that must be detected within `max_unsafe_detect_s`.

Visibility = light x stance x (1 - distance / range), 0 beyond range; in the peripheral cone it
is multiplied by peripheral_factor. Time to detect = detect_at / (fill_per_s x visibility),
or never when visibility is below min_visibility.
The check fails when any target is missed. Prints a table per light and stance at 2, 5, 10
and 15 m.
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

DISTANCES = (2, 5, 10, 15)


class InputError(Exception):
    pass


def positive(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"{name} must be a number above 0")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("the file must be a JSON object")
    vision = data.get("vision")
    if not isinstance(vision, dict):
        raise InputError("vision is required")
    positive(vision.get("range_m"), "vision.range_m")
    for key in ("light", "stance"):
        table = data.get(key)
        if not isinstance(table, dict) or not table or not all(
                isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0
                for v in table.values()):
            raise InputError(f"{key} must map names to factors >= 0")
    positive(data.get("fill_per_s"), "fill_per_s")
    positive(data.get("detect_at"), "detect_at")
    if not isinstance(data.get("targets"), dict):
        raise InputError("targets is required")
    return data


def visibility(data: dict, light: str, stance: str, distance: float, peripheral=False):
    if light not in data["light"] or stance not in data["stance"]:
        raise InputError(f"unknown light {light!r} or stance {stance!r}")
    rng = data["vision"]["range_m"]
    falloff = max(0.0, 1 - distance / rng)
    value = data["light"][light] * data["stance"][stance] * falloff
    if peripheral:
        value *= data["vision"].get("peripheral_factor", 0.25)
    return value


def detect_time(data: dict, vis: float) -> float:
    if vis <= 0 or vis < data.get("min_visibility", 0):
        return math.inf
    return data["detect_at"] / (data["fill_per_s"] * vis)


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    targets = data["targets"]
    brightest = max(data["light"], key=data["light"].get)
    boldest = max(data["stance"], key=data["stance"].get)
    close = targets.get("close_m", 2)
    t_close = detect_time(data, visibility(data, brightest, boldest, close))
    minimum = targets.get("min_close_detect_s", 0.5)
    if t_close < minimum:
        problems.append(f"{boldest} in {brightest} light at {close} m is detected in "
                        f"{t_close:.2f} s, under {minimum} s")
    for case in targets.get("safe", []):
        t = detect_time(data, visibility(data, case["light"], case["stance"],
                                         case["distance_m"]))
        if t != math.inf:
            problems.append(f"safe case {case['stance']} in {case['light']} at "
                            f"{case['distance_m']} m is detected in {t:.1f} s")
    limit = targets.get("max_unsafe_detect_s", 3)
    for case in targets.get("unsafe", []):
        t = detect_time(data, visibility(data, case["light"], case["stance"],
                                         case["distance_m"]))
        if t > limit:
            problems.append(f"unsafe case {case['stance']} in {case['light']} at "
                            f"{case['distance_m']} m takes {t:.1f} s (over {limit} s)")
    table = {}
    for light in data["light"]:
        for stance in data["stance"]:
            times = [detect_time(data, visibility(data, light, stance, d)) for d in DISTANCES]
            table[f"{light}/{stance}"] = [None if t == math.inf else round(t, 2) for t in times]
    peripheral = detect_time(data, visibility(data, brightest, boldest, close, True))
    if peripheral <= t_close * 1.5:
        warnings.append("peripheral vision is nearly as fast as the main cone")
    return {"distances_m": list(DISTANCES), "seconds_to_detect": table,
            "close_detect_s": round(t_close, 2)}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check stealth detection timing.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("perception", help="stealth.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.perception)))
    except (InputError, OSError, KeyError, TypeError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, f"bad input: {exc}", {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Detection is fair: time to react up close, darkness is safe." if ok
                   else f"{len(problems)} detection problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, times in data.get("seconds_to_detect", {}).items():
            cells = ["never" if t is None else f"{t}s" for t in times]
            print(f"  {key}: " + ", ".join(f"{d} m {c}" for d, c in zip(DISTANCES, cells,
                                                                       strict=False)))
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
