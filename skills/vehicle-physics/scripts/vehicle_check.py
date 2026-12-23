#!/usr/bin/env python3
"""Check a vehicle setup: suspension frequency and damping, rollover, step size, tunnelling.

    vehicle_check.py vehicle.json [--json]

The file (see assets/vehicle.json) gives mass (kg), wheelbase, track and centre of mass height
(m), the centre of mass distance behind the front axle (m), spring rates (N/m) and damper rates
(N s/m) per axle, tyre friction, the physics tick (Hz), top speed (km/h) and `feel` (arcade,
simcade or sim).

Per axle, the corner mass is the axle load divided by two; natural frequency
f = sqrt(k / m) / 2 pi and damping ratio z = c / (2 sqrt(k m)). The check fails when:
- f is outside the feel's range (simcade 1.0-3.0 Hz; arcade, which covers karts, and
  sim 1.0-5.0 Hz);
- z is under 0.1 (bounces) or over 1.0 (overdamped, harsh);
- omega x dt is over 0.5 at the physics tick (the spring is too stiff for the step);
- the static stability factor track / (2 h) is at or under the tyre friction (rolls over before
  it slides);
- the car moves more than 1 m per physics step at top speed (wheels and thin colliders tunnel).

Warning: rear frequency not above front (pitches on bumps).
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

NUMBERS = ("mass_kg", "wheelbase_m", "track_m", "cg_height_m", "cg_behind_front_m",
           "tire_mu", "physics_hz", "max_speed_kmh")
FREQ_RANGE = {"arcade": (1.0, 5.0), "simcade": (1.0, 3.0), "sim": (1.0, 5.0)}
OMEGA_DT_MAX = 0.5  # common practice for semi-implicit spring integration
STEP_MAX_M = 1.0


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
        car = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(car, dict):
        raise InputError("the vehicle file must be a JSON object")
    for key in NUMBERS:
        positive(car.get(key), key)
    for group in ("springs_n_per_m", "dampers_ns_per_m"):
        axles = car.get(group)
        if not isinstance(axles, dict):
            raise InputError(f"{group} needs front and rear")
        for axle in ("front", "rear"):
            positive(axles.get(axle), f"{group}.{axle}")
    if car.get("feel", "arcade") not in FREQ_RANGE:
        raise InputError(f"feel must be one of {', '.join(FREQ_RANGE)}")
    if car["cg_behind_front_m"] >= car["wheelbase_m"]:
        raise InputError("cg_behind_front_m must be less than the wheelbase")
    return car


def check(car: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    low, high = FREQ_RANGE[car.get("feel", "arcade")]
    dt = 1 / car["physics_hz"]
    rear_share = car["cg_behind_front_m"] / car["wheelbase_m"]
    corner = {"front": car["mass_kg"] * (1 - rear_share) / 2,
              "rear": car["mass_kg"] * rear_share / 2}
    axles = {}
    for axle, mass in corner.items():
        k = car["springs_n_per_m"][axle]
        c = car["dampers_ns_per_m"][axle]
        omega = math.sqrt(k / mass)
        freq = omega / (2 * math.pi)
        zeta = c / (2 * math.sqrt(k * mass))
        axles[axle] = {"corner_kg": round(mass, 1), "frequency_hz": round(freq, 2),
                       "damping_ratio": round(zeta, 2), "omega_dt": round(omega * dt, 3)}
        if not low <= freq <= high:
            problems.append(f"{axle} ride frequency {freq:.2f} Hz is outside {low}-{high} Hz")
        if zeta < 0.1:
            problems.append(f"{axle} damping ratio {zeta:.2f} is under 0.1: it bounces")
        elif zeta > 1.0:
            problems.append(f"{axle} damping ratio {zeta:.2f} is over 1.0: overdamped and harsh")
        if omega * dt > OMEGA_DT_MAX:
            problems.append(f"{axle} spring is too stiff for {car['physics_hz']} Hz "
                            f"(omega x dt = {omega * dt:.2f} > {OMEGA_DT_MAX})")
    if axles["rear"]["frequency_hz"] <= axles["front"]["frequency_hz"]:
        warnings.append("rear ride frequency is not above the front: the car pitches on bumps")
    ssf = car["track_m"] / (2 * car["cg_height_m"])
    if ssf <= car["tire_mu"]:
        problems.append(f"static stability factor {ssf:.2f} is at or under tyre friction "
                        f"{car['tire_mu']}: it rolls over before it slides; lower the centre "
                        "of mass or widen the track")
    step_m = car["max_speed_kmh"] / 3.6 * dt
    if step_m > STEP_MAX_M:
        problems.append(f"{step_m:.2f} m per physics step at top speed: raise the tick or use "
                        "continuous collision")
    data = {"axles": axles, "static_stability_factor": round(ssf, 2),
            "max_lateral_g": round(min(ssf, car["tire_mu"]), 2),
            "metres_per_step": round(step_m, 3)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a vehicle physics setup.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("vehicle", help="vehicle.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.vehicle)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Vehicle setup holds." if ok else f"{len(problems)} vehicle setup problem(s)."
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for axle, row in data.get("axles", {}).items():
            print(f"  {axle}: {row['frequency_hz']} Hz, damping {row['damping_ratio']}")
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
