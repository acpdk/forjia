#!/usr/bin/env python3
"""Check a load report: load-time budgets, cold and warm runs, hitches and storage per platform.

Reads the JSON report described in assets/load-report-format.md (example:
assets/load-report.json) and checks that:
- budgets give time_to_menu_s, time_to_gameplay_s and max_hitch_ms as numbers > 0;
- every platform declares its storage type from a fixed list;
- every platform has at least 3 cold and 3 warm runs (common practice), each with both
  times as numbers > 0, and the median of each start type is within the budget;
- every platform has at least one cold run with "shader_cache_cleared": true, so shader and
  pipeline stutter was measured as a new player sees it;
- every platform has a hitch list; each hitch has a time, a duration in ms and a cause from a
  fixed list; a hitch longer than max_hitch_ms fails unless "loading_screen": true.

With --frames CSV (one frame time in ms per line, or a CSV with a "frame_ms" column), frames
longer than max_hitch_ms are extracted as hitches for one platform (--frames-platform, default
the first). A frame within 0.25 s of a listed hitch is that hitch; any other is added with
cause "unknown" and fails, because nobody classified it.

Usage: check_load_report.py REPORT.json [--frames FRAMES.csv] [--frames-platform ID] [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import statistics
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; platform names may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

BUDGET_KEYS = ("time_to_menu_s", "time_to_gameplay_s", "max_hitch_ms")
TIME_KEYS = ("time_to_menu_s", "time_to_gameplay_s")
STARTS = ("cold", "warm")
MIN_RUNS = 3  # common practice: one run is noise; the median of three resists one outlier
STORAGE = {"nvme_ssd", "sata_ssd", "hdd", "sd_card", "emmc", "external_usb", "console_ssd",
           "optical", "network"}
CAUSES = {"io", "decompression", "shader", "instantiation", "gc", "streaming", "script",
          "unknown"}
MATCH_WINDOW_S = 0.25  # a CSV frame this close to a listed hitch is the same hitch
NOISE_RATIO = 1.25  # common practice: slowest run > 25 % above the median means a noisy setup
MAX_FRAMES = 10_000_000  # about 46 hours at 60 fps; more is a wrong file


class InputError(Exception):
    pass


def number(value) -> float | None:
    """A finite real number, or None (booleans, strings, NaN, infinity and huge ints are not)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def positive(value) -> float | None:
    found = number(value)
    return found if found is not None and found > 0 else None


def label(value) -> str:
    """A short printable form of any JSON value for messages."""
    text = repr(value)
    return text if len(text) <= 40 else text[:37] + "..."


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        report = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(report, dict):
        raise InputError("The report must be a JSON object with 'budgets' and 'platforms'.")
    if not isinstance(report.get("budgets"), dict):
        raise InputError("'budgets' must be a JSON object.")
    platforms = report.get("platforms")
    if not isinstance(platforms, list) or not platforms:
        raise InputError("'platforms' must be a non-empty list.")
    seen: set[str] = set()
    for index, platform in enumerate(platforms):
        if not isinstance(platform, dict) or not isinstance(platform.get("id"), str) \
                or not platform["id"].strip():
            raise InputError(f"platforms[{index}] must be an object with a string 'id'.")
        if platform["id"] in seen:
            raise InputError(f"Duplicate platform id '{platform['id']}'.")
        seen.add(platform["id"])
    return report


def read_frames(path: Path) -> list[float]:
    """Frame times in ms: one number per line, or a CSV with a 'frame_ms' column."""
    if not path.is_file():
        raise InputError(f"Frames file not found: {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as exc:
        raise InputError(f"Cannot read {path} as UTF-8 text: {exc}") from exc
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if not lines:
        raise InputError(f"{path}: no frame times found.")
    column = 0
    header = next(csv.reader([lines[0]]))
    names = [cell.strip().lower() for cell in header]
    if "frame_ms" in names:
        column = names.index("frame_ms")
        lines = lines[1:]
    elif len(names) > 1 or not _is_float(names[0]):
        raise InputError(f"{path}: use one frame time in ms per line, or a 'frame_ms' column.")
    if len(lines) > MAX_FRAMES:
        raise InputError(f"{path}: more than {MAX_FRAMES} frames; split the capture.")
    frames: list[float] = []
    for offset, row in enumerate(csv.reader(io.StringIO("\n".join(lines)))):
        cell = row[column].strip() if column < len(row) else ""
        value = _to_float(cell)
        if value is None or value < 0:
            raise InputError(f"{path}: frame {offset + 1}: {label(cell)} is not a frame time "
                             "in ms (a number ≥ 0).")
        frames.append(value)
    if not frames:
        raise InputError(f"{path}: no frame times found.")
    return frames


def _to_float(text: str) -> float | None:
    if len(text) > 64:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _is_float(text: str) -> bool:
    return _to_float(text) is not None


def frame_hitches(frames: list[float], threshold: float) -> list[dict]:
    hitches = []
    clock_ms = 0.0
    for frame in frames:
        if frame > threshold:
            hitches.append({"at_s": round(clock_ms / 1000, 3), "ms": frame})
        clock_ms += frame
    return hitches


def check_budgets(report: dict, problems: list[str]) -> dict[str, float]:
    budgets: dict[str, float] = {}
    for key in BUDGET_KEYS:
        value = positive(report["budgets"].get(key))
        if value is None:
            problems.append(f"budgets: '{key}' must be a number > 0, got "
                            f"{label(report['budgets'].get(key))}")
        else:
            budgets[key] = value
    return budgets


def check_runs(pid: str, runs, budgets: dict[str, float], problems: list[str],
               warnings: list[str], summary: dict) -> None:
    if not isinstance(runs, list) or not runs:
        problems.append(f"platform '{pid}': 'runs' must be a non-empty list of measured runs")
        return
    times: dict[str, dict[str, list[float]]] = {s: {k: [] for k in TIME_KEYS} for s in STARTS}
    cleared = False
    for index, run in enumerate(runs):
        where = f"platform '{pid}' runs[{index}]"
        if not isinstance(run, dict):
            problems.append(f"{where}: must be an object")
            continue
        start = run.get("start")
        if not isinstance(start, str) or start not in STARTS:
            problems.append(f"{where}: 'start' must be \"cold\" or \"warm\", got {label(start)}")
            continue
        if start == "cold" and run.get("shader_cache_cleared") is True:
            cleared = True
        for key in TIME_KEYS:
            value = positive(run.get(key))
            if value is None:
                problems.append(f"{where}: '{key}' must be a number > 0 (seconds), got "
                                f"{label(run.get(key))}")
            else:
                times[start][key].append(value)
    if not cleared:
        problems.append(f"platform '{pid}': no cold run with \"shader_cache_cleared\": true; "
                        "shader and pipeline stutter is hidden by caches until a run starts "
                        "with them cleared")
    for start in STARTS:
        for key in TIME_KEYS:
            values = times[start][key]
            if len(values) < MIN_RUNS:
                problems.append(f"platform '{pid}': {len(values)} {start} run(s) with "
                                f"'{key}'; measure at least {MIN_RUNS} (common practice)")
                continue
            median = statistics.median(values)
            summary.setdefault(start, {})[key] = round(median, 3)
            if key in budgets and median > budgets[key]:
                problems.append(f"platform '{pid}': {start} median {key} {median:g} s is over "
                                f"the budget {budgets[key]:g} s")
            if max(values) > median * NOISE_RATIO:
                warnings.append(f"platform '{pid}': slowest {start} {key} ({max(values):g} s) "
                                f"is more than {round((NOISE_RATIO - 1) * 100)} % above the "
                                "median; check for background work or a warm cache")


def check_hitches(pid: str, hitches, max_hitch: float | None, problems: list[str],
                  warnings: list[str]) -> list[dict]:
    """Validate listed hitches; return the valid ones as {at_s, ms, cause, loading_screen}."""
    valid: list[dict] = []
    if not isinstance(hitches, list):
        problems.append(f"platform '{pid}': 'hitches' must be a list (empty if none were "
                        "seen); record hitches from a traversal run")
        return valid
    for index, hitch in enumerate(hitches):
        where = f"platform '{pid}' hitches[{index}]"
        if not isinstance(hitch, dict):
            problems.append(f"{where}: must be an object")
            continue
        at_s, ms = number(hitch.get("at_s")), positive(hitch.get("ms"))
        cause, screen = hitch.get("cause"), hitch.get("loading_screen", False)
        ok = True
        if at_s is None or at_s < 0:
            problems.append(f"{where}: 'at_s' must be a number ≥ 0 (seconds into the run)")
            ok = False
        if ms is None:
            problems.append(f"{where}: 'ms' must be a number > 0, got {label(hitch.get('ms'))}")
            ok = False
        if not isinstance(cause, str) or cause not in CAUSES:
            problems.append(f"{where}: unknown cause {label(cause)} (use one of "
                            f"{', '.join(sorted(CAUSES))})")
            ok = False
        if not isinstance(screen, bool):
            problems.append(f"{where}: 'loading_screen' must be true or false")
            ok = False
        if not ok:
            continue
        valid.append({"at_s": at_s, "ms": ms, "cause": cause, "loading_screen": screen})
        if cause == "unknown":
            warnings.append(f"{where}: cause 'unknown'; profile it before fixing anything")
    for hitch in valid:
        if max_hitch is not None and hitch["ms"] > max_hitch and not hitch["loading_screen"]:
            problems.append(f"platform '{pid}': {hitch['cause']} hitch of {hitch['ms']:g} ms at "
                            f"{hitch['at_s']:g} s is over max_hitch_ms {max_hitch:g} and not "
                            "behind a loading screen")
    return valid


def merge_frames(pid: str, listed: list[dict], extracted: list[dict], max_hitch: float,
                 problems: list[str]) -> int:
    """Add CSV hitches that match no listed hitch; return how many were new."""
    new = 0
    for frame in extracted:
        if any(abs(frame["at_s"] - h["at_s"]) <= MATCH_WINDOW_S for h in listed):
            continue
        new += 1
        problems.append(f"platform '{pid}': frame of {frame['ms']:g} ms at {frame['at_s']:g} s "
                        f"(from --frames) is over max_hitch_ms {max_hitch:g} and not in the "
                        "hitch list; classify it and add it")
    return new


def check(report: dict, frames: list[float] | None = None,
          frames_platform: str | None = None) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    budgets = check_budgets(report, problems)
    max_hitch = budgets.get("max_hitch_ms")
    ids = [p["id"] for p in report["platforms"]]
    data: dict = {"budgets": budgets, "platforms": {}, "frames": None}
    if frames is not None:
        target = frames_platform or ids[0]
        if target not in ids:
            raise InputError(f"--frames-platform '{target}' is not a platform id "
                             f"({', '.join(ids)}).")
        if max_hitch is None:
            raise InputError("--frames needs budgets.max_hitch_ms as a number > 0.")
    for platform in report["platforms"]:
        pid = platform["id"]
        storage = platform.get("storage")
        if not isinstance(storage, str) or storage not in STORAGE:
            problems.append(f"platform '{pid}': 'storage' must be one of "
                            f"{', '.join(sorted(STORAGE))}; got {label(storage)}")
        summary: dict = {"storage": storage if isinstance(storage, str) else None}
        check_runs(pid, platform.get("runs"), budgets, problems, warnings, summary)
        listed = check_hitches(pid, platform.get("hitches"), max_hitch, problems, warnings)
        summary["hitches"] = len(listed)
        summary["hitches_over_budget"] = sum(
            1 for h in listed if max_hitch is not None and h["ms"] > max_hitch)
        if frames is not None and pid == (frames_platform or ids[0]):
            extracted = frame_hitches(frames, max_hitch)
            unlisted = merge_frames(pid, listed, extracted, max_hitch, problems)
            data["frames"] = {"platform": pid, "frames": len(frames),
                              "over_threshold": len(extracted), "unlisted": unlisted,
                              "worst_ms": max(frames)}
        data["platforms"][pid] = summary
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="load report (JSON)")
    parser.add_argument("--frames", help="frame times in ms (one per line or a frame_ms column)")
    parser.add_argument("--frames-platform", help="platform id the frames belong to "
                        "(default: the first platform)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        report = load(Path(args.path))
        frames = read_frames(Path(args.frames)) if args.frames else None
        problems, warnings, data = check(report, frames, args.frames_platform)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False)
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    count = len(data["platforms"])
    summary = (f"Load report passes: {count} platform(s) within budget." if ok
               else f"{len(problems)} load-report problem(s).")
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
    sys.exit(main())
