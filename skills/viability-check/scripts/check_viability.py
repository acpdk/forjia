#!/usr/bin/env python3
"""Check the 'viability' rows of a brief: every limit told has its way forward and an answer.

    check_viability.py .forjia/brief.json [--json]

- each row has the ask, a verdict, its reason, what that verdict must offer and the decision;
- an impossible ask is never kept;
- an ask that always carries weight (online play, aaa size, the AAA look) has its row.

It checks that the limits were written down and answered, not that a verdict is right.
Exit codes: 0 pass, 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# What each verdict has to offer beside its reason.
OFFERS = {"viable": None, "conditional": "needs", "unproven": "test", "oversized": "instead",
          "conflicting": "instead", "impossible": "instead"}
DECIDED = ("kept", "changed", "dropped")


def filled(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("<")


def heavy(brief: dict) -> dict[str, str]:
    """The asks that always carry weight: the brief's field and what it asks for."""
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    asks = {"multiplayer": (content.get("multiplayer") == "online", "online play"),
            "scope": (brief.get("scope") == "aaa", "the aaa size"),
            "visual_target": (brief.get("visual_target") == "aaa", "the AAA look")}
    return {key: name for key, (asked, name) in asks.items() if asked}


def row_problems(row: object, label: str) -> list[str]:
    if not isinstance(row, dict):
        return [f"{label} must be an object"]
    found = [f"{label}: '{key}' must be filled" for key in ("about", "ask", "why")
             if not filled(row.get(key))]
    verdict = row.get("verdict")
    if not isinstance(verdict, str) or verdict not in OFFERS:
        return [*found, f"{label}: 'verdict' must be one of {', '.join(OFFERS)}; got {verdict!r}"]
    if verdict == "viable":
        return found
    offer = OFFERS[verdict]
    if not filled(row.get(offer)):
        found.append(f"{label}: an ask that is {verdict} needs '{offer}'")
    if row.get("decided") not in DECIDED:
        found.append(f"{label}: 'decided' must be one of {', '.join(DECIDED)}; tell the person "
                     "the limit and ask them")
    if not filled(row.get("words")):
        found.append(f"{label}: 'words' must quote the person's answer")
    if verdict == "impossible" and row.get("decided") == "kept":
        found.append(f"{label}: it cannot be built, so it is never 'kept': agree on 'instead' or "
                     "drop it")
    return found


def problems(brief: dict) -> list[str]:
    """What is wrong with the rows a brief has. A brief from before the field has none."""
    if "viability" not in brief:
        return []
    rows = brief["viability"]
    if not isinstance(rows, list):
        return ["'viability' must be a list with a row per ask that carries a limit, or []"]
    found = [problem for number, row in enumerate(rows)
             for problem in row_problems(row, f"viability[{number}]")]
    told = {row["about"] for row in rows if isinstance(row, dict)
            and isinstance(row.get("about"), str)}
    return found + [f"'viability' has no row about '{key}': {name} always needs its verdict"
                    for key, name in heavy(brief).items() if key not in told]


def missing(brief: dict) -> list[str]:
    """A new brief says that its asks were judged, even when none carries a limit."""
    if "viability" in brief:
        return []
    return ["'viability' must hold a row per ask that carries a limit, or [] when you judged every "
            "ask and none does (viability-check)"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("brief", help=".forjia/brief.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    brief = json.loads(Path(args.brief).read_text(encoding="utf-8"))
    if not isinstance(brief, dict):
        raise ValueError("the brief must be a JSON object")
    found = missing(brief) + problems(brief)
    if args.json:
        print(json.dumps({"ok": not found, "problems": found}, indent=2, ensure_ascii=False))
    else:
        print("\n".join(found) or "Every limit is written down and answered.")
    return 1 if found else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, OSError, RecursionError, TypeError,
            ValueError) as exc:  # a missing file, a value of the wrong type or not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
