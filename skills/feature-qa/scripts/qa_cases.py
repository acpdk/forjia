#!/usr/bin/env python3
"""Test plan of every mechanic, menu screen, button and game flow, and proof each one works.

`plan` turns the mechanics sheet (docs/mechanics.json) and the menu flow (docs/menu-flow.json)
into docs/qa/test-plan.json: one case per mechanic (and its limits when core), per mechanic
interaction, per menu screen, per menu item, per destructive item (cancel changes nothing) and
per game flow the menus imply (pause, game over and retry, results, settings that persist,
save and continue, new game, rapid input). An item shown only in some states (`when` in the menu
flow) and a default focus that depends on it give cases with that `state`, except the states the
flow lists in `never`. A case is proven only
by a bot route that presses the game's own controls (playthrough-bot) and a passing run of that
exact route.

`check` reads the plan, each case's route (docs/qa/cases/<id>.json) and the bot runs, and
fails a case when:
- its route is missing, is not a scripted route with goal_at "end", or its level is not
  "qa.<case id>";
- the route checks nothing before the first input or nothing after the last one, or no state
  key checked before differs after (the input changed nothing the test can see); steady cases
  (cancel, rapid input) need the same key equal before and after instead;
- a screen case never checks ui.screen and, where there is a focus (never on a phone), ui.focus,
  an item case that opens a screen never
  checks that ui.screen after an input, a mechanic case checks only ui.* keys;
- a case with a `state` never checks it before its last input;
- no run played it, the newest run played an older version of the route, or that run did not
  win, used cheats or logged engine errors. A case about a failure (a load that breaks) names the
  errors it must log in its route's `expected_errors`, and `check` lists them as warnings.

`--delivery playable` is the first delivery: cases of mechanic limits, combinations and rapid
input that are not proven get the status `later` instead of failing, and wait for the polish
round. Everything else (each mechanic, screen, button, cancel and flow) must pass in every
delivery. The default, `polished`, needs every case.

Usage:
  qa_cases.py plan [--mechanics M.json] [--menus F.json] [--out PLAN] [--check] [--json]
  qa_cases.py check PLAN [--runs DIR ...] [--only KINDS] [--routes-only]
                    [--delivery playable|polished] [--report MD] [--json]
Exit codes: 0 pass, 1 problems (or a stale plan with --check), 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from qa_check import KINDS, check_plan, find_runs, report_markdown
from qa_files import InputError, read_json
from qa_plan import CASES_DIR, build_plan

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DEFAULT_PLAN = "docs/qa/test-plan.json"
DELIVERIES = ("polished", "playable")


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list, next_step) -> None:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": next_step}, indent=2, ensure_ascii=False))
        return
    print(summary)
    for line in data.get("problems", []):
        print(f"  problem: {line}")
    for line in warnings:
        print(f"  warning: {line}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    plan_p = sub.add_parser("plan", help="write the test plan from the design files")
    plan_p.add_argument("--mechanics", help="docs/mechanics.json")
    plan_p.add_argument("--menus", help="docs/menu-flow.json")
    plan_p.add_argument("--out", default=DEFAULT_PLAN)
    plan_p.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 when a case would be added, changed or removed")
    plan_p.add_argument("--json", action="store_true")
    check_p = sub.add_parser("check", help="prove every case with its route and bot run")
    check_p.add_argument("plan")
    check_p.add_argument("--runs", nargs="*", default=[".forjia/bot-runs"])
    check_p.add_argument("--only", help="comma-separated kinds: " + ",".join(KINDS))
    check_p.add_argument("--routes-only", action="store_true",
                         help="check the routes only, before any run")
    check_p.add_argument("--delivery", choices=DELIVERIES, default="polished",
                         help="playable: limits, combinations and rapid input may wait")
    check_p.add_argument("--report", help="write a Markdown table of every case")
    check_p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            return plan_command(args)
        return check_command(args)
    except (InputError, ValueError, TypeError) as exc:
        emit(args.json, False, str(exc), {}, [], None)
        return 2


def plan_command(args) -> int:
    out = Path(args.out)
    old = read_json(out, "Test plan") if out.is_file() else None
    plan, diff = build_plan(Path(args.mechanics) if args.mechanics else None,
                            Path(args.menus) if args.menus else None, old)
    counts = {k: sum(c["kind"] == k for c in plan["cases"]) for k in KINDS}
    data = {"cases": len(plan["cases"]), "by_kind": {k: n for k, n in counts.items() if n},
            **diff, "plan": str(out)}
    if args.check:
        stale = bool(diff["added"] or diff["changed"] or diff["removed"]) or old is None
        data["problems"] = ([f"case to add: {c}" for c in diff["added"]]
                            + [f"case whose state or focus changed: {c}" for c in diff["changed"]]
                            + [f"case to remove: {c}" for c in diff["removed"]])
        emit(args.json, not stale, "The test plan is out of date with the design files."
             if stale else "The test plan covers every mechanic, screen, item and flow.",
             data, [], "Run qa_cases.py plan without --check, then write the new routes."
             if stale else None)
        return 1 if stale else 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    emit(args.json, True, f"Wrote {len(plan['cases'])} cases to {out}.", data, [],
         f"Write one route per case in {CASES_DIR}/ (feature-qa, step 3).")
    return 0


def check_command(args) -> int:
    plan = read_json(Path(args.plan), "Test plan")
    if not isinstance(plan, dict):
        raise InputError("the test plan must be a JSON object with a 'cases' list")
    only = {k.strip() for k in args.only.split(",")} if args.only else None
    if only and only - set(KINDS):
        raise InputError(f"--only: unknown kind(s) {', '.join(sorted(only - set(KINDS)))}")
    runs = None if args.routes_only else find_runs(args.runs)
    rows, problems, warnings = check_plan(plan, runs, only, args.delivery)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(report_markdown(rows), encoding="utf-8")
    done = sum(r["status"] in ("pass", "route ok", "n/a") for r in rows)
    what = "routes are valid" if args.routes_only else "cases are proven by a bot run"
    later = [r["id"] for r in rows if r["status"] == "later"]
    ok = not problems
    summary = (f"All {len(rows) - len(later)} {what}."
               + (f" {len(later)} wait for the polish round." if later else "") if ok
               else f"{len(problems)} of {len(rows)} cases fail; {done} pass.")
    emit(args.json, ok, summary,
         {"cases": rows, "passed": done, "total": len(rows), "problems": problems,
          "later": later}, warnings,
         None if ok else "File each failing case as an issue with its failed step and capture; "
         "fix the game, not the expectation, unless the case's check shows the route was wrong; "
         "then run the route again.")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        at = traceback.extract_tb(exc.__traceback__)[-1]
        said = (f"bad input: {type(exc).__name__}: {exc} "
                f"(line {at.lineno} of {Path(at.filename).name})")
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
