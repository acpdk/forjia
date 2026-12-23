#!/usr/bin/env python3
"""Check a unit roster for dominant units and units without a counter (Lanchester square law).

    counter_check.py units.json [--hard 1.5] [--json]

The roster (see assets/units.json) lists `units` with `id`, `cost`, `hp`, `dps` and `tags`,
and optional `multipliers`: attacker id -> {tag: factor} (for example spearmen deal x2.5 to
"cavalry"). Units with `"support": true` are skipped (workers, healers).

For an equal-cost fight between A and B, Lanchester's square law gives A's strength as
(1 / cost_A)^2 x dps_A x m(A vs B) x hp_A, where m is the largest multiplier A has against one
of B's tags (1 if none). advantage(A, B) = strength A / strength B; above 1 A wins.
The check fails when:
- a unit has advantage of at least 1 against every other unit (it dominates the roster);
- no unit beats it with advantage of at least --hard (default 1.5): it has no counter.

Warning: a unit that loses to every other unit (never worth building). Prints the matrix.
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


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    units = data.get("units") if isinstance(data, dict) else None
    if not isinstance(units, list):
        raise InputError("the roster needs a units list")
    seen = set()
    for unit in units:
        if not isinstance(unit, dict) or not unit.get("id"):
            raise InputError("each unit needs an id")
        if unit["id"] in seen:
            raise InputError(f"unit {unit['id']} is listed twice")
        seen.add(unit["id"])
        for key in ("cost", "hp", "dps"):
            value = unit.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise InputError(f"{unit['id']}.{key} must be a number above 0")
    if len([u for u in units if not u.get("support")]) < 2:
        raise InputError("the roster needs at least two combat units")
    return data


def strength(unit: dict, target: dict, multipliers: dict) -> float:
    factors = [multipliers.get(unit["id"], {}).get(tag, 1.0) for tag in target.get("tags", [])]
    best = max(factors, default=1.0)
    return (1 / unit["cost"]) ** 2 * unit["dps"] * best * unit["hp"]


def check(data: dict, hard: float) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    units = [u for u in data["units"] if not u.get("support")]
    mult = data.get("multipliers") or {}
    matrix: dict[str, dict[str, float]] = {}
    for a in units:
        matrix[a["id"]] = {b["id"]: round(strength(a, b, mult) / strength(b, a, mult), 2)
                           for b in units if b is not a}
    for a in units:
        row = matrix[a["id"]]
        if all(v >= 1 for v in row.values()):
            problems.append(f"{a['id']} wins against every unit for its cost: dominant")
        counters = [b for b in row if matrix[b][a["id"]] >= hard]
        if not counters:
            problems.append(f"{a['id']} has no counter (nothing wins by {hard}x or more)")
        if all(v < 1 for v in row.values()):
            warnings.append(f"{a['id']} loses to every unit: never worth building")
    return {"matrix": matrix}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a unit roster's counters.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("roster", help="units.json")
    parser.add_argument("--hard", type=float, default=1.5, help="advantage of a hard counter")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.hard <= 1:
            raise InputError("--hard must be above 1")
        data, problems, warnings = check(load(Path(args.roster)), args.hard)
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Every unit has a counter and none dominates." if ok
                   else f"{len(problems)} roster problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for a, row in data.get("matrix", {}).items():
            print(f"  {a}: " + ", ".join(f"{b} {v}" for b, v in row.items()))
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
