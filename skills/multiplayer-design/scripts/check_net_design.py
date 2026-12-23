#!/usr/bin/env python3
"""Check a multiplayer design table: authority per system, latency hiding, cheating surface.

Reads the CSV written from assets/net-systems.csv with columns:
system,authority,competitive,latency_sensitive,hiding,client_trusted,mitigation

- authority: server (dedicated), host (one player's machine), client (owner decides),
  lockstep (every machine simulates the same inputs) or rollback (lockstep that predicts and
  re-simulates);
- competitive / latency_sensitive: yes or no;
- hiding: how delay is hidden, separated by ';' (prediction, interpolation, lag-compensation,
  rollback, input-delay, animation, cosmetic-first, none);
- client_trusted: values the client sends that the game believes (position, hit, score...);
- mitigation: how trust is checked (server validation, sanity limits, replay review...).

Checks:
- authority is one of the known models;
- a latency-sensitive system hides delay (hiding is not empty or none);
- anything the client is trusted with has a mitigation, and competitive systems never use
  client authority without one;
- host authority in a competitive mode is warned (the host can cheat and has zero latency).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("system", "authority", "competitive", "latency_sensitive", "hiding")
AUTHORITY = {"server", "host", "client", "lockstep", "rollback"}
HIDING = {"prediction", "interpolation", "lag-compensation", "rollback", "input-delay",
          "animation", "cosmetic-first", "none"}


class InputError(Exception):
    pass


def yes(value: str) -> bool:
    return value.strip().lower() in {"yes", "y", "true", "1"}


def read(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [{k.strip(): (v or "").strip() for k, v in row.items() if k}
                for row in csv.DictReader(handle)]
    if not rows:
        raise InputError(f"{path.name} has no rows.")
    if not set(REQUIRED) <= set(rows[0]):
        raise InputError(f"{path.name} needs columns: {', '.join(REQUIRED)}")
    return rows


def check(rows: list[dict]) -> tuple[list[str], list[str], dict]:
    problems, warnings, table = [], [], []
    for row in rows:
        name, authority = row["system"], row["authority"].lower()
        competitive = yes(row["competitive"])
        hiding = {h.strip().lower() for h in row["hiding"].split(";") if h.strip()}
        trusted = row.get("client_trusted", "").strip()
        mitigation = row.get("mitigation", "").strip()
        if authority not in AUTHORITY:
            problems.append(f"{name}: authority '{authority}' is not one of "
                            f"{', '.join(sorted(AUTHORITY))}")
        unknown = hiding - HIDING
        if unknown:
            problems.append(f"{name}: unknown hiding technique(s) {', '.join(sorted(unknown))}")
        if yes(row["latency_sensitive"]) and (not hiding or hiding == {"none"}):
            problems.append(f"{name}: latency-sensitive but hides no delay; players will feel "
                            "every round trip")
        if trusted and trusted.lower() != "none" and not mitigation:
            problems.append(f"{name}: client is trusted with '{trusted}' and nothing checks it")
        if competitive and authority == "client" and not mitigation:
            problems.append(f"{name}: competitive system with client authority and no "
                            "mitigation; it will be cheated")
        if competitive and authority == "host":
            warnings.append(f"{name}: host authority in a competitive mode gives the host zero "
                            "latency and full control")
        table.append({"system": name, "authority": authority, "competitive": competitive,
                      "hiding": sorted(hiding)})
    return problems, warnings, {"systems": table}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="net systems CSV")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(read(Path(args.path)))
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Network design passes: authority chosen, delay hidden, trust checked."
               if ok else f"{len(problems)} network design problem(s).")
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
