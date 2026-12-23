#!/usr/bin/env python3
"""Check a Gerstner wave set (assets/waves.json) before it goes into a water shader.

Each wave has `direction` [x, z], `wavelength` (metres), `amplitude` (metres) and an optional
`steepness` Q in 0-1 (how far crests pinch sideways; GPU Gems 1, chapter 1). With wave number
k = 2π / wavelength, the check fails when:
- the sum of Q·k·A over all waves exceeds 1: the surface folds over itself and crests form
  loops (GPU Gems 1, chapter 1, the Q limit);
- a wave has a non-positive wavelength or amplitude, or a zero direction;
- the mesh is too coarse: fewer than `--min-verts` vertices per shortest wavelength (2 is the
  sampling limit; 4 is common practice so crests keep their shape);
- a wave's `speed` is given and is more than 25 % off deep-water dispersion c = sqrt(g·L/2π)
  (long and short waves moving at one speed reads as a scrolling texture, common practice).

Warnings: a single wave steeper than k·A = 0.44 (beyond the Stokes limit for a real wave,
H/L ≈ 0.142), repeated wavelengths, or all directions within 30 degrees (the tiling shows).

Prints each wave's deep-water speed and period, so the shader can use them.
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

G = 9.81
STOKES_KA = math.pi * 0.142  # k·A at H/L = 0.142 (A = H/2): about 0.446
SPEED_TOLERANCE = 0.25


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("waves"), list) or not data["waves"]:
        raise InputError("waves file must be an object with a non-empty 'waves' list")
    return data


def _number(wave: dict, key: str, index: int, default=None) -> float:
    value = wave.get(key, default)
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise InputError(f"wave {index}: '{key}' must be a number")
    return float(value)


def check(data: dict, min_verts: float) -> tuple[list[dict], list[str], list[str]]:
    problems, warnings, report = [], [], []
    fold = 0.0
    angles = []
    for i, wave in enumerate(data["waves"]):
        if not isinstance(wave, dict):
            raise InputError(f"wave {i} must be an object")
        length = _number(wave, "wavelength", i)
        amp = _number(wave, "amplitude", i)
        q = _number(wave, "steepness", i, 1.0)
        d = wave.get("direction")
        if (not isinstance(d, list) or len(d) != 2
                or not all(isinstance(v, (int, float)) for v in d)):
            raise InputError(f"wave {i}: 'direction' must be [x, z]")
        if length <= 0 or amp <= 0:
            problems.append(f"wave {i}: wavelength and amplitude must be above 0")
            continue
        if math.hypot(*d) == 0:
            problems.append(f"wave {i}: direction is zero")
            continue
        if not 0 <= q <= 1:
            problems.append(f"wave {i}: steepness {q} must be in 0-1")
        k = 2 * math.pi / length
        ka = k * amp
        fold += q * ka
        speed = math.sqrt(G * length / (2 * math.pi))
        angles.append(math.degrees(math.atan2(d[1], d[0])) % 360)
        if ka > STOKES_KA:
            warnings.append(f"wave {i}: k·A = {ka:.2f} is past the Stokes limit "
                            f"({STOKES_KA:.2f}); real waves break before this")
        given = wave.get("speed")
        if isinstance(given, (int, float)) and abs(given - speed) > SPEED_TOLERANCE * speed:
            problems.append(f"wave {i}: speed {given} m/s is far from deep-water {speed:.2f} "
                            "m/s; derive speed from wavelength")
        report.append({"wave": i, "k": round(k, 4), "k_a": round(ka, 4),
                       "speed_m_s": round(speed, 3), "period_s": round(length / speed, 3)})
    if fold > 1:
        problems.append(f"sum of Q·k·A is {fold:.2f} (max 1): crests fold into loops; lower "
                        "steepness or amplitude")
    lengths = [w.get("wavelength") for w in data["waves"] if isinstance(w, dict)]
    if len(set(lengths)) < len(lengths):
        warnings.append("repeated wavelengths: the pattern repeats visibly; vary them")
    if len(angles) >= 3:
        spread = max(min(abs(a - b), 360 - abs(a - b)) for a in angles for b in angles)
        if spread < 30:
            warnings.append(f"all directions lie within {spread:.0f} degrees; spread them so "
                            "the tiling does not show")
    spacing = data.get("mesh_spacing")
    good = [w for w in data["waves"] if isinstance(w, dict) and _number(w, "wavelength", 0) > 0]
    if isinstance(spacing, (int, float)) and spacing > 0 and good:
        shortest = min(float(w["wavelength"]) for w in good)
        per = shortest / spacing
        if per < min_verts:
            problems.append(f"mesh spacing {spacing} m gives {per:.1f} vertices per shortest "
                            f"wavelength ({shortest} m); need {min_verts} or more, or move "
                            "short waves into the normal map")
    return report, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a Gerstner wave set JSON.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("waves", help="waves.json")
    parser.add_argument("--min-verts", type=float, default=4.0,
                        help="vertices per shortest wavelength (default 4)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        report, problems, warnings = check(load(Path(args.waves)), args.min_verts)
    except InputError as exc:
        report, problems, warnings, code, ok, summary = [], [], [], 2, False, str(exc)
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{len(report)} waves, no folding." if ok
                   else f"{len(problems)} wave problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary,
                          "data": {"waves": report, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for w in report:
            print(f"  wave {w['wave']}: {w['speed_m_s']} m/s, period {w['period_s']} s, "
                  f"k·A {w['k_a']}")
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
