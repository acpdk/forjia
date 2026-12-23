#!/usr/bin/env python3
"""Check the game-text table: tutorials, items, quests, menus, tips and other system text.

Input: CSV (UTF-8) with columns id, kind, text and optional context, max_chars
(template: assets/game-text.csv). kind is one of the KINDS below; max_chars overrides the
kind's limit for one row.

Checks:
- ids unique and made of lowercase letters, digits, dots and underscores;
- every row has a known kind and text;
- text fits the kind's length limit (or the row's max_chars); text that would not fit after
  --expansion (translation growth) is a warning;
- no hard-coded input in the text ("Press E", "click", "[Space]", "LMB", "press A"): prompts use
  action tokens like {jump}, so the active device's glyph is shown and remapping works;
- placeholders are named ({player_name}, {jump}), never positional ({}, {0}, %s, %d);
- tutorial and prompt text teaches one thing: at most 2 sentences (a warning beyond).

--strings prints a localization string table (key,context,max_chars,en) on stdout instead of
the check result, for the localization skill.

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

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

# Characters per kind; common practice for UI text that must survive translation.
KINDS = {
    "button": 24, "menu_item": 32, "menu_title": 32, "tab": 20, "setting": 40,
    "setting_desc": 140, "prompt": 60, "tutorial": 140, "objective": 80, "quest_name": 40,
    "quest_log": 400, "item_name": 28, "item_desc": 160, "item_flavor": 200,
    "tooltip": 140, "notification": 60, "achievement_name": 32, "achievement_desc": 100,
    "loading_tip": 140, "error": 120, "credits": 200, "codex": 1200, "note": 1200,
}
EXPANSION = 1.3  # many languages run about 30% longer than English; common practice
MAX_TUTORIAL_SENTENCES = 2  # one instruction and one reason; common practice
MAX_BYTES = 20_000_000
ID_RE = re.compile(r"^[a-z0-9_]+(?:\.[a-z0-9_]+)*$")
POSITIONAL_RE = re.compile(r"\{\}|\{\d+\}|%\d*\$?[sdif]")
# Key names that only mean a key or button (no ordinary English word).
NAMED_KEYS = (r"space(?:bar)?|enter|shift|ctrl|alt|esc(?:ape)?|backspace|"
              r"lmb|rmb|mmb|left[- ]click|right[- ]click|left mouse(?: button)?|"
              r"right mouse(?: button)?|mouse ?wheel|"
              r"r1|r2|l1|l2|r3|l3|rb|lb|rt|lt|zl|zr|d-?pad")
# Words that are keys only right after an input verb and before "to", a comma or the end.
AMBIGUOUS_KEYS = r"tab|return|control|triangle|square|circle|cross|(?-i:[A-Z0-9])"
END = r"(?=\s+(?:to|and|or|then)\b|\s*[.,!?:;]|\s*$)"
HARD_INPUT_RE = re.compile(
    rf"\b(?:press|hold|tap|push|release|click|hit)\s+(?:the\s+)?\[?(?:{NAMED_KEYS})\]?(?!\w)"
    rf"|\b(?:press|hold|tap|push|release|hit)\s+(?:the\s+)?\[?(?:{AMBIGUOUS_KEYS})\]?(?:\s+button)?{END}"
    rf"|\[(?:{NAMED_KEYS}|{AMBIGUOUS_KEYS})\]"
    rf"|\b(?:lmb|rmb|left[- ]click|right[- ]click)\b",
    re.IGNORECASE)
# In instructions, "click" names the mouse; in flavour text it is a sound.
CLICK_RE = re.compile(r"\bclick(?:ing)?\s+(?:on|to|the|a|an)\b", re.IGNORECASE)
INSTRUCTION_KINDS = ("prompt", "tutorial", "button", "tooltip", "notification", "objective")
SENTENCE_RE = re.compile(r"[.!?]+(?:\s|$)")


class InputError(Exception):
    pass


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 20 MB")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            missing = {"id", "kind", "text"} - set(reader.fieldnames or [])
            if missing:
                raise InputError(f"missing column(s): {', '.join(sorted(missing))}")
            return [{k: (v or "").strip() for k, v in row.items()
                     if isinstance(k, str) and isinstance(v, str | None)} for row in reader]
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not UTF-8 text") from exc


def limit_of(row: dict) -> int | None:
    raw = row.get("max_chars", "")
    if raw:
        try:
            value = int(raw)
        except ValueError as exc:
            raise InputError(f"{row.get('id')}: max_chars '{raw}' is not a whole number") \
                from exc
        if value <= 0:
            raise InputError(f"{row.get('id')}: max_chars must be positive")
        return value
    return KINDS.get(row.get("kind", "").lower())


def analyse(rows: list[dict], expansion: float) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    seen: set[str] = set()
    kinds: dict[str, int] = {}
    for number, row in enumerate(rows, 2):
        text_id = row.get("id", "")
        where = text_id or f"row {number}"
        kind = row.get("kind", "").lower()
        text = row.get("text", "")
        if not text_id:
            problems.append(f"row {number}: missing id")
        elif not ID_RE.match(text_id):
            problems.append(f"{where}: id must be lowercase letters, digits, dots, underscores")
        elif text_id in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(text_id)
        if kind not in KINDS:
            problems.append(f"{where}: unknown kind '{kind}'; use one of {', '.join(KINDS)}")
            continue
        kinds[kind] = kinds.get(kind, 0) + 1
        if not text:
            problems.append(f"{where}: empty text")
            continue
        limit = limit_of(row)
        if limit is not None:
            if len(text) > limit:
                problems.append(f"{where}: {len(text)} characters, the {kind} limit is {limit}")
            elif len(text) * expansion > limit:
                warnings.append(f"{where}: {len(text)} characters may not fit {limit} after "
                                f"translation (x{expansion:g})")
        hard = HARD_INPUT_RE.search(text) or \
            (CLICK_RE.search(text) if kind in INSTRUCTION_KINDS else None)
        if hard:
            problems.append(f"{where}: hard-coded input '{hard.group(0).strip()}'; use an "
                            "action token like {jump} so the active device's glyph shows")
        if POSITIONAL_RE.search(text):
            problems.append(f"{where}: positional placeholder; use a named one like {{count}}")
        if kind in ("tutorial", "prompt"):
            sentences = len([s for s in SENTENCE_RE.split(text) if s.strip()])
            if sentences > MAX_TUTORIAL_SENTENCES:
                warnings.append(f"{where}: {sentences} sentences; teach one thing per prompt")
    return problems, warnings, {"rows": len(rows), "kinds": dict(sorted(kinds.items()))}


def strings(rows: list[dict]) -> int:
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["key", "context", "max_chars", "en"])
    for row in rows:
        limit = limit_of(row)
        context = " - ".join(p for p in (row.get("kind", ""), row.get("context", "")) if p)
        writer.writerow([row.get("id", ""), context, limit or "", row.get("text", "")])
    return 0


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check game text (tutorials, items, quests, menus, tips) for length, "
                    "hard-coded input and placeholders.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="CSV with id, kind, text[, context, max_chars]")
    parser.add_argument("--expansion", type=float, default=EXPANSION,
                        help=f"translation growth factor for warnings (default {EXPANSION})")
    parser.add_argument("--strings", action="store_true",
                        help="print a localization string table (key,context,max_chars,en)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        rows = load(Path(args.table))
        if args.strings:
            return strings(rows)
        problems, warnings, stats = analyse(rows, args.expansion)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{stats['rows']} text(s) fit their limits and show device-correct input" if ok
               else f"{len(problems)} game-text problem(s)")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, warnings,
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
