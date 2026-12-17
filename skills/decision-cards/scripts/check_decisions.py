#!/usr/bin/env python3
"""Check the decision log `.forjia/decisions.json` written by the decision-cards skill.

The log is a JSON list of objects with non-empty `date` (YYYY-MM-DD), `skill`, `question` and
`choice` strings, and optional `recommended` (string), `free_text` and `reopen` (booleans).
A question repeated without `reopen: true` is reported, because it was asked twice.

Usage: check_decisions.py LOG.json [--json]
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
BOOLEANS = ("free_text", "reopen")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def entry_problems(index: int, entry: object) -> list[str]:
    if not isinstance(entry, dict):
        return [f"entry {index}: not an object"]
    found = [f"entry {index}: '{key}' must be a non-empty string" for key in REQUIRED
             if not isinstance(entry.get(key), str) or not entry[key].strip()]
    if isinstance(entry.get("date"), str) and not DATE_RE.match(entry["date"]):
        found.append(f"entry {index}: 'date' must be YYYY-MM-DD")
    if "recommended" in entry and not isinstance(entry["recommended"], str):
        found.append(f"entry {index}: 'recommended' must be a string")
    found += [f"entry {index}: '{key}' must be true or false" for key in BOOLEANS
              if key in entry and not isinstance(entry[key], bool)]
    return found


def problems(log: object) -> list[str]:
    if not isinstance(log, list):
        return ["the log must be a JSON list"]
    found, seen = [], set()
    for index, entry in enumerate(log):
        found += entry_problems(index, entry)
        if not isinstance(entry, dict) or not isinstance(entry.get("question"), str):
            continue
        key = " ".join(entry["question"].lower().split())
        if key in seen and entry.get("reopen") is not True:
            found.append(f"entry {index}: question asked again without 'reopen': true")
        seen.add(key)
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--json", action="store_true", help="print a JSON result")
    args = parser.parse_args()
    try:
        log = json.loads(args.log.read_text(encoding="utf-8-sig"))  # Notepad adds a BOM
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as error:
        print(f"cannot read {args.log}: {error}", file=sys.stderr)
        return 2
    found = problems(log)
    if args.json:
        print(json.dumps({"ok": not found, "problems": found}, ensure_ascii=False))
    else:
        print(f"{len(log)} decision(s) ok" if not found else "\n".join(f"- {p}" for p in found))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
