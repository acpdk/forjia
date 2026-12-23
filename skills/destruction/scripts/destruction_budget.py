#!/usr/bin/env python3
"""Check the worst-case cost of destruction: active bodies, debris triangles, physics time.

    destruction_budget.py destruction.json [--json]

The file (see assets/destruction.json) has a `budget` (max_active_bodies, max_debris_tris,
physics_ms, ms_per_body measured on the weakest device) and `destructibles`, each with `id`,
`chunks`, `tris_per_chunk`, `max_simultaneous` (how many of it can be broken at once in the
busiest view), `debris_lifetime_s` and `role` (gameplay or cosmetic).

Worst case = every destructible broken `max_simultaneous` times at once. The check fails when:
- active bodies, debris triangles or estimated physics time exceed the budget;
- a destructible has no positive debris lifetime (debris piles up forever).

Warnings: more than 60 chunks on one object, a lifetime above 30 s, gameplay destructibles
with more than 20 chunks (replicating many pieces costs bandwidth; replicate the event instead).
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

BUDGET_KEYS = ("max_active_bodies", "max_debris_tris", "physics_ms", "ms_per_body")
ITEM_KEYS = ("chunks", "tris_per_chunk", "max_simultaneous", "debris_lifetime_s")
ROLES = ("gameplay", "cosmetic")


class InputError(Exception):
    pass


def number(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise InputError(f"{name} must be a number >= 0")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    budget = data.get("budget") if isinstance(data, dict) else None
    items = data.get("destructibles") if isinstance(data, dict) else None
    if not isinstance(budget, dict) or not isinstance(items, list) or not items:
        raise InputError("the file needs a budget object and a non-empty destructibles list")
    for key in BUDGET_KEYS:
        number(budget.get(key), f"budget.{key}")
    for item in items:
        if not isinstance(item, dict) or not item.get("id"):
            raise InputError("each destructible needs an id")
        for key in ITEM_KEYS:
            number(item.get(key), f"{item['id']}.{key}")
        if item.get("role", "cosmetic") not in ROLES:
            raise InputError(f"{item['id']}.role must be gameplay or cosmetic")
    return data


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    budget = data["budget"]
    bodies = tris = 0
    rows = []
    for item in data["destructibles"]:
        count = item["chunks"] * item["max_simultaneous"]
        item_tris = count * item["tris_per_chunk"]
        bodies += count
        tris += item_tris
        rows.append({"id": item["id"], "bodies": int(count), "tris": int(item_tris)})
        if item["debris_lifetime_s"] <= 0:
            problems.append(f"{item['id']}: no debris lifetime; debris piles up forever")
        elif item["debris_lifetime_s"] > 30:
            warnings.append(f"{item['id']}: debris lives over 30 s")
        if item["chunks"] > 60:
            warnings.append(f"{item['id']}: {int(item['chunks'])} chunks; consider cluster "
                            "levels")
        if item.get("role") == "gameplay" and item["chunks"] > 20:
            warnings.append(f"{item['id']}: gameplay piece with many chunks; replicate the "
                            "break event, not each chunk")
    physics_ms = bodies * budget["ms_per_body"]
    if bodies > budget["max_active_bodies"]:
        problems.append(f"worst case {int(bodies)} active bodies exceeds "
                        f"{int(budget['max_active_bodies'])}")
    if tris > budget["max_debris_tris"]:
        problems.append(f"worst case {int(tris)} debris triangles exceeds "
                        f"{int(budget['max_debris_tris'])}")
    if physics_ms > budget["physics_ms"]:
        problems.append(f"estimated physics {physics_ms:.2f} ms exceeds {budget['physics_ms']} ms")
    rows.sort(key=lambda r: -r["bodies"])
    result = {"worst_bodies": int(bodies), "worst_tris": int(tris),
              "physics_ms": round(physics_ms, 3), "largest": rows[:5]}
    return result, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check destruction against a budget.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="destruction.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.table)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Worst case {data['worst_bodies']} bodies fits the budget." if ok
                   else f"{len(problems)} destruction budget problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("largest", []):
            print(f"  {row['id']}: {row['bodies']} bodies, {row['tris']} tris")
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
