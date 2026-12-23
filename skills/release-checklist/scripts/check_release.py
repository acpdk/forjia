#!/usr/bin/env python3
"""Check a filled release checklist: every item for the game's scope is done or justified.

Reads the Markdown checklist (assets/release-checklist.md copied into the game repository).
Items: `- [x]` done, `- [ ]` open, `- [~] ... N/A: reason` not applicable with a reason.
Tags `{indie}`, `{aa}`, `{aaa}` make an item apply from that scope up; untagged items always
apply. --require PATH (repeatable) also checks that build artifacts or notices exist.

Exit codes: 0 ready, 1 open items or missing files, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCOPES = ("jam", "indie", "aa", "aaa")
ITEM_RE = re.compile(r"^\s*[-*]\s+\[([ xX~])\]\s*(.*)$")
TAG_RE = re.compile(r"\{(indie|aa|aaa)\}")
NA_RE = re.compile(r"N/A:\s*\S.{3,}")


def parse(text: str) -> list[dict]:
    items, section = [], ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = TAG_RE.sub("", line[3:]).strip()
        match = ITEM_RE.match(line)
        if match:
            tag = TAG_RE.search(match.group(2))
            items.append({"section": section, "mark": match.group(1).lower(),
                          "text": match.group(2).strip(), "from": tag.group(1) if tag else "jam"})
    return items


def open_items(items: list[dict], scope: str) -> list[str]:
    level = SCOPES.index(scope)
    problems = []
    for item in items:
        if SCOPES.index(item["from"]) > level or item["mark"] == "x":
            continue
        label = f"{item['section']}: {TAG_RE.sub('', item['text']).strip()[:90]}"
        if item["mark"] == "~" and not NA_RE.search(item["text"]):
            problems.append(f"{label} (marked not applicable without 'N/A: reason')")
        elif item["mark"] == " ":
            problems.append(label)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("checklist", help="filled release checklist (Markdown)")
    parser.add_argument("--scope", required=True, choices=SCOPES, help="game.yaml game.scope")
    parser.add_argument("--require", action="append", default=[],
                        help="file that must exist (build, notices); repeatable")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        items = parse(Path(args.checklist).read_text(encoding="utf-8"))
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if not items:
        print("error: no checklist items found", file=sys.stderr)
        return 2
    problems = open_items(items, args.scope)
    problems += [f"required file missing: {p}" for p in args.require if not Path(p).exists()]
    applicable = [i for i in items if SCOPES.index(i["from"]) <= SCOPES.index(args.scope)]
    if args.json:
        print(json.dumps({"ok": not problems, "items": len(applicable),
                          "open": problems}, indent=2))
    else:
        for line in problems:
            print(f"open: {line}")
        print(f"{len(applicable)} item(s) for scope {args.scope}, {len(problems)} open.")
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
