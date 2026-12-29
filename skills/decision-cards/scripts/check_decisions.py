#!/usr/bin/env python3
"""Check the decision log `.forjia/decisions.json` written by the decision-cards skill.

The log is a JSON list of objects with non-empty `date` (YYYY-MM-DD), `skill`, `question` and
`choice` strings, and optional `recommended` and `reason` (strings), `free_text`, `reopen`,
`kickoff`, `from_prompt` (a kickoff answer taken from the opening message, not asked), `inferred`
(a kickoff answer inferred from the opening message or decided from its goal, not asked), `auto`,
`phase_stop` and `said` (what the person said outside a card) (booleans), and `task`, the plan task
it is about. A question repeated without `reopen: true` is reported, because it was asked twice,
unless it is `auto` (the same question can come back in a long run). An `auto` entry that answers
in another way what the person answered is a problem; one that changes an earlier `auto` entry
without `reopen: true` is a warning. With --oneshot-since DATE (the brief's kickoff date), every
entry from that day on must be `kickoff: true` (a card of the kickoff round), `said: true` or
`auto: true`: a one-shot run asks nothing after the kickoff round. Add --phased for a phased run,
which may also ask the key cards of its phase stops (`phase_stop: true`). An `auto` entry without a
`reason` is a warning; an `inferred` entry without `kickoff: true` or without a `reason` is a
problem, because the start card must say why it was assumed.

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
BOOLEANS = ("free_text", "reopen", "auto", "kickoff", "from_prompt", "inferred", "phase_stop",
            "said")
STRINGS = ("recommended", "reason", "task")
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
    allowed = ("auto", "kickoff", "said", *(("phase_stop",) if phased else ()))
    return [f"entry {index}: dated {entry['date']}, after the kickoff on {since}, but not "
            + ", ".join(f"'{key}'" for key in allowed) + ": a one-shot run asks only at the "
            "kickoff, a phased run also at its phase stops (--phased)"
            for index, entry in enumerate(log)
            if isinstance(entry, dict) and isinstance(entry.get("date"), str)
            and DATE_RE.match(entry["date"]) and entry["date"] >= since
            and not any(entry.get(key) is True for key in allowed)]


def _flat(entry: dict, key: str) -> str:
    return " ".join(str(entry.get(key)).lower().split())


def contradictions(log: list) -> tuple[list[str], list[str]]:
    """(problems, warnings): automatic entries against the person's answer in force, and
    automatic entries that change an earlier one and do not say so."""
    against, unsaid, person, taken = [], [], {}, {}
    for index, entry in enumerate(log):
        if not isinstance(entry, dict):
            continue
        question, task, choice = (_flat(entry, "question"), entry.get("task"),
                                  _flat(entry, "choice"))
        if entry.get("auto") is not True:
            if task is None:  # about the whole game: it ends what was said of each part
                person = {key: said for key, said in person.items() if key[0] != question}
            person[question, str(task)] = choice
            continue
        said = {person[key] for key in ((question, str(task)), (question, "None"))
                if key in person}
        if said and choice not in said:
            against.append(f"entry {index}: an automatic decision goes against what the person "
                           "answered to the same question; their answer stands")
        key = (_flat(entry, "skill"), question, str(task))
        if taken.get(key, choice) != choice and entry.get("reopen") is not True:
            unsaid.append(f"entry {index}: changes an earlier automatic decision without "
                          "'reopen': true, so both are read as true")
        taken[key] = choice
    return against, unsaid


def warnings_of(log: object) -> list[str]:
    if not isinstance(log, list):
        return []
    return contradictions(log)[1] + [f"entry {index}: automatic decision without a 'reason'"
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
        key = (_flat(entry, "question"), str(entry.get("task")))
        if key in seen and entry.get("reopen") is not True and entry.get("auto") is not True:
            found.append(f"entry {index}: question asked again without 'reopen': true")
        seen.add(key)
    return found + contradictions(log)[0]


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
