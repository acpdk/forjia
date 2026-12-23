#!/usr/bin/env python3
"""Check an onboarding plan: teach by doing, one new thing at a time, spaced reinforcement.

Reads the CSV written from assets/onboarding-plan.csv with columns:
mechanic,core,segment,method,safe_first_use,reinforced_segment,prompt_text

- core: yes for mechanics needed to finish the game;
- segment: the play segment (level, room, mission step) where it is first met, as a number;
- method: one or more of doing, prompt, diegetic, text, video (separated by ';');
- prompt_text: the words on screen, with inputs written as tokens like {jump}.

Checks:
- core mechanics are taught by doing (method includes doing), with a safe first use, and come
  back in a later segment (reinforcement);
- no segment introduces more than --max-new mechanics (default 1);
- prompts stay short (--max-words, default 12) and never hard-code a key or button name.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from collections import Counter
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REQUIRED = ("mechanic", "core", "segment", "method")
METHODS = {"doing", "prompt", "diegetic", "text", "video"}
HARD_KEY_RE = re.compile(
    r"\b(press|hold|tap|click)\s+(?!\{)(\w|space|shift|ctrl|enter|lmb|rmb|[abxy]|l[12]|r[12])\b",
    re.IGNORECASE)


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


def segment(value: str, mechanic: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise InputError(f"'{mechanic}': segment must be a number, got '{value}'") from exc


def check(rows: list[dict], max_new: int, max_words: int) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    per_segment: Counter = Counter()
    for row in rows:
        name = row["mechanic"]
        first = segment(row["segment"], name)
        per_segment[first] += 1
        methods = {m.strip().lower() for m in row["method"].split(";") if m.strip()}
        unknown = methods - METHODS
        if unknown:
            problems.append(f"{name}: unknown method(s) {', '.join(sorted(unknown))}")
        if yes(row["core"]):
            if "doing" not in methods:
                problems.append(f"{name}: core mechanic taught only by "
                                f"{', '.join(sorted(methods)) or 'nothing'}; teach it by doing")
            if not yes(row.get("safe_first_use", "")):
                problems.append(f"{name}: first use is not safe; let the player try it where "
                                "failure costs nothing")
            again = row.get("reinforced_segment", "")
            if not again or segment(again, name) <= first:
                problems.append(f"{name}: never reinforced in a later segment; players forget "
                                "what they used once")
        text = row.get("prompt_text", "")
        if text:
            words = len(text.split())
            if words > max_words:
                warnings.append(f"{name}: prompt has {words} words (keep to {max_words})")
            if HARD_KEY_RE.search(text):
                problems.append(f"{name}: prompt hard-codes an input ('{text}'); use the bound "
                                "action token, e.g. {jump}, so remapping and pads show the "
                                "right glyph")
    for seg, count in sorted(per_segment.items()):
        if count > max_new:
            problems.append(f"segment {seg} introduces {count} mechanics; introduce at most "
                            f"{max_new} at a time")
    return problems, warnings, {"mechanics": len(rows),
                                "new_per_segment": dict(sorted(per_segment.items()))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="onboarding plan CSV")
    parser.add_argument("--max-new", type=int, default=1, help="new mechanics per segment")
    parser.add_argument("--max-words", type=int, default=12, help="words per prompt")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(read(Path(args.path)), args.max_new, args.max_words)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Onboarding plan passes: taught by doing, one at a time, reinforced."
               if ok else f"{len(problems)} onboarding problem(s).")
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
