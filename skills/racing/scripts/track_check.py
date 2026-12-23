#!/usr/bin/env python3
"""Check a closed race track centreline: corners, width, crossings, checkpoints, lap estimate.

    track_check.py track.json [--json]

The track (see assets/track.json) gives `points` ([x, y] in metres, a closed loop: the last
point joins the first), `width_m` (a number or one per point), `mu` (tyre grip), `top_speed_kmh`,
`min_turn_radius_m` (the car's tightest turn at low speed), `min_width_m` and `checkpoints`
(indices into points, in race order).

Each point's corner radius is the circumradius of it and its neighbours; corner speed
v = sqrt(mu x 9.81 x r), capped at top speed. The lap estimate takes each segment at the lower
of the two ends' speeds (no acceleration limits, so it is a lower bound). The check fails when:
- a corner is tighter than min_turn_radius_m;
- the track is narrower than min_width_m somewhere;
- two non-adjacent segments cross (unless `"crossing_allowed": true` for a bridge);
- checkpoints are not in increasing order, or any gap between checkpoints (around the loop) is
  over a quarter of the lap length (shortcuts can skip it).

Warnings: fewer than 3 corners slower than 70 % of top speed (little braking), fewer than
8 points.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

G = 9.81


class InputError(Exception):
    pass


def number(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"{name} must be a number above 0")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        track = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(track, dict):
        raise InputError("the track must be a JSON object")
    points = track.get("points")
    if not isinstance(points, list) or len(points) < 3 or not all(
            isinstance(p, list) and len(p) == 2 and all(
                isinstance(v, (int, float)) and not isinstance(v, bool) for v in p)
            for p in points):
        raise InputError("points must be a list of at least 3 [x, y] pairs")
    for key in ("mu", "top_speed_kmh", "min_turn_radius_m", "min_width_m"):
        number(track.get(key), key)
    width = track.get("width_m")
    widths = width if isinstance(width, list) else [width] * len(points)
    if len(widths) != len(points):
        raise InputError("width_m must be a number or one per point")
    track["_widths"] = [number(w, "width_m") for w in widths]
    cps = track.get("checkpoints", [])
    if not isinstance(cps, list) or not all(isinstance(c, int) and 0 <= c < len(points)
                                            for c in cps):
        raise InputError("checkpoints must be point indices")
    return track


def radius(a, b, c) -> float:
    ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
    area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return math.inf if area2 < 1e-9 else ab * bc * ca / (2 * area2)


def crosses(p1, p2, p3, p4) -> bool:
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    return d1 * d2 < 0 and d3 * d4 < 0


def check(track: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    pts = track["points"]
    n = len(pts)
    top = track["top_speed_kmh"] / 3.6
    seg = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    length = sum(seg)
    radii = [radius(pts[i - 1], pts[i], pts[(i + 1) % n]) for i in range(n)]
    speeds = [min(top, math.sqrt(track["mu"] * G * r)) if r != math.inf else top for r in radii]
    for i, r in enumerate(radii):
        if r < track["min_turn_radius_m"]:
            problems.append(f"point {i}: corner radius {r:.1f} m is tighter than the car's "
                            f"{track['min_turn_radius_m']} m")
    for i, w in enumerate(track["_widths"]):
        if w < track["min_width_m"]:
            problems.append(f"point {i}: width {w} m is under {track['min_width_m']} m")
    if not track.get("crossing_allowed"):
        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                if crosses(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                    problems.append(f"segments {i} and {j} cross")
    cps = track.get("checkpoints", [])
    if cps:
        if cps != sorted(cps) or len(set(cps)) != len(cps):
            problems.append("checkpoints are not in increasing point order")
        else:
            cum = [0.0]
            for s in seg:
                cum.append(cum[-1] + s)
            stops = [cum[c] for c in cps]
            gaps = [b - a for a, b in itertools.pairwise(stops)]
            gaps.append(length - stops[-1] + stops[0])
            worst = max(gaps)
            if worst > length / 4:
                problems.append(f"a checkpoint gap of {worst:.0f} m is over a quarter of the "
                                f"{length:.0f} m lap")
    else:
        problems.append("no checkpoints")
    slow = sum(1 for i, v in enumerate(speeds)
               if v < 0.7 * top and speeds[i - 1] >= v <= speeds[(i + 1) % n])
    if slow < 3:
        warnings.append(f"only {slow} slow corner(s): little braking and overtaking")
    if n < 8:
        warnings.append("fewer than 8 points: corners are poorly described")
    lap_s = sum(s / max(min(speeds[i], speeds[(i + 1) % n]), 0.1) for i, s in enumerate(seg))
    data = {"length_m": round(length, 1), "min_radius_m": round(min(radii), 1),
            "slowest_corner_kmh": round(min(speeds) * 3.6, 1),
            "lap_estimate_s": round(lap_s, 1), "slow_corners": slow}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a race track centreline.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("track", help="track.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.track)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Track holds: {data['length_m']} m, lap about {data['lap_estimate_s']} s."
                   if ok else f"{len(problems)} track problem(s).")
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
