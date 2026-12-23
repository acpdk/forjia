#!/usr/bin/env python3
"""Compute frame advantage for a move list and flag loops and punishable moves.

    frame_advantage.py moves.json [--json]

The list (see assets/moves.json) has `moves`, each with `name`, `startup` (frames before the
first active frame, counting that frame), `active`, `recovery`, `hitstun`, `blockstun` and
optional `guard` (high, mid, low, throw) and `kind` (normal, special, super, throw). Top level:
`combo_limit` (true when hitstun decay or juggle limits stop loops).

Advantage, with the hit on the first active frame:
on_hit = hitstun - (active - 1) - recovery; on_block = blockstun - (active - 1) - recovery.
A move is punishable when -on_block is at least the fastest startup in the list (the opponent's
fastest move then lands). The check fails when:
- a move's on-block advantage lets it repeat as a true blockstring: on_block >= startup - 1
  (endless pressure);
- without combo_limit, a move's on-hit advantage lets it link into itself: on_hit >= startup - 1
  (an infinite combo);
- a frame value is missing or below its minimum (startup and active at least 1).

Warnings: no move is safe on block (the character has no safe pressure), a move above +4 on
block (strong pressure; check it is intended).
Throws (`kind: throw`) are skipped for block checks.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FIELDS = {"startup": 1, "active": 1, "recovery": 0, "hitstun": 0, "blockstun": 0}


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    moves = data.get("moves") if isinstance(data, dict) else None
    if not isinstance(moves, list) or not moves:
        raise InputError("the file needs a non-empty moves list")
    for move in moves:
        if not isinstance(move, dict) or not move.get("name"):
            raise InputError("each move needs a name")
        for key, low in FIELDS.items():
            value = move.get(key, 0 if key in ("hitstun", "blockstun") else None)
            if isinstance(value, bool) or not isinstance(value, int) or value < low:
                raise InputError(f"{move['name']}.{key} must be a whole number >= {low}")
    return data


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings, rows = [], [], []
    moves = data["moves"]
    strikes = [m for m in moves if m.get("kind") != "throw"]
    fastest = min(m["startup"] for m in moves)
    safe = 0
    for m in moves:
        lag = m["active"] - 1 + m["recovery"]
        on_hit = m.get("hitstun", 0) - lag
        on_block = m.get("blockstun", 0) - lag
        row = {"name": m["name"], "on_hit": on_hit, "on_block": on_block,
               "punishable": False}
        if m.get("kind") != "throw":
            row["punishable"] = -on_block >= fastest
            safe += not row["punishable"]
            if on_block >= m["startup"] - 1:
                problems.append(f"{m['name']}: {on_block:+d} on block repeats into itself "
                                "(endless blockstring)")
            elif on_block > 4:
                warnings.append(f"{m['name']}: {on_block:+d} on block is strong pressure")
        if not data.get("combo_limit") and on_hit >= m["startup"] - 1:
            problems.append(f"{m['name']}: {on_hit:+d} on hit links into itself (infinite "
                            "combo; add hitstun decay or set combo_limit)")
        rows.append(row)
    if strikes and not safe:
        warnings.append("no move is safe on block")
    return {"fastest_startup": fastest, "moves": rows}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compute frame advantage for a move list.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("moves", help="moves.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.moves)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Move list has no loops." if ok else f"{len(problems)} frame data problem(s)."
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("moves", []):
            flag = " (punishable)" if row["punishable"] else ""
            print(f"  {row['name']}: {row['on_hit']:+d} on hit, {row['on_block']:+d} on "
                  f"block{flag}")
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
