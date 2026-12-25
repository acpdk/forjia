#!/usr/bin/env python3
"""Check a filled GDD design section: target aesthetics, pillars, core loop, traceability.

Reads the Markdown written from assets/gdd-design-section.md and checks that:
- target aesthetics use the eight MDA kinds and there are at most three primary ones;
- there are three pillars (two or four is a warning, fewer or more is a problem), each with an id
  that the mechanics sheet and the core-loop card name;
- the core loop has three to five steps (the list before any ### subsection);
- every feature in the traceability table serves at least one declared pillar, has a priority
  (must, should, could, cut), and every pillar is served by at least one must/should feature;
- no template placeholder (<...> or TODO) is left.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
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

AESTHETICS = ("sensation", "fantasy", "narrative", "challenge", "fellowship", "discovery",
              "expression", "submission")
PRIORITIES = ("must", "should", "could", "cut")
PLACEHOLDER_RE = re.compile(r"<[^>\n]+>|\bTODO\b")
LIST_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*\S)\s*$")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
NUMBERED_RE = re.compile(r"^\s*\d+[.)]\s+(.*\S)\s*$")


ID_RE = re.compile(r"^[a-z0-9]+(?:[_-][a-z0-9]+)*$")
LOOP_STEPS = (3, 5)  # the same limit as fun-review's core-loop card


class InputError(Exception):
    pass


def sections(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip().lower()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return found


def pillar_rows(lines: list[str]) -> list[tuple[str, str, str]]:
    """(name, claim, id) of each `1. **Name** (`id`) — claim` line; '' when a part is missing."""
    pillars = []
    for line in lines:
        match = NUMBERED_RE.match(line)
        if not match:
            continue
        body = match.group(1)
        bold = re.match(r"\*\*(.+?)\*\*\s*(?:\(`([^`]*)`\))?\s*[—:-]?\s*(.*)", body)
        name, pid, claim = bold.groups() if bold else (body, "", "")
        pillars.append((name.strip().rstrip(".:"), claim.strip(), (pid or "").strip()))
    return pillars


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def loop_steps(lines: list[str]) -> list[str]:
    """The steps of the loop itself: no nested list, and nothing under a ### subsection."""
    steps = []
    for line in lines:
        if line.startswith("###"):
            break
        if re.match(r"(?:[-*]|\d+[.)])\s+\S", line):
            steps.append(line)
    return steps


def resolve_pillars(cell: str, pillars: list[tuple[str, str, str]]) -> tuple[set[int], list[str]]:
    found, unknown = set(), []
    names = [p[0].lower() for p in pillars]
    ids = [p[2] for p in pillars]
    for token in re.split(r"[;,/]", cell):
        token = token.strip()
        if not token or token in ("-", "—"):
            continue
        if token.isdigit() and 1 <= int(token) <= len(pillars):
            found.add(int(token))
        elif token.lower() in names:
            found.add(names.index(token.lower()) + 1)
        elif token.strip("`") in ids:
            found.add(ids.index(token.strip("`")) + 1)
        else:
            unknown.append(token)
    return found, unknown


def check(text: str) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    text = COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    parts = sections(text)
    for name in ("target aesthetics", "pillars", "core loop", "traceability"):
        if name not in parts:
            problems.append(f"missing section '## {name.capitalize()}'")
    for number, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER_RE.search(line):
            problems.append(f"line {number}: template placeholder left: {line.strip()[:60]}")

    aesthetics = []
    for line in parts.get("target aesthetics", []):
        match = LIST_RE.match(line)
        if match:
            word = re.split(r"[\s:—-]", match.group(1).strip("* "), maxsplit=1)[0].lower()
            if word not in AESTHETICS:
                problems.append(f"aesthetic '{word}' is not one of the eight MDA kinds "
                                f"({', '.join(AESTHETICS)})")
            aesthetics.append(word)
    if parts.get("target aesthetics") is not None and not aesthetics:
        problems.append("no target aesthetic listed")
    if len(aesthetics) > 3:
        warnings.append(f"{len(aesthetics)} target aesthetics; keep at most three primary ones")

    pillars = pillar_rows(parts.get("pillars", []))
    if "pillars" in parts:
        if len(pillars) < 2 or len(pillars) > 4:
            problems.append(f"{len(pillars)} pillars; use three (two or four at most)")
        elif len(pillars) != 3:
            warnings.append(f"{len(pillars)} pillars; three is the default")
        ids = [pid for _, _, pid in pillars]
        for name, claim, pid in pillars:
            if not ID_RE.match(pid):
                problems.append(f"pillar '{name}' needs an id in lowercase, as **{name}** "
                                "(`<pillar_id>`): docs/mechanics.json and docs/core-loop.json "
                                "name it")
            elif ids.count(pid) > 1:
                problems.append(f"pillar '{name}': id '{pid}' is used twice")
            if not claim:
                warnings.append(f"pillar '{name}' has no sentence saying what it demands")

    loop = loop_steps(parts.get("core loop", []))
    low, high = LOOP_STEPS
    if "core loop" in parts and not low <= len(loop) <= high:
        problems.append(f"core loop has {len(loop)} steps; write {low} to {high} actions, the last "
                        "leading back to the first")

    rows = table_rows(parts.get("traceability", []))
    served = {i: 0 for i in range(1, len(pillars) + 1)}
    features = []
    for row in rows:
        if len(row) < 3:
            problems.append(f"traceability row needs Feature | Pillars | Priority: {row}")
            continue
        feature, cell, priority = row[0], row[1], row[2].lower()
        refs, unknown = resolve_pillars(cell, pillars)
        if priority not in PRIORITIES:
            problems.append(f"feature '{feature}': priority '{row[2]}' is not one of "
                            f"{', '.join(PRIORITIES)}")
        if unknown:
            problems.append(f"feature '{feature}' names unknown pillar(s): {', '.join(unknown)}")
        if not refs and priority != "cut":
            problems.append(f"feature '{feature}' serves no pillar: cut it or tie it to one")
        if priority in ("must", "should"):
            for ref in refs:
                served[ref] += 1
        features.append({"feature": feature, "pillars": sorted(refs), "priority": priority})
    if "traceability" in parts and not features:
        problems.append("traceability table has no features")
    for ref, count in served.items():
        if features and count == 0:
            problems.append(f"pillar '{pillars[ref - 1][0]}' has no must/should feature; "
                            "the game does not deliver it")
    data = {"aesthetics": aesthetics, "pillars": [p[0] for p in pillars],
            "pillar_ids": [p[2] for p in pillars],
            "core_loop_steps": len(loop), "features": features}
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="filled GDD design section (Markdown)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        path = Path(args.path)
        if not path.is_file():
            raise InputError(f"File not found: {path}")
        problems, warnings, data = check(path.read_text(encoding="utf-8"))
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Design section passes: aesthetics, pillars, loop and traceability are complete."
               if ok else f"{len(problems)} problem(s) in the design section.")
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
