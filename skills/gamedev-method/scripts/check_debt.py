#!/usr/bin/env python3
"""Validate a debt list (docs/debt.md): every row has what, reason, severity and phase.

The file holds one Markdown table with the columns ID, What, Reason, Severity and Phase (extra
columns are allowed). Severity is critical, high, medium or low; Phase is a milestone
(concept, prototype, vertical-slice, alpha, beta, release) or post-release. IDs are unique.
With --closing MILESTONE it also fails when debt is critical or due at or before that milestone.
A file that does not exist means no debt was recorded: it passes and says so.

Exit codes: 0 valid, 1 problems found, 2 bad input (a file that cannot be read or has no table).
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PHASES = ("concept", "prototype", "vertical-slice", "alpha", "beta", "release", "post-release")
SEVERITIES = ("critical", "high", "medium", "low")
REQUIRED = ("id", "what", "reason", "severity", "phase")


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_table(text: str) -> list[dict]:
    lines = [line for line in text.splitlines() if line.strip().startswith("|")]
    for index, line in enumerate(lines[:-1]):
        header = [c.lower() for c in cells(line)]
        separator = cells(lines[index + 1])
        if all(col in header for col in REQUIRED) and all(set(s) <= set(":- ") for s in separator):
            return [dict(zip(header, cells(row))) for row in lines[index + 2:]]
    raise ValueError("no table with columns ID, What, Reason, Severity, Phase")


def check_rows(rows: list[dict], closing: str | None) -> list[str]:
    problems, seen = [], set()
    for number, row in enumerate(rows, 1):
        label = row.get("id") or f"row {number}"
        if not row.get("id"):
            problems.append(f"row {number}: missing ID")
        elif row["id"] in seen:
            problems.append(f"{label}: duplicate ID")
        seen.add(row.get("id"))
        for column in ("what", "reason"):
            if len(row.get(column, "")) < 5:
                problems.append(f"{label}: '{column}' is empty or too short")
        severity = row.get("severity", "").lower()
        phase = row.get("phase", "").lower()
        if severity not in SEVERITIES:
            problems.append(f"{label}: severity must be one of {', '.join(SEVERITIES)}")
        if phase not in PHASES:
            problems.append(f"{label}: phase must be one of {', '.join(PHASES)}")
        if closing and severity == "critical":
            problems.append(f"{label}: critical debt blocks closing {closing}")
        elif closing and phase in PHASES and PHASES.index(phase) <= PHASES.index(closing):
            problems.append(f"{label}: due by {phase}, still open while closing {closing}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="debt list, usually docs/debt.md")
    parser.add_argument("--closing", choices=PHASES[:-1],
                        help="milestone being closed: due and critical debt fail")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    path = Path(args.path)
    recorded = path.exists()
    try:
        rows = parse_table(path.read_text(encoding="utf-8")) if recorded else []
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    problems = check_rows(rows, args.closing)
    counts = {s: sum(1 for r in rows if r.get("severity", "").lower() == s) for s in SEVERITIES}
    if args.json:
        print(json.dumps({"ok": not problems, "recorded": recorded, "rows": len(rows),
                          "by_severity": counts, "problems": problems}, indent=2))
    elif not recorded:
        print(f"no debt recorded: {path} does not exist")
    else:
        for problem in problems:
            print(f"problem: {problem}")
        print(f"{len(rows)} debt row(s): " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
