#!/usr/bin/env python3
"""Turn bot playthrough logs into the measures of a bot-mode fun-gate round.

Reads one or more JSONL files (or folders of them) written by the playtest harness. One event per
line (format: references/bot-fun-gate.md):

  {"run": "r1", "t": 0.0, "event": "run_start", "actions_available": ["jump", "dash", "lamp"]}
  {"run": "r1", "t": 2.4, "event": "action", "action": "jump"}
  {"run": "r1", "t": 9.1, "event": "success", "what": "found secret"}
  {"run": "r1", "t": 15.0, "event": "fail", "what": "oil ran out"}
  {"run": "r1", "t": 40.2, "event": "stuck", "where": "floor 2 east door"}
  {"run": "r1", "t": 61.0, "event": "run_end", "result": "win"}

Prints the measures to paste into the round: bot_runs, completion_rate (runs that end in a win),
stuck_rate (runs with a stuck event or a timeout), action_variety_rate (mean share of the
available actions each run used), median_seconds_to_first_success, median_seconds_played and
fails_per_run, plus the places where bots got stuck most.

Usage: summarize_bot_runs.py PATH [PATH ...] [--json]
Exit codes: 0 measures printed, 1 no complete run found, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_BYTES = 200_000_000  # bot logs for a large game stay well under this
EVENTS = {"run_start", "action", "success", "fail", "stuck", "run_end"}
RESULTS = {"win", "lose", "quit", "timeout"}


class InputError(Exception):
    pass


def files(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            found.append(path)
        else:
            raise InputError(f"not found: {path}")
    if not found:
        raise InputError("no .jsonl bot logs found")
    if sum(p.stat().st_size for p in found) > MAX_BYTES:
        raise InputError("bot logs larger than 200 MB; summarise one round at a time")
    return found


def finite(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def read_runs(paths: list[Path]) -> tuple[dict[str, dict], list[str]]:
    runs: dict[str, dict] = {}
    problems: list[str] = []
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read {path}: {exc}") from exc
        for number, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            where = f"{path.name}:{number}"
            try:
                event = json.loads(line)
            except ValueError:
                problems.append(f"{where}: not JSON")
                continue
            if not isinstance(event, dict) or event.get("event") not in EVENTS or \
                    not isinstance(event.get("run"), str) or finite(event.get("t")) is None:
                problems.append(f"{where}: needs 'run' (string), 't' (seconds) and a known "
                                "'event'")
                continue
            key = f"{path.name}#{event['run']}"
            run = runs.setdefault(key, {"start": None, "end": None, "result": None,
                                        "available": set(), "used": set(), "first_success":
                                        None, "fails": 0, "stuck": []})
            kind, when = event["event"], float(event["t"])
            if kind == "run_start":
                run["start"] = when
                available = event.get("actions_available", [])
                if isinstance(available, list):
                    run["available"] |= {a for a in available if isinstance(a, str)}
            elif kind == "action" and isinstance(event.get("action"), str):
                run["used"].add(event["action"])
            elif kind == "success" and run["first_success"] is None:
                run["first_success"] = when
            elif kind == "fail":
                run["fails"] += 1
            elif kind == "stuck":
                run["stuck"].append(str(event.get("where", "unknown")))
            elif kind == "run_end":
                run["end"] = when
                result = event.get("result")
                run["result"] = result if result in RESULTS else None
                if result not in RESULTS:
                    problems.append(f"{where}: run_end 'result' must be one of "
                                    f"{', '.join(sorted(RESULTS))}")
    return runs, problems


def measures(runs: dict[str, dict]) -> dict:
    complete = [r for r in runs.values() if r["start"] is not None and r["end"] is not None]
    if not complete:
        return {"bot_runs": 0}
    count = len(complete)
    firsts = [r["first_success"] - r["start"] for r in complete
              if r["first_success"] is not None]
    variety = [len(r["used"] & r["available"]) / len(r["available"])
               for r in complete if r["available"]]
    stuck_places = Counter(place for r in complete for place in r["stuck"])
    result = {
        "bot_runs": count,
        "completion_rate": round(sum(r["result"] == "win" for r in complete) / count, 3),
        "stuck_rate": round(sum(bool(r["stuck"]) or r["result"] == "timeout"
                                for r in complete) / count, 3),
        "median_seconds_played": round(statistics.median(r["end"] - r["start"]
                                                         for r in complete), 1),
        "fails_per_run": round(sum(r["fails"] for r in complete) / count, 2),
    }
    if variety:
        result["action_variety_rate"] = round(statistics.fmean(variety), 3)
    if firsts:
        result["median_seconds_to_first_success"] = round(statistics.median(firsts), 1)
    return {"measures": result, "stuck_places": stuck_places.most_common(5),
            "incomplete_runs": len(runs) - count}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="JSONL files or folders of them")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        runs, problems = read_runs(files(args.paths))
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}}) if args.json
              else f"error: {exc}")
        return 2
    data = measures(runs)
    ok = bool(data.get("measures"))
    summary = (f"{data['measures']['bot_runs']} complete bot run(s) summarised." if ok
               else "No complete run (run_start and run_end) in the logs.")
    data["problems"] = problems[:50]
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data}, indent=2,
                         ensure_ascii=False))
    else:
        print(summary)
        if ok:
            print(json.dumps(data["measures"], indent=2))
        for line in problems[:50]:
            print(f"  problem: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
