#!/usr/bin/env python3
"""Check a game-feel spec: input buffer, coyote time, feedback tiers, hit-stop and options.

Reads the JSON written from assets/feel-spec.json. Windows are counted in fixed simulation
steps (`tick_hz` per second), because a step count is testable and a millisecond timer is not.

Checks:
- input buffer is on, and 4-8 steps at 60 Hz (the same time at other tick rates);
- coyote time, when present, is 3-8 steps at 60 Hz (common practice);
- effects run in simulation time; when an event shakes the view (trauma above 0 or a shake
  channel) the shake slider option is true, and when one flashes the reduce-flash option is;
- every event has a tier (small, medium, large); hit-stop grows with the tier, small events have
  none and no stop exceeds 150 ms; trauma is within 0..1;
- medium and large events use two or more channels, one of them not visual (sfx or rumble),
  so the outcome still reads with shake and flashes reduced.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TIERS = ("small", "medium", "large")
TRAUMA = {"small": (0.0, 0.2), "medium": (0.3, 0.5), "large": (0.7, 1.0)}
NON_VISUAL = {"sfx", "rumble", "haptics", "voice"}
BUFFER_STEPS_60 = (4, 8)
COYOTE_STEPS_60 = (3, 8)
MAX_HITSTOP_MS = 150


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(spec, dict) or "events" not in spec:
        raise InputError("The feel spec needs 'events'.")
    return spec


def window(steps: float, tick: float, bounds: tuple[int, int]) -> tuple[bool, float]:
    """True when `steps` at `tick` Hz covers the same time as `bounds` steps at 60 Hz."""
    ms = steps * 1000.0 / tick
    low, high = (b * 1000.0 / 60 for b in bounds)
    return low - 0.5 <= ms <= high + 0.5, ms


def comfort_problems(spec: dict) -> tuple[list[str], list[str]]:
    """Problems and warnings: an option is asked for only when an event needs it, and only `true`
    says the game has it."""
    options = spec.get("options") or {}
    uses = {word: [e.get("event", "?") for e in spec["events"]
                   if any(word in c.lower() for c in e.get("channels", []))
                   or (word == "shake" and float(e.get("trauma", 0)) > 0)]
            for word in ("shake", "flash", "zoom")}
    problems = [f"options.{key} is not true, but {', '.join(uses[word])} "
                f"{'shakes the view' if word == 'shake' else 'flashes'}: the game needs a {label}"
                for word, key, label in (("shake", "shake_slider", "screen-shake slider 0-1"),
                                         ("flash", "reduce_flash", "reduce-flashing option"))
                if uses[word] and options.get(key) is not True]
    moves = uses["shake"] + uses["zoom"]
    warnings = [f"no reduce-camera-motion option, but {', '.join(dict.fromkeys(moves))} moves the "
                "camera"] if moves and options.get("reduce_motion") is not True else []
    return problems, warnings


def check(spec: dict) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    tick = float(spec.get("tick_hz", 60))
    if tick <= 0:
        raise InputError("tick_hz must be positive.")
    buffer = float(spec.get("input_buffer_steps", 0))
    if buffer <= 0:
        problems.append("input buffer is off; presses a few steps early will be dropped")
    else:
        fits, ms = window(buffer, tick, BUFFER_STEPS_60)
        if not fits:
            warnings.append(f"input buffer is {buffer:g} steps ({ms:.0f} ms); the usual range "
                            "is 4-8 steps at 60 Hz")
    if "coyote_steps" in spec:
        fits, ms = window(float(spec["coyote_steps"]), tick, COYOTE_STEPS_60)
        if not fits:
            warnings.append(f"coyote time is {spec['coyote_steps']} steps ({ms:.0f} ms); "
                            "common practice is 3-8 steps at 60 Hz")
    if spec.get("effects_time") != "simulation":
        problems.append("effects_time must be 'simulation': count effect durations in fixed "
                        "steps, not wall-clock timers or scaled delta")
    missing, no_motion = comfort_problems(spec)
    problems += missing
    warnings += no_motion

    by_tier: dict[str, list[float]] = {t: [] for t in TIERS}
    rows = []
    for event in spec["events"]:
        name, tier = event.get("event", "?"), event.get("tier")
        if tier not in TIERS:
            problems.append(f"{name}: tier '{tier}' is not small, medium or large")
            continue
        stop = float(event.get("hitstop_ms", 0))
        trauma = float(event.get("trauma", 0))
        channels = {c.lower() for c in event.get("channels", [])}
        by_tier[tier].append(stop)
        if stop > MAX_HITSTOP_MS:
            problems.append(f"{name}: hit-stop {stop:g} ms exceeds {MAX_HITSTOP_MS} ms and reads "
                            "as lag")
        if tier == "small" and stop > 0:
            warnings.append(f"{name}: small events usually have no hit-stop")
        if not 0 <= trauma <= 1:
            problems.append(f"{name}: trauma {trauma:g} is outside 0..1")
        elif trauma:  # an event that does not shake the view is a choice, not a fault
            low, high = TRAUMA[tier]
            if not low <= trauma <= high:
                warnings.append(f"{name}: trauma {trauma:g} is outside the {tier} range "
                                f"{low:g}-{high:g}")
        if tier != "small":
            if len(channels) < 2:
                problems.append(f"{name}: {tier} events need two or more feedback channels")
            if not channels & NON_VISUAL:
                problems.append(f"{name}: no sound or rumble channel; the hit will not read "
                                "with shake and flashes reduced")
        rows.append({"event": name, "tier": tier, "hitstop_ms": stop,
                     "hitstop_steps": round(stop * tick / 1000.0), "trauma": trauma,
                     "channels": sorted(channels)})
    for lower, upper in itertools.pairwise(TIERS):
        if by_tier[lower] and by_tier[upper] and max(by_tier[lower]) > min(by_tier[upper]):
            problems.append(f"hit-stop is not proportional: a {lower} event stops longer than "
                            f"a {upper} event")
    return problems, warnings, {"tick_hz": tick, "events": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="feel spec JSON")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(load(Path(args.path)))
    except (InputError, TypeError, ValueError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Feel spec passes: buffer, tiers, hit-stop and comfort options are in place."
               if ok else f"{len(problems)} game-feel problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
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
