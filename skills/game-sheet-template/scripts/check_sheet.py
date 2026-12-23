#!/usr/bin/env python3
"""Check that a game sheet (docs/game-sheet.md) is complete and its guarantees are linked.

Checks: required sections present (fewer at --scope jam); 2-4 numbered pillars; every
guarantee row links a test path or says `Planned: D-NNN` / `Not tested: D-NNN`; with --repo,
linked test files exist; with --debt, referenced debt IDs exist in the debt list; phases have
exit criteria; zones, reference hardware and metrics are filled; no template brackets, TODO or
TBD left.

Exit codes: 0 complete, 1 problems found, 2 bad input.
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

SECTIONS = ("what and for whom", "pillars", "guarantees", "zones", "reference hardware",
            "phases", "metrics", "documents", "decisions reserved")
JAM_SECTIONS = ("what and for whom", "pillars")
PLACEHOLDER_RE = re.compile(r"\[[^\]\n]{2,}\](?!\()|\bTODO\b|\bTBD\b")
DEBT_REF_RE = re.compile(r"^(planned|not tested):\s*([A-Z]+-\d+)$", re.IGNORECASE)
PATH_RE = re.compile(r"^[\w./\\-]+\.\w+(::[\w.]+)?$")


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip().lower()
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    return sections


def find(sections: dict[str, str], name: str) -> str | None:
    return next((body for title, body in sections.items() if title.startswith(name)), None)


def table_rows(body: str) -> list[list[str]]:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in body.splitlines() if line.strip().startswith("|")]
    return [r for r in rows[1:] if not all(set(c) <= set(":- ") for c in r)]


def check_guarantees(body: str, repo: Path | None, debt_ids: set[str] | None) -> list[str]:
    problems, rows = [], table_rows(body)
    if not rows:
        return ["guarantees: no table rows"]
    for row in rows:
        name, tests = row[0], (row[1] if len(row) > 1 else "")
        match = DEBT_REF_RE.match(tests)
        if match:
            if debt_ids is not None and match.group(2) not in debt_ids:
                problems.append(f"guarantee '{name}': debt {match.group(2)} not in the debt list")
            continue
        links = [t.strip().strip("`") for t in tests.split(",") if t.strip()]
        if not links or not all(PATH_RE.match(link) for link in links):
            problems.append(f"guarantee '{name}': link test files or write 'Planned: D-NNN'")
            continue
        for link in links if repo else []:
            if not (repo / link.split("::")[0]).exists():
                problems.append(f"guarantee '{name}': test file {link} not found")
    return problems


def check_sections(sections: dict[str, str], scope: str) -> list[str]:
    problems = []
    for name in JAM_SECTIONS if scope == "jam" else SECTIONS:
        if find(sections, name) is None:
            problems.append(f"missing section '## {name}'")
    pillars = find(sections, "pillars") or ""
    count = len(re.findall(r"^\d+\.\s+\S", pillars, re.MULTILINE))
    if pillars and not 2 <= count <= 4:
        problems.append(f"pillars: {count} found, need 2 to 4 numbered items")
    phases = find(sections, "phases")
    if phases is not None and not any(len(r) > 1 and len(r[1]) >= 10 for r in table_rows(phases)):
        problems.append("phases: no phase has written exit criteria")
    for name in ("zones", "reference hardware"):
        body = find(sections, name)
        if body is not None and not table_rows(body):
            problems.append(f"{name}: no table rows")
    metrics = find(sections, "metrics")
    if metrics is not None and not re.search(r"^\s*[-*]\s+\S", metrics, re.MULTILINE):
        problems.append("metrics: no bullet items")
    return problems


def read_debt_ids(path: Path) -> set[str]:
    return set(re.findall(r"^\|\s*([A-Z]+-\d+)\s*\|", path.read_text(encoding="utf-8"),
                          re.MULTILINE))


def check(text: str, scope: str, repo: Path | None, debt: Path | None) -> list[str]:
    sections = split_sections(text)
    problems = check_sections(sections, scope)
    guarantees = find(sections, "guarantees")
    if guarantees is not None:
        problems += check_guarantees(guarantees, repo, read_debt_ids(debt) if debt else None)
    for number, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER_RE.search(line):
            problems.append(f"line {number}: template text left: {line.strip()[:60]}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sheet", help="game sheet, usually docs/game-sheet.md")
    parser.add_argument("--scope", choices=["jam", "indie", "aa", "aaa"], default="indie")
    parser.add_argument("--repo", help="repository root: linked test files must exist")
    parser.add_argument("--debt", help="debt list: referenced debt IDs must exist")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        text = Path(args.sheet).read_text(encoding="utf-8")
        problems = check(text, args.scope, Path(args.repo) if args.repo else None,
                         Path(args.debt) if args.debt else None)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
    else:
        for problem in problems:
            print(f"problem: {problem}")
        print("Sheet complete." if not problems else f"{len(problems)} problem(s).")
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
