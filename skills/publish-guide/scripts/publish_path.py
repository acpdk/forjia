#!/usr/bin/env python3
"""Write and follow the path of a first release: who does each step, in order, with its proof.

new    write docs/stores/path-<store>.md from assets/steps.json (never over an existing one)
next   print the first open step and whose it is
check  the person's steps and the waits closed in order, a proof on each step of the person

A step is one line: `- [ ] {you} text`. Marks: `[x]` done, `[~]` not needed, with `| N/A: reason`.
A done {you} step ends in `| proof: what showed it`. A {wait} step gets `| until: YYYY-MM-DD`.

Exit codes: 0 fine, 1 problems (or a path that exists), 2 bad input.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STEPS = Path(__file__).resolve().parents[1] / "assets/steps.json"
STEP_RE = re.compile(r"^\s*[-*]\s+\[(.)\]\s*(.*)$")
WHO_RE = re.compile(r"^\{(you|agent|wait)\}\s+(\S.*)$")
NOTE_RE = re.compile(r"\|\s*(proof|until|N/A):[ \t]*([^|]*)")


def render(store: str, data: dict) -> str:
    lines = [f"# Path to {store}", "",
             f"Store skill: {data['stores'][store]}. Follow with publish_path.py (publish-guide).",
             "No passwords, codes, card numbers or identity documents in this file."]
    for stage in data["stages"]:
        lines += ["", f"## {stage}", ""]
        lines += [f"- [ ] {{{step['who']}}} {step['text']}" for step in data["steps"]
                  if step["stage"] == stage and store in step.get("stores", [store])]
    return "\n".join(lines) + "\n"


def parse(text: str) -> list[dict]:
    steps, stage = [], ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            stage = line[3:].strip()
        match = STEP_RE.match(line)
        if not match:
            if re.search(r"\{(you|agent|wait)\}", line):
                raise ValueError(f"line {number}: a step starts with `- [ ]`, `- [x]` or `- [~]`")
            continue
        who = WHO_RE.match(match.group(2))
        mark = match.group(1).lower()
        if not who or mark not in " x~":
            raise ValueError(f"line {number}: write `- [ ] {{you}} text`, with {{you}}, {{agent}} "
                             "or {wait} and the mark [ ], [x] or [~]")
        notes = {key: value.strip() for key, value in NOTE_RE.findall(who.group(2))}
        steps.append({"line": number, "stage": stage, "mark": mark, "who": who.group(1),
                      "text": who.group(2).split("|")[0].strip(), "notes": notes})
    if not steps:
        raise ValueError("no steps found; write the path with `new`")
    return steps


def day(value: str) -> datetime.date | None:
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def problems(steps: list[dict], done: bool, today: datetime.date) -> list[str]:
    found, first_open = [], None
    for step in steps:
        label, notes = f"line {step['line']}: {step['text']}", step["notes"]
        until = day(notes["until"]) if "until" in notes else None
        if "until" in notes and until is None:
            found.append(f"{label}: `until` is not a date (YYYY-MM-DD)")
        if step["mark"] == " ":
            first_open = first_open or step
            if done:
                found.append(f"{label}: still open")
            continue
        if step["mark"] == "~":
            if not notes.get("N/A"):
                found.append(f"{label}: not needed, without `| N/A: reason`")
            continue
        if first_open and step["who"] != "agent":
            found.append(f"{label}: closed before line {first_open['line']}")
        if step["who"] == "you" and not notes.get("proof"):
            found.append(f"{label}: the person's step has no `| proof: ...`")
        if step["who"] == "wait" and until and until > today and not notes.get("proof"):
            found.append(f"{label}: closed before {until} without a proof that it ended early")
    return found


def following(steps: list[dict]) -> dict:
    closed = sum(step["mark"] != " " for step in steps)
    step = next((s for s in steps if s["mark"] == " "), None)
    ahead = next((s for s in steps if s["mark"] == " " and s["who"] == "agent"), None)
    return {"closed": closed, "total": len(steps),
            "next": step and {key: step[key] for key in ("line", "stage", "who", "text")},
            "until": step["notes"].get("until") if step else None,
            "meanwhile": ahead["text"] if ahead and step["who"] == "wait" else None}


def say(report: dict) -> str:
    step = report["next"]
    if not step:
        return f"All {report['total']} steps are closed. Run `check --done`."
    text = (f"{report['closed']} of {report['total']} closed. Next ({step['who']}, "
            f"{step['stage']}, line {step['line']}): {step['text']}")
    if step["who"] == "wait":
        text += (f". Until {report['until']}" if report["until"]
                 else ". Write `| until: YYYY-MM-DD` in it")
    if report["meanwhile"]:
        text += f". Meanwhile (agent): {report['meanwhile']}"
    return text


def main(argv: list[str] | None = None) -> int:
    data = json.loads(STEPS.read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="write the path of one store")
    new.add_argument("--store", required=True, choices=sorted(data["stores"]))
    new.add_argument("--out", help="default: docs/stores/path-<store>.md")
    new.add_argument("--dry-run", action="store_true", help="print it, write nothing")
    follow = commands.add_parser("next", help="the first open step")
    check = commands.add_parser("check", help="order, proofs and dates")
    check.add_argument("--done", action="store_true", help="every step must be closed")
    for command in (follow, check):
        command.add_argument("path", help="docs/stores/path-<store>.md")
    for command in (new, follow, check):
        command.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)

    if args.command == "new":
        path, text = Path(args.out or f"docs/stores/path-{args.store}.md"), render(args.store, data)
        exists = path.exists()
        if not exists and not args.dry_run:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            except OSError as exc:
                raise ValueError(f"cannot write {path}: {exc}") from exc
        report = {"ok": not exists, "path": str(path), "dry_run": args.dry_run}
        said = (f"{path} exists: continue it with `next`" if exists
                else text if args.dry_run else f"wrote {path}")
    else:
        try:
            steps = parse(Path(args.path).read_text(encoding="utf-8"))
        except OSError as exc:
            raise ValueError(f"cannot read {args.path}: {exc}") from exc
        if args.command == "next":
            report = {"ok": True, **following(steps)}
            said = say(report)
        else:
            found = problems(steps, args.done, datetime.date.today())
            report = {"ok": not found, "problems": found}
            said = "\n".join(found) or "The path is in order."
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else said)
    return 0 if report["ok"] else 1



if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
