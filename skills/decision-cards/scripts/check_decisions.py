#!/usr/bin/env python3
"""Check the decision log `.forjia/decisions.json` written by the decision-cards skill.

The log is a JSON list of objects with non-empty `date` (YYYY-MM-DD), `skill`, `question` and
`choice` strings, and optional `recommended` and `reason` (strings), `free_text`, `reopen`,
`kickoff`, `from_prompt` (a kickoff answer taken from the opening message, not asked),
`inferred` (a kickoff answer inferred from the opening message or decided from its goal, not
asked), `auto` and `phase_stop` (booleans). A question repeated without `reopen: true` is
reported, because it was asked twice, unless it is `auto` (the same question can come back in a
long run). With --oneshot-since DATE (the brief's kickoff date), every entry from that day on
must be `kickoff: true` (a card of the kickoff round) or `auto: true`: a one-shot run asks
nothing after the kickoff round. Add --phased for a phased run, which may also ask the key cards
of its phase stops (`phase_stop: true`). An `auto` entry without a `reason` is a warning; an
`inferred` entry without `kickoff: true` or without a `reason` is a problem, because the start
card must say why it was assumed.

Usage: check_decisions.py LOG.json [--json] [--oneshot-since YYYY-MM-DD [--phased]]
Exit codes: 0 the log passes, 1 the log has problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; decisions are written in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

REQUIRED = ("date", "skill", "question", "choice")
BOOLEANS = ("free_text", "reopen", "auto", "kickoff", "from_prompt", "inferred", "phase_stop")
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
    if entry.get("inferred") is True:
        if entry.get("kickoff") is not True:
            found.append(f"entry {index}: 'inferred' is only for kickoff answers; "
                         "add 'kickoff': true")
        if not (isinstance(entry.get("reason"), str) and entry["reason"].strip()):
            found.append(f"entry {index}: 'inferred' needs a 'reason' that quotes the prompt "
                         "or names its goal")
    return found


def oneshot_problems(log: list, since: str, phased: bool = False) -> list[str]:
    """Entries after the kickoff day that were asked instead of decided. Only a phased run may
    ask, and only at its phase stops."""
    allowed = ("auto", "kickoff", "phase_stop") if phased else ("auto", "kickoff")
    return [f"entry {index}: dated {entry['date']}, after the kickoff on {since}, but not "
            + ", ".join(f"'{key}'" for key in allowed) + ": a one-shot run asks only at the "
            "kickoff, a phased run also at its phase stops (--phased)"
            for index, entry in enumerate(log)
            if isinstance(entry, dict) and isinstance(entry.get("date"), str)
            and DATE_RE.match(entry["date"]) and entry["date"] >= since
            and not any(entry.get(key) is True for key in allowed)]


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
    parser.add_argument("--phased", action="store_true",
                        help="with --oneshot-since: a phased run, phase_stop entries allowed")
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
        found += oneshot_problems(log, args.oneshot_since, args.phased)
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
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
