#!/usr/bin/env python3
"""Check an optimisation log: one measured change per entry, honest verdicts, memory soak.

Reads the JSON log described in assets/perf-log-format.md (example: assets/perf-log.json)
and checks that every entry:
- has an id (unique), a date (YYYY-MM-DD), a platform, a tool and one change description;
- names its bottleneck from the fixed list (cpu_game, cpu_render, gpu, memory, io);
- describes a single change (`change` and `changes` together name one change);
- has before and after measurements with median_ms and worst_1pct_ms, at least 10 runs each,
  the same route id and the same build type, and a build type that is not debug or editor;
- has a verdict "keep" or "revert", and never keeps a change that made either number worse.

The optional `soak` section (duration_minutes, memory_start_mb, memory_end_mb,
allowed_growth_pct) fails when memory grew more than the allowed percentage.

Usage: check_perf_log.py LOG.json [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; change descriptions may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

BOTTLENECKS = ("cpu_game", "cpu_render", "gpu", "memory", "io")
VERDICTS = ("keep", "revert")
GOOD_BUILDS = ("release", "shipping", "test", "profile", "development")
BAD_BUILDS = ("debug", "editor")
MAX_BYTES = 50_000_000  # a hand-written report is kilobytes; more is a wrong file
MIN_RUNS = 10  # performance-budgets measuring protocol: ten runs or more
SHORT_SOAK_MINUTES = 10  # performance-budgets: a 10-minute soak catches thermal throttling


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than {MAX_BYTES // 1_000_000} MB; not a report.")
    try:
        log = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(log, dict):
        raise InputError("The log must be a JSON object with an 'entries' list.")
    entries = log.get("entries")
    if not isinstance(entries, list) or not entries:
        raise InputError("'entries' must be a non-empty list.")
    if "soak" in log and not isinstance(log["soak"], dict):
        raise InputError("'soak' must be a JSON object.")
    return log


def number(value) -> float | None:
    """A finite real number, or None (booleans, strings, NaN and infinity are not numbers)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def whole(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def valid_date(value) -> bool:
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_measurement(label: str, side: str, data, problems: list[str]) -> dict | None:
    """Return the usable numbers of one side (before or after), adding problems as found."""
    if not isinstance(data, dict):
        problems.append(f"{label}: '{side}' must be an object with route, build, runs, "
                        "median_ms and worst_1pct_ms")
        return None
    usable = True
    route, build = text(data.get("route")), data.get("build")
    if route is None:
        problems.append(f"{label}: {side}.route must name the benchmark route")
        usable = False
    if not isinstance(build, str) or build.lower() not in GOOD_BUILDS + BAD_BUILDS:
        problems.append(f"{label}: {side}.build must be one of {', '.join(GOOD_BUILDS)}; "
                        f"got {build!r}")
        usable = False
    elif build.lower() in BAD_BUILDS:
        problems.append(f"{label}: {side}.build is '{build}': editor and debug builds distort "
                        "timings; measure a release-like build")
    runs = whole(data.get("runs"))
    if runs is None or runs < MIN_RUNS:
        problems.append(f"{label}: {side}.runs must be a whole number ≥ {MIN_RUNS} "
                        f"(performance-budgets protocol); got {data.get('runs')!r}")
    median, worst = number(data.get("median_ms")), number(data.get("worst_1pct_ms"))
    if median is None or median <= 0:
        problems.append(f"{label}: {side}.median_ms must be a number > 0")
        usable = False
    if worst is None or worst <= 0:
        problems.append(f"{label}: {side}.worst_1pct_ms must be a number > 0")
        usable = False
    if median is not None and worst is not None and 0 < worst < median:
        problems.append(f"{label}: {side}.worst_1pct_ms ({worst:g}) is below median_ms "
                        f"({median:g}); the slowest 1 % cannot be faster than the median")
        usable = False
    if not usable:
        return None
    return {"route": route, "build": build.lower(), "median": median, "worst": worst}


def check_entry(index: int, entry, seen: set[str], problems: list[str],
                warnings: list[str], data: dict) -> None:
    if not isinstance(entry, dict):
        problems.append(f"entries[{index}] must be an object")
        return
    eid = text(entry.get("id"))
    label = f"entry '{eid}'" if eid else f"entries[{index}]"
    if eid is None:
        problems.append(f"{label}: needs a string 'id'")
    elif eid in seen:
        problems.append(f"{label}: id is used twice")
    else:
        seen.add(eid)
    if not valid_date(entry.get("date")):
        problems.append(f"{label}: 'date' must be YYYY-MM-DD; got {entry.get('date')!r}")
    for key in ("platform", "tool"):
        if text(entry.get(key)) is None:
            problems.append(f"{label}: '{key}' must be a non-empty string")
    bottleneck = entry.get("bottleneck")
    if not isinstance(bottleneck, str) or bottleneck not in BOTTLENECKS:
        problems.append(f"{label}: 'bottleneck' must be one of {', '.join(BOTTLENECKS)}; "
                        f"got {bottleneck!r}")
    else:
        data["by_bottleneck"][bottleneck] = data["by_bottleneck"].get(bottleneck, 0) + 1

    changes = entry.get("changes")
    described = [text(entry.get("change"))] if text(entry.get("change")) else []
    if changes is not None:
        if not isinstance(changes, list) or not all(text(c) for c in changes):
            problems.append(f"{label}: 'changes' must be a list of descriptions")
        else:
            described += [text(c) for c in changes if text(c) not in described]
    if len(described) > 1:
        problems.append(f"{label}: {len(described)} changes in one entry; change one thing, "
                        "measure, then log the next change as its own entry")
    elif not described:
        problems.append(f"{label}: 'change' must describe the one thing that changed")

    before = check_measurement(label, "before", entry.get("before"), problems)
    after = check_measurement(label, "after", entry.get("after"), problems)
    verdict = entry.get("verdict")
    if not isinstance(verdict, str) or verdict not in VERDICTS:
        problems.append(f"{label}: 'verdict' must be \"keep\" or \"revert\"; got {verdict!r}")
    else:
        data["kept" if verdict == "keep" else "reverted"] += 1
    if before is None or after is None:
        return
    if before["route"] != after["route"]:
        problems.append(f"{label}: before and after use different routes "
                        f"('{before['route']}' vs '{after['route']}'); compare like with like")
    if before["build"] != after["build"]:
        problems.append(f"{label}: before and after use different build types "
                        f"('{before['build']}' vs '{after['build']}')")
    worse = [name for key, name in (("median", "median"), ("worst", "worst 1 %"))
             if after[key] > before[key]]
    if verdict == "keep" and worse:
        problems.append(f"{label}: verdict is keep but the {' and '.join(worse)} got worse "
                        f"(median {before['median']:g} → {after['median']:g} ms, worst 1 % "
                        f"{before['worst']:g} → {after['worst']:g} ms); revert it")
    if verdict == "revert" and not worse and text(entry.get("notes")) is None:
        warnings.append(f"{label}: an improvement was reverted with no 'notes' saying why "
                        "(for example a visual loss the person rejected)")


def check_soak(soak: dict, problems: list[str], warnings: list[str], data: dict) -> None:
    minutes = number(soak.get("duration_minutes"))
    start, end = number(soak.get("memory_start_mb")), number(soak.get("memory_end_mb"))
    allowed = number(soak.get("allowed_growth_pct"))
    usable = True
    if minutes is None or minutes <= 0:
        problems.append("soak: duration_minutes must be a number > 0")
        usable = False
    elif minutes < SHORT_SOAK_MINUTES:
        warnings.append(f"soak: {minutes:g} minutes is short; thermal throttling and slow "
                        f"leaks often show after {SHORT_SOAK_MINUTES} minutes or more")
    if start is None or start <= 0:
        problems.append("soak: memory_start_mb must be a number > 0")
        usable = False
    if end is None or end < 0:
        problems.append("soak: memory_end_mb must be a number ≥ 0")
        usable = False
    if allowed is None or allowed < 0:
        problems.append("soak: allowed_growth_pct must be a number ≥ 0")
        usable = False
    if not usable:
        return
    growth = (end - start) / start * 100
    data["soak_growth_pct"] = round(growth, 2)
    if growth > allowed:
        problems.append(f"soak: memory grew {growth:.1f} % ({start:g} → {end:g} MB) over "
                        f"{minutes:g} minutes, above the allowed {allowed:g} %; look for a leak")


def check(log: dict) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    data: dict = {"entries": len(log["entries"]), "kept": 0, "reverted": 0,
                  "by_bottleneck": {}, "soak_growth_pct": None}
    seen: set[str] = set()
    for index, entry in enumerate(log["entries"]):
        check_entry(index, entry, seen, problems, warnings, data)
    if "soak" in log:
        check_soak(log["soak"], problems, warnings, data)
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="optimisation log (JSON)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        log = load(Path(args.path))
        problems, warnings, data = check(log)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False)
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"Optimisation log passes: {data['entries']} entries, {data['kept']} kept, "
               f"{data['reverted']} reverted." if ok
               else f"{len(problems)} optimisation-log problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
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
