#!/usr/bin/env python3
"""Check a frame-data table: phases, control-return frames and enemy telegraphs.

Input: CSV (UTF-8) with columns
    action, actor, fps, startup, active, recovery, control_return[, answered_by]
- actor is `player` or `npc`;
- startup/active/recovery are frame counts at `fps`;
- control_return is the frame (counted from the first frame) where the player may act again,
  the start of the cancel window; it must fall after the active frames and no later than the end;
- answered_by (npc rows) names the player action meant to answer the attack (dodge, block).
  The npc startup must last longer than that action's startup, so the telegraph can be read and
  answered (enemy anticipation longer than the player's: Cooper, "Game Anim").

See assets/frame-data.csv. Exit codes: 0 pass, 1 problems found, 2 bad input.
Python 3.10+, standard library only.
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

COLUMNS = {"action", "actor", "fps", "startup", "active", "recovery", "control_return"}
ACTORS = {"player", "npc"}


class InputError(Exception):
    pass


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"Missing column(s): {', '.join(sorted(missing))}")
        rows = list(reader)
    parsed = []
    for number, row in enumerate(rows, 2):
        try:
            item = {key: int(str(row[key]).strip()) for key in
                    ("fps", "startup", "active", "recovery", "control_return")}
        except ValueError as exc:
            raise InputError(f"row {number}: frame values must be whole numbers ({exc})") from exc
        item["action"] = (row.get("action") or "").strip()
        item["actor"] = (row.get("actor") or "").strip().lower()
        item["answered_by"] = (row.get("answered_by") or "").strip()
        item["row"] = number
        parsed.append(item)
    return parsed


def ms(frames: int, fps: int) -> float:
    return frames * 1000.0 / fps


def analyse(rows: list[dict]) -> tuple[list[str], list[str], list[dict]]:
    problems, warnings, table = [], [], []
    player = {r["action"]: r for r in rows if r["actor"] == "player"}
    for r in rows:
        name = r["action"] or f"row {r['row']}"
        if r["actor"] not in ACTORS:
            problems.append(f"{name}: actor must be player or npc")
        if r["fps"] <= 0:
            problems.append(f"{name}: fps must be positive")
            continue
        if min(r["startup"], r["active"], r["recovery"]) < 0:
            problems.append(f"{name}: frame counts cannot be negative")
        total = r["startup"] + r["active"] + r["recovery"]
        if total == 0:
            problems.append(f"{name}: zero frames")
        first_free = r["startup"] + r["active"]
        if not first_free <= r["control_return"] <= total:
            problems.append(f"{name}: control_return {r['control_return']} must be between "
                            f"{first_free} (end of active) and {total} (end of action)")
        if r["actor"] == "npc" and r["active"] > 0:
            answer = player.get(r["answered_by"]) if r["answered_by"] else None
            if not r["answered_by"]:
                warnings.append(f"{name}: npc attack does not name the player action that "
                                "answers it (answered_by)")
            elif answer is None:
                problems.append(f"{name}: answered_by '{r['answered_by']}' is not a player "
                                "action in the table")
            elif answer["fps"] > 0 and (ms(r["startup"], r["fps"])
                                        <= ms(answer["startup"], answer["fps"])):
                problems.append(f"{name}: telegraph {ms(r['startup'], r['fps']):.0f} ms is not "
                                f"longer than {answer['action']} startup "
                                f"{ms(answer['startup'], answer['fps']):.0f} ms")
        table.append({"action": name, "actor": r["actor"],
                      "startup_ms": round(ms(r["startup"], r["fps"])),
                      "total_ms": round(ms(total, r["fps"])),
                      "control_return_ms": round(ms(r["control_return"], r["fps"]))})
    return problems, warnings, table


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("actions", []):
            print(f"  {row['actor']:6} {row['action']:24} startup {row['startup_ms']:>5} ms  "
                  f"control back {row['control_return_ms']:>5} ms  total {row['total_ms']:>5} ms")
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a frame-data table (CSV).",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="frame-data CSV")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, table = analyse(load(Path(args.table)))
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{len(table)} action(s) pass." if ok else f"{len(problems)} frame-data problem(s).")
    return emit(args.json, ok, summary, {"actions": table, "problems": problems}, warnings,
                0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
