#!/usr/bin/env python3
"""Aim at a moving target, with or without gravity, and prove the shot by flying it.

    aim_solver.py aim.json [--json]

The file (see assets/aim.json) gives `tick_rate`, the `gravity` vector (3D with y up: [0, -9.8, 0];
2D with y down, in pixels: [0, 980]), `integration` and `shots`. Each shot has `name`, `speed`,
`shooter`, `target`, `hit_radius` and optionally `target_velocity` (default still),
`gravity_scale` (default 1), `arc` (low, the default, or high) and `max_time_s` (default 5).

A shot fired at velocity V meets the target after t seconds when
V = d / t + u - g t / 2, with d the offset to the target and u the target's velocity. The script
finds the t where |V| equals `speed`: the first one is the low arc, the last one the high arc.
integration:
  semi-implicit  v += g dt, then p += v dt: how the engines' rigid bodies and most hand-written
                 code move. After t seconds the shot has fallen g t (t + dt) / 2, so the solver
                 aims for that.
  exact          the position is computed from the start: p0 + V t + g t^2 / 2.

It then flies each shot tick by tick against the moving target and measures the closest distance.
The check fails when no shot of that speed reaches the target in time (it reports the lowest speed
that does), or when the closest distance is over `hit_radius`.
Warning: the shot moves more than the target's width per tick, so it needs a ray or shape cast.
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

SCAN = 4000  # samples of the flight time; each root is then refined by bisection
MAX_TICKS = 200_000


class InputError(Exception):
    pass


def num(value, name: str, above: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{name} must be a number")
    if above is not None and value <= above:
        raise InputError(f"{name} must be above {above:g}")
    return float(value)


def vector(value, name: str, size: int | None = None) -> list[float]:
    if not isinstance(value, list) or len(value) not in ((2, 3) if size is None else (size,)):
        raise InputError(f"{name} must be a list of {size or '2 or 3'} numbers")
    return [num(v, name) for v in value]


def length(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


def launch_velocity(offset, moving, gravity, t: float, dt: float) -> list[float]:
    """The velocity that meets the target after t seconds. dt is 0 for exact motion."""
    return [d / t + u - g * (t + dt) / 2 for d, u, g in zip(offset, moving, gravity, strict=True)]


def flight_time(offset, moving, gravity, speed, longest, dt, high) -> tuple[float | None, float]:
    """Flight time of the low or high arc, None when out of reach, and the lowest speed that
    reaches the target within `longest`."""
    def over(t: float) -> float:
        return length(launch_velocity(offset, moving, gravity, t, dt)) - speed

    times = [longest * i / SCAN for i in range(1, SCAN + 1)]
    values = [over(t) for t in times]
    lowest = min(values) + speed
    crossings = [i for i in range(1, SCAN) if (values[i - 1] > 0) != (values[i] > 0)]
    if values[0] <= 0:  # closer than one sample: the target is at the muzzle
        crossings.insert(0, 0)
    if not crossings:
        return None, lowest
    i = crossings[-1] if high else crossings[0]
    if i == 0:
        return times[0], lowest
    a, b = times[i - 1], times[i]
    rising = values[i] > 0
    for _ in range(60):
        middle = (a + b) / 2
        if (over(middle) > 0) == rising:
            b = middle
        else:
            a = middle
    return (a + b) / 2, lowest


def closest(shooter, velocity, gravity, target, moving, seconds, dt, exact) -> float:
    """Closest distance between the shot and the target, also between ticks."""
    shot, v = list(shooter), list(velocity)
    gap = [t - s for t, s in zip(target, shot, strict=True)]
    best = length(gap)
    for tick in range(1, math.ceil(seconds / dt) + 2):
        if exact:
            t = tick * dt
            shot = [p + q * t + g * t * t / 2
                    for p, q, g in zip(shooter, velocity, gravity, strict=True)]
        else:
            v = [q + g * dt for q, g in zip(v, gravity, strict=True)]
            shot = [p + q * dt for p, q in zip(shot, v, strict=True)]
        after = [t + u * tick * dt - s for t, u, s in zip(target, moving, shot, strict=True)]
        step = [b - a for a, b in zip(gap, after, strict=True)]
        size = sum(x * x for x in step)
        along = 0.0 if size == 0 else -sum(a * s for a, s in zip(gap, step, strict=True)) / size
        along = max(0.0, min(1.0, along))
        best = min(best, length([a + s * along for a, s in zip(gap, step, strict=True)]))
        gap = after
    return best


def solve(shot: dict, gravity: list[float], dt: float, exact: bool) -> tuple[dict, list, list]:
    name, size = shot["name"], len(gravity)
    speed = num(shot.get("speed"), f"{name}.speed", 0)
    radius = num(shot.get("hit_radius"), f"{name}.hit_radius", 0)
    longest = num(shot.get("max_time_s", 5), f"{name}.max_time_s", 0)
    if longest / dt > MAX_TICKS:
        raise InputError(f"{name}.max_time_s is too long to fly tick by tick")
    arc = shot.get("arc", "low")
    if arc not in ("low", "high"):
        raise InputError(f"{name}.arc must be low or high")
    shooter = vector(shot.get("shooter"), f"{name}.shooter", size)
    target = vector(shot.get("target"), f"{name}.target", size)
    moving = vector(shot.get("target_velocity", [0] * size), f"{name}.target_velocity", size)
    scale = num(shot.get("gravity_scale", 1), f"{name}.gravity_scale")
    pull = [g * scale for g in gravity]
    offset = [t - s for t, s in zip(target, shooter, strict=True)]
    extra = 0.0 if exact else dt
    time, lowest = flight_time(offset, moving, pull, speed, longest, extra, arc == "high")
    row = {"name": name, "reachable": time is not None, "lowest_speed": round(lowest, 3)}
    if time is None:
        return row, [f"{name}: speed {speed:g} never reaches the target within {longest:g} s; "
                     f"it needs at least {lowest:.2f}, or a closer target"], []
    velocity = launch_velocity(offset, moving, pull, time, extra)
    miss = closest(shooter, velocity, pull, target, moving, time, dt, exact)
    straight = [d / (length(offset) or 1) * speed for d in offset]
    naive = closest(shooter, straight, pull, target, moving, time, dt, exact)
    row |= {"time_s": round(time, 4), "velocity": [round(v, 4) for v in velocity],
            "aim_point": [round(t + u * time, 4) for t, u in zip(target, moving, strict=True)],
            "miss": round(miss, 4), "miss_without_prediction": round(naive, 4)}
    problems = [] if miss <= radius else [
        f"{name}: the shot passes {miss:.3f} from the target, over its hit radius {radius:g}"]
    warnings = [] if speed * dt <= 2 * radius else [
        f"{name}: moves {speed * dt:.2f} per tick, more than the target's width {2 * radius:g}; "
        "use a ray or shape cast between ticks (physics-tuning)"]
    return row, problems, warnings


def check(data) -> tuple[list, list, list]:
    if not isinstance(data, dict) or not isinstance(data.get("shots"), list) or not data["shots"]:
        raise InputError("the file needs a non-empty shots list")
    dt = 1 / num(data.get("tick_rate"), "tick_rate", 0)
    gravity = vector(data.get("gravity"), "gravity")
    mode = data.get("integration", "semi-implicit")
    if mode not in ("semi-implicit", "exact"):
        raise InputError("integration must be semi-implicit or exact")
    rows, problems, warnings = [], [], []
    for shot in data["shots"]:
        if not isinstance(shot, dict) or not isinstance(shot.get("name"), str):
            raise InputError("each shot needs a name")
        row, bad, odd = solve(shot, gravity, dt, mode == "exact")
        rows.append(row)
        problems += bad
        warnings += odd
    return rows, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        try:
            data = json.loads(args.file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise InputError(f"{args.file}: not readable as UTF-8 JSON ({exc})") from exc
        rows, problems, warnings = check(data)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}", file=sys.stdout if args.json else sys.stderr)
        return 2
    summary = f"{len(problems)} problem(s) in {len(rows)} shot(s)"
    if args.json:
        print(json.dumps({"ok": not problems, "summary": summary, "warnings": warnings,
                          "data": {"shots": rows, "problems": problems}}, indent=2))
    else:
        for row in rows:
            print(row)
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(line)
        print(summary)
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
