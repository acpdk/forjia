#!/usr/bin/env python3
"""Check and rank a playtest issue log.

Reads the CSV written from assets/issue-log.csv with columns:
id,issue,area,evidence,affected,participants,severity,status

- issue: what the player did or said, observed, not the fix or an opinion;
- evidence: a timestamp in a recording, a capture or log path, or a quote;
- affected / participants: how many players hit it out of how many played that build;
- severity: 4 blocker (cannot progress), 3 major (frustration, quits, wrong mental model),
  2 moderate (slowed down, recovered alone), 1 minor (cosmetic, noticed only);
- status: open, fixing, fixed, wont-fix (wont-fix needs a note after a colon).

Priority = severity x share of players affected. Checks: every row has evidence, a valid
severity and counts, and blockers are not left without a status. Warns when fewer than
--min-participants played and when issue text reads like opinion instead of observation.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("id", "issue", "evidence", "affected", "participants", "severity")
STATUSES = {"open", "fixing", "fixed", "wont-fix"}
OPINION_RE = re.compile(r"\b(i think|should|boring|bad|stupid|obviously|needs to)\b",
                        re.IGNORECASE)


class InputError(Exception):
    pass


def read(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [{k.strip(): (v or "").strip() for k, v in row.items() if k}
                for row in csv.DictReader(handle)]
    if rows and not set(REQUIRED) <= set(rows[0]):
        raise InputError(f"{path.name} needs columns: {', '.join(REQUIRED)}")
    return rows


def check(rows: list[dict], min_participants: int) -> tuple[list[str], list[str], dict]:
    problems, warnings, ranked = [], [], []
    most = 0
    for row in rows:
        label = f"issue {row['id']}"
        try:
            severity = int(row["severity"])
            affected, total = int(row["affected"]), int(row["participants"])
        except ValueError:
            problems.append(f"{label}: severity, affected and participants must be whole numbers")
            continue
        most = max(most, total)
        if severity not in (1, 2, 3, 4):
            problems.append(f"{label}: severity {severity} is not 1-4")
        if total <= 0 or not 0 < affected <= total:
            problems.append(f"{label}: affected {affected} of {total} is not a valid count")
            continue
        if not row["evidence"]:
            problems.append(f"{label}: no evidence (timestamp, capture, log or quote)")
        status = row.get("status", "").split(":")[0].strip().lower()
        if status and status not in STATUSES:
            problems.append(f"{label}: status '{row['status']}' is not one of "
                            f"{', '.join(sorted(STATUSES))}")
        if severity == 4 and not status:
            problems.append(f"{label}: blocker without a status")
        if status == "wont-fix" and ":" not in row.get("status", ""):
            problems.append(f"{label}: wont-fix needs a reason after a colon")
        if OPINION_RE.search(row["issue"]):
            warnings.append(f"{label}: reads like an opinion; write what the player did or said")
        ranked.append({"id": row["id"], "issue": row["issue"], "area": row.get("area", ""),
                       "severity": severity, "affected": f"{affected}/{total}",
                       "priority": round(severity * affected / total, 2), "status": status})
    if rows and most < min_participants:
        warnings.append(f"only {most} participant(s); five per round find most usability "
                        "problems (Nielsen 2000)")
    ranked.sort(key=lambda r: (-r["priority"], -r["severity"]))
    return problems, warnings, {"issues": len(rows), "ranked": ranked}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="issue log CSV")
    parser.add_argument("--min-participants", type=int, default=5)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(read(Path(args.path)), args.min_participants)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"Issue log passes: {data['issues']} issue(s) ranked by priority."
               if ok else f"{len(problems)} problem(s) in the issue log.")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for row in data["ranked"][:10]:
            print(f"  P{row['priority']:<5} sev {row['severity']} {row['affected']:>5} "
                  f"{row['id']}: {row['issue']}")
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
