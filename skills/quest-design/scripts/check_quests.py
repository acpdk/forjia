#!/usr/bin/env python3
"""Check a quest sheet: structure, prerequisites, rewards, theme links and journal clarity.

Input JSON (see assets/quest-sheet.json):

    {"themes": ["trust", "cost of progress"],
     "quests": [{"id": "q_main_01", "kind": "main", "title": "...", "giver": "...",
                 "requires": [], "theme": "trust", "reward": "...",
                 "journal": "One or two sentences in the player's words.",
                 "objectives": [{"text": "<verb + target + place>", "marker": true}]}]}

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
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

KINDS = {"main", "side", "repeatable"}
MAX_OBJECTIVE_CHARS = 80   # common practice: one HUD line
MAX_JOURNAL_CHARS = 400    # common practice: readable without scrolling


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("quests"), list):
        raise InputError("The sheet needs a 'quests' list.")
    return data


def _cycles(requires: dict[str, list[str]]) -> list[str]:
    state: dict[str, int] = {}
    found: list[str] = []

    def visit(node: str, path: list[str]) -> None:
        state[node] = 1
        for dep in requires.get(node, []):
            if state.get(dep) == 1:
                found.append(" -> ".join([*path[path.index(dep):], dep]))
            elif dep in requires and state.get(dep) is None:
                visit(dep, [*path, dep])
        state[node] = 2

    for quest in requires:
        if quest not in state:
            visit(quest, [quest])
    return found


def analyse(sheet: dict) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    themes = {str(t) for t in sheet.get("themes", [])}
    quests = sheet["quests"]
    ids = [str(q.get("id", "")) for q in quests]
    seen: set[str] = set()
    for qid in ids:
        if not qid:
            problems.append("a quest has no id")
        elif qid in seen:
            problems.append(f"duplicate quest id '{qid}'")
        seen.add(qid)
    requires = {str(q.get("id")): [str(r) for r in q.get("requires", [])] for q in quests}
    for quest in quests:
        qid = str(quest.get("id"))
        kind = quest.get("kind")
        if kind not in KINDS:
            problems.append(f"{qid}: kind must be one of {sorted(KINDS)}")
        for field in ("title", "giver", "journal"):
            if not str(quest.get(field, "")).strip():
                problems.append(f"{qid}: missing {field}")
        if not str(quest.get("reward", "")).strip():
            problems.append(f"{qid}: missing reward (write 'none: reason' if deliberate)")
        objectives = quest.get("objectives") or []
        if not objectives:
            problems.append(f"{qid}: no objectives")
        for index, objective in enumerate(objectives, 1):
            text = str(objective.get("text", "")).strip()
            if not text:
                problems.append(f"{qid}: objective {index} has no text")
            elif len(text) > MAX_OBJECTIVE_CHARS:
                problems.append(f"{qid}: objective {index} is {len(text)} chars "
                                f"(max {MAX_OBJECTIVE_CHARS})")
            if "marker" not in objective:
                warnings.append(f"{qid}: objective {index} does not say whether it has a "
                                "map marker")
        if len(str(quest.get("journal", ""))) > MAX_JOURNAL_CHARS:
            problems.append(f"{qid}: journal entry over {MAX_JOURNAL_CHARS} chars")
        theme = str(quest.get("theme", "")).strip()
        if kind == "side" and not theme:
            problems.append(f"{qid}: side quest does not say which theme it reflects")
        if theme and themes and theme not in themes:
            problems.append(f"{qid}: theme '{theme}' is not in the sheet's themes")
        for dep in requires.get(qid, []):
            if dep not in seen:
                problems.append(f"{qid}: requires unknown quest '{dep}'")
    problems += [f"prerequisite cycle: {c}" for c in _cycles(requires)]
    used = {str(q.get("theme")) for q in quests if q.get("theme")}
    warnings += [f"theme '{t}' has no quest that reflects it" for t in sorted(themes - used)]
    stats = {"quests": len(quests), "main": sum(q.get("kind") == "main" for q in quests),
             "side": sum(q.get("kind") == "side" for q in quests)}
    return problems, warnings, stats


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a quest sheet (JSON).",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("sheet", help="quest sheet JSON")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, stats = analyse(load(Path(args.sheet)))
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{stats['quests']} quest(s) pass." if ok
               else f"{len(problems)} quest problem(s).")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, warnings, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
