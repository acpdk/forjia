#!/usr/bin/env python3
"""Check that the game is really built for each device it ships on: PC and mobile are not alike.

The brief (.forjia/brief.json) or game.yaml names the devices, their screens and orientation:

  "platform": {"profiles": [
     {"device": "pc", "orientation": "landscape", "resolutions": ["1920x1080"]},
     {"device": "mobile", "orientation": "portrait", "resolutions": ["1080x2400", "1536x2048"]}]}

The platform plan (docs/platform.json, written in the design phase) turns each profile into
rules a worker and a bot can test: input per action, UI sizes, session, performance, levels,
and how the mechanics change. Format and defaults: references/profiles.md.

Subcommands (each prints one JSON object with --json):
  brief FILE                       the "platform" object of a brief or of game.yaml (JSON) is
                                   valid and agrees with its targets (game.yaml's answers file,
                                   .forjia/answers.json, holds it under "game")
  plan PLAN --brief FILE           every profile of the brief is planned on every axis, each
                                   device's rules hold (touch on mobile, keyboard and mouse on
                                   PC, sizes, session, budgets), and a mobile profile is never
                                   the PC one with touch added; a game for phone browsers also
                                   names its 'browser_page', the size left between the bars
                                   (--built: the game is being built, so the rules a design
                                   made with an older ForjIA never met are listed in 'later'
                                   and only warn; the delivery stage checks without it)
  ui DUMP... --plan PLAN           UI layout dumps from the engine: every planned screen at every
                                   resolution of its device, touch targets and text big enough,
                                   nothing outside the screen or the phone's safe area
                                   (--screens a,b judges and asks for only those screens, so a
                                   task proves the ones it owns while others are not built)
  captures DIR --plan PLAN         DIR holds <device>-<W>x<H>-<screen>.png for every resolution
                                   of every profile for every planned screen, each PNG at its
                                   stated size (also takes --screens)

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from platform_plan import later_problems, plan_problems, planned_devices, wanted_devices
from platform_profile import InputError, platform_of, profile_problems, read_json, targets_of
from platform_screens import capture_problems, owned_screens, plan_profiles, ui_problems

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str] | None = None) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data,
                          "warnings": warnings or [], "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for problem in data.get("problems", []):
            print(f"  - {problem}")
        for warning in warnings or []:
            print(f"  warning: {warning}")
    return 0 if ok else 1


def run(args) -> int:
    warnings: list[str] = []
    later: list[str] = []
    if args.command == "brief":
        doc = read_json(Path(args.file), "brief")
        if not isinstance(doc, dict):
            raise InputError("the brief must be a JSON object")
        problems = profile_problems(platform_of(doc), targets_of(doc))
        what = "platform"
    elif args.command == "plan":
        plan = read_json(Path(args.plan), "platform plan")
        doc = read_json(Path(args.brief), "brief")
        if not isinstance(doc, dict):
            raise InputError("the brief must be a JSON object")
        platform = platform_of(doc)
        problems = profile_problems(platform, targets_of(doc))
        more, warnings = plan_problems(plan, platform)
        later, warn = later_problems(plan, wanted_devices(platform), targets_of(doc))
        problems += more + ([] if args.built else later)
        warnings += warn + (later if args.built else [])
        what = f"{len(planned_devices(platform))} profile(s)"
    elif args.command == "ui":
        profiles, planned = plan_profiles(read_json(Path(args.plan), "platform plan"))
        screens = owned_screens(args.screens, planned)
        problems, count = ui_problems([Path(p) for p in args.dumps], profiles, screens,
                                      args.screens is not None)
        what = f"{count} UI dump(s), {len(screens)} of {len(planned)} screens"
    else:
        profiles, planned = plan_profiles(read_json(Path(args.plan), "platform plan"))
        screens = owned_screens(args.screens, planned)
        problems, count = capture_problems(Path(args.folder), profiles, screens,
                                           args.screens is not None)
        what = f"{count} capture(s), {len(screens)} of {len(planned)} screens"
    summary = f"{what}: " + ("pass" if not problems else f"{len(problems)} problem(s)")
    return emit(args, not problems, summary, {"problems": problems,
                **({"later": later} if later and args.built else {})}, warnings)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = root.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("brief", help="check the platform object of a brief")
    brief.add_argument("file")
    plan = sub.add_parser("plan", help="check docs/platform.json against the brief")
    plan.add_argument("plan")
    plan.add_argument("--brief", required=True,
                      help=".forjia/brief.json, or .forjia/answers.json in a guided game")
    plan.add_argument("--built", action="store_true",
                      help="the game is already being built: newer rules only warn, in 'later'")
    ui = sub.add_parser("ui", help="check UI layout dumps (files or folders of .json)")
    ui.add_argument("dumps", nargs="+")
    ui.add_argument("--plan", required=True)
    captures = sub.add_parser("captures", help="check a folder of captures per resolution")
    captures.add_argument("folder")
    captures.add_argument("--plan", required=True)
    for cmd in (ui, captures):
        cmd.add_argument("--screens", metavar="A,B", help="judge and ask for only these screens of "
                         "the plan: the ones a task owns (default: all)")
    for cmd in (brief, plan, ui, captures):
        cmd.add_argument("--json", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except (InputError, TypeError, AttributeError, KeyError, ValueError, OSError) as exc:
        if args.json:
            print(json.dumps({"ok": False, "summary": f"bad input: {exc}", "data": {},
                              "warnings": [], "next": None}))
        else:
            print(f"bad input: {exc}", file=sys.stderr)
        return 2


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
