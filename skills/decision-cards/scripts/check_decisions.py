#!/usr/bin/env python3
"""Check the decision log `.forjia/decisions.json` written by the decision-cards skill.

The log is a JSON list of objects with non-empty `date` (YYYY-MM-DD), `skill`, `question` and
`choice` strings, and optional `recommended` and `reason` (strings), `free_text`, `reopen`,
`kickoff`, `auto` and `phase_stop` (booleans). A question repeated without `reopen: true` is
reported, because it was asked twice, unless it is `auto` (the same question can come back in a
long run). With --oneshot-since DATE (the brief's kickoff date), every entry from that day on
must be `kickoff: true` (a card of the kickoff round), `auto: true`, or `phase_stop: true` (a
key card the orchestrator asked at a phase stop of a phased run): an orchestrated run asks
nothing else after the kickoff round. An `auto` entry without a `reason` is a warning.

Usage: check_decisions.py LOG.json [--json] [--oneshot-since YYYY-MM-DD]
Exit codes: 0 the log passes, 1 the log has problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; decisions are written in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

REQUIRED = ("date", "skill", "question", "choice")
BOOLEANS = ("free_text", "reopen", "auto", "kickoff", "phase_stop")
STRINGS = ("recommended", "reason")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def entry_problems(index: int, entry: object) -> list[str]:
    if not isinstance(entry, dict):
        return [f"entry {index}: not an object"]
    found = [f"entry {index}: '{key}' must be a non-empty string" for key in REQUIRED
             if not isinstance(entry.get(key), str) or not entry[key].strip()]
    if isinstance(entry.get("date"), str) and not DATE_RE.match(entry["date"]):
        found.append(f"entry {index}: 'date' must be YYYY-MM-DD")
    found += [f"entry {index}: '{key}' must be a string" for key in STRINGS
              if key in entry and not isinstance(entry[key], str)]
    found += [f"entry {index}: '{key}' must be true or false" for key in BOOLEANS
              if key in entry and not isinstance(entry[key], bool)]
    return found


def oneshot_problems(log: list, since: str) -> list[str]:
    """Entries after the kickoff day that were asked instead of decided."""
    return [f"entry {index}: dated {entry['date']}, after the one-shot kickoff on {since}, "
            "but not 'kickoff', 'auto' or 'phase_stop': an orchestrated run asks only at the "
            "kickoff and, when phased, at its phase stops"
            for index, entry in enumerate(log)
            if isinstance(entry, dict) and isinstance(entry.get("date"), str)
            and DATE_RE.match(entry["date"]) and entry["date"] >= since
            and not any(entry.get(key) is True for key in ("auto", "kickoff", "phase_stop"))]


def warnings_of(log: object) -> list[str]:
    if not isinstance(log, list):
        return []
    return [f"entry {index}: automatic decision without a 'reason'"
            for index, entry in enumerate(log)
            if isinstance(entry, dict) and entry.get("auto") is True
            and not (isinstance(entry.get("reason"), str) and entry["reason"].strip())]


def problems(log: object) -> list[str]:
    if not isinstance(log, list):
        return ["the log must be a JSON list"]
    found, seen = [], set()
    for index, entry in enumerate(log):
        found += entry_problems(index, entry)
        if not isinstance(entry, dict) or not isinstance(entry.get("question"), str):
            continue
        key = " ".join(entry["question"].lower().split())
        if key in seen and entry.get("reopen") is not True and entry.get("auto") is not True:
            found.append(f"entry {index}: question asked again without 'reopen': true")
        seen.add(key)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--json", action="store_true", help="print a JSON result")
    parser.add_argument("--oneshot-since", metavar="YYYY-MM-DD",
                        help="kickoff date of a one-shot run: later entries must be auto")
    args = parser.parse_args()
    if args.oneshot_since and not DATE_RE.match(args.oneshot_since):
        print("--oneshot-since must be YYYY-MM-DD", file=sys.stderr)
        return 2
    try:
        log = json.loads(args.log.read_text(encoding="utf-8-sig"))  # Notepad adds a BOM
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as error:
        print(f"cannot read {args.log}: {error}", file=sys.stderr)
        return 2
    found = problems(log)
    if args.oneshot_since and isinstance(log, list):
        found += oneshot_problems(log, args.oneshot_since)
    warnings = warnings_of(log)
    if args.json:
        print(json.dumps({"ok": not found, "problems": found, "warnings": warnings},
                         ensure_ascii=False))
    else:
        print(f"{len(log)} decision(s) ok" if not found else "\n".join(f"- {p}" for p in found))
        for line in warnings:
            print(f"  warning: {line}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
