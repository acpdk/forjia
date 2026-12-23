#!/usr/bin/env python3
"""Check a raymarched effect's settings (assets/raymarch.json) against its device budgets.

The file records the march settings and, per device, the resolution, render scale and frame
budget the effect may use. The check fails when:
- `max_steps` is missing or outside 16-512, or `max_distance` is missing or not positive
  (a march without both caps can run unbounded per pixel);
- the hit epsilon is fixed (`epsilon_mode: "absolute"`) while `max_distance` is more than
  100,000 epsilons: far hits then cost every step and still band; scale epsilon with
  distance (`"relative"`, epsilon · t), common practice;
- the step scale (`step_scale`, the fraction of the distance bound taken per step) is above 1:
  sphere tracing is only safe when each step is at most the true distance (Hart 1996);
- no `on_exhaust` is given: what a pixel shows when it runs out of steps must be chosen
  ("miss" shows sky, "hit" shades the last point, common practice);
- a device's worst-case SDF evaluations per frame (pixels x render_scale^2 x max_steps)
  exceed that device's `max_evaluations`.

Warnings: render_scale 1.0 on a `mobile` device, a device with no `max_evaluations`, and
`shadow_steps` above `max_steps`.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STEP_RANGE = (16, 512)


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("raymarch settings must be a JSON object")
    return data


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def resolution(text, device: str) -> int:
    try:
        w, h = (int(v) for v in str(text).lower().split("x"))
    except ValueError as exc:
        raise InputError(f"{device}: resolution must look like 1920x1080") from exc
    return w * h


def check(spec: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    steps = spec.get("max_steps")
    if not isinstance(steps, int) or not STEP_RANGE[0] <= steps <= STEP_RANGE[1]:
        problems.append(f"max_steps must be a whole number in {STEP_RANGE[0]}-{STEP_RANGE[1]}")
        steps = None
    far = spec.get("max_distance")
    if not _num(far) or far <= 0:
        problems.append("max_distance must be a positive number")
        far = None
    eps = spec.get("epsilon")
    if not _num(eps) or eps <= 0:
        problems.append("epsilon must be a positive number")
    elif far and spec.get("epsilon_mode", "relative") == "absolute" and far / eps > 1e5:
        problems.append(f"a fixed epsilon of {eps} over {far} units makes far hits cost every "
                        "step; use epsilon_mode 'relative' (epsilon times distance)")
    scale = spec.get("step_scale", 1.0)
    if not _num(scale) or not 0 < scale <= 1:
        problems.append("step_scale must be in (0, 1]; over 1 overshoots thin surfaces")
    if spec.get("on_exhaust") not in ("miss", "hit"):
        problems.append("on_exhaust must be 'miss' or 'hit': say what a pixel shows when it "
                        "runs out of steps")
    shadow = spec.get("shadow_steps")
    if steps and isinstance(shadow, int) and shadow > steps:
        warnings.append("shadow_steps exceeds max_steps; shadows rarely need more")
    devices = spec.get("devices", {})
    if not isinstance(devices, dict) or not devices:
        raise InputError("'devices' must name at least one device with its resolution")
    report = {}
    for name, device in devices.items():
        if not isinstance(device, dict):
            raise InputError(f"device {name!r} must be an object")
        pixels = resolution(device.get("resolution"), name)
        render_scale = device.get("render_scale", 1.0)
        if not _num(render_scale) or not 0 < render_scale <= 1:
            problems.append(f"{name}: render_scale must be in (0, 1]")
            continue
        if name.startswith("mobile") and render_scale >= 1:
            warnings.append(f"{name}: full-resolution raymarching on a phone; start at 0.5")
        worst = round(pixels * render_scale ** 2 * (steps or 0))
        report[name] = {"pixels": pixels, "render_scale": render_scale,
                        "worst_evaluations": worst}
        cap = device.get("max_evaluations")
        if not _num(cap):
            warnings.append(f"{name}: no max_evaluations; measure the effect and record one")
        elif steps and worst > cap:
            problems.append(f"{name}: worst case {worst:,} SDF evaluations per frame exceeds "
                            f"{int(cap):,}; lower render_scale or max_steps")
    return report, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check raymarch settings JSON.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("spec", help="raymarch.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        report, problems, warnings = check(load(Path(args.spec)))
    except InputError as exc:
        report, problems, warnings, ok, code, summary = {}, [], [], False, 2, str(exc)
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Raymarch settings are bounded and within each device budget." if ok
                   else f"{len(problems)} raymarch problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary,
                          "data": {"devices": report, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for name, row in report.items():
            print(f"  {name}: {row['worst_evaluations']:,} worst-case evaluations per frame")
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
