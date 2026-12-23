#!/usr/bin/env python3
"""Move game.yaml to the next milestone, one step at a time.

Milestones in order: concept, prototype, vertical-slice, alpha, beta, release. The script edits
only the top-level `milestone:` line, keeping comments and layout. Moving more than one step
forward, or backwards, needs --force (and a reason recorded in the game sheet).
Run `check_debt.py --closing CURRENT` from gamedev-method before moving on.

Exit codes: 0 updated (or would update with --dry-run), 1 refused, 2 bad input.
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

MILESTONES = ("concept", "prototype", "vertical-slice", "alpha", "beta", "release")
LINE_RE = re.compile(r"^milestone:[ \t]*([\w-]*)[ \t]*(#.*)?$", re.MULTILINE)


def replacement(match: re.Match, target: str) -> str:
    comment = match.group(2)
    return f"milestone: {target}" + (f"  {comment}" if comment else "")


def plan_move(current: str, target: str, force: bool) -> str | None:
    """None when the move is allowed, otherwise the reason it is refused."""
    step = MILESTONES.index(target) - MILESTONES.index(current)
    if step == 0:
        return f"already at {target}"
    if step == 1 or force:
        return None
    if step < 0:
        return f"moving back from {current} to {target} needs --force"
    return f"skipping from {current} to {target} needs --force; close each milestone in turn"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--to", required=True, choices=MILESTONES, help="target milestone")
    parser.add_argument("--game", default="game.yaml", help="path to game.yaml")
    parser.add_argument("--force", action="store_true", help="allow skipping or moving back")
    parser.add_argument("--dry-run", action="store_true", help="report without writing")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    path = Path(args.game)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    matches = LINE_RE.findall(text)
    if len(matches) != 1 or matches[0][0] not in MILESTONES:
        print("error: game.yaml needs exactly one valid top-level 'milestone:' line",
              file=sys.stderr)
        return 2
    current = matches[0][0]
    refused = plan_move(current, args.to, args.force)
    if refused is None and not args.dry_run:
        path.write_text(LINE_RE.sub(lambda m: replacement(m, args.to), text),
                        encoding="utf-8")
    result = {"ok": refused is None, "from": current, "to": args.to,
              "written": refused is None and not args.dry_run, "reason": refused,
              "next": "forjia project validate" if refused is None else None}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        verb = "Would move" if args.dry_run else "Moved"
        done = f"{verb} {path} from {current} to {args.to}. Next: forjia project validate"
        print(refused or done)
    return 0 if refused is None else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
