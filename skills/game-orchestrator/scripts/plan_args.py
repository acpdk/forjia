"""The command line of orchestrate.py."""

from __future__ import annotations

import argparse

import cold_gate
import task_gate
from plan_brief import EFFORTS
from plan_check import STATUSES
from run_models import HOST_COLUMNS, TIER_GUIDE

ROUND_EFFORT = "quick"  # passes of a polish round when the person did not choose: short, repeatable
JUDGES = (cold_gate.READER, *task_gate.JUDGES)  # who answers about a worker's task


def parser(about: str) -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=about)
    main.add_argument("--json", action="store_true", help="print one JSON object")
    sub = main.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("check-brief")
    brief.add_argument("brief")
    init = sub.add_parser("init")
    init.add_argument("--brief", required=True)
    init.add_argument("--out", required=True)
    init.add_argument("--force", action="store_true", help="replace an existing plan")
    init.add_argument("--dry-run", action="store_true", help="build and check, write nothing")
    for name in ("check", "next", "set", "add", "extend", "polish", "models", "order",
                 "notes", "grant", "verify", "verdict", "status", "report"):
        cmd = sub.add_parser(name)
        cmd.add_argument("plan")
        if name == "next":
            cmd.add_argument("--max", type=int, default=4,
                             help="workers building at once; tasks in review do not count "
                                  "(default 4)")
            cmd.add_argument("--together", action="store_true",
                             help="the host's calls return only when the last worker ends: give "
                                  "tasks of similar length, never a long one beside short ones")
        elif name == "set":
            cmd.add_argument("id")
            cmd.add_argument("status", choices=STATUSES)
            cmd.add_argument("--note")
            cmd.add_argument("--root", help="project folder for the gates")
            cmd.add_argument("--early", action="store_true",
                             help="with doing: start although what it depends on is still in "
                                  "review; `done` stays closed until that is accepted")
        elif name == "add":
            cmd.add_argument("--task", required=True, help="the task as a JSON object")
            cmd.add_argument("--replaces", metavar="ID",
                             help="every task that waits for ID also waits for the new task "
                                  "(a split or simplified version of a failed task)")
            cmd.add_argument("--feeds", metavar="ID", action="append",
                             help="this task also waits for the new task (repeatable)")
        elif name == "extend":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--dry-run", action="store_true", help="extend and check, write "
                             "nothing")
        elif name == "polish":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--effort", choices=EFFORTS, default=ROUND_EFFORT,
                             help="improvement passes of this round (default %(default)s)")
            cmd.add_argument("--dry-run", action="store_true", help="plan and check, write "
                             "nothing")
        elif name == "status":
            cmd.add_argument("--progress", help="also write this progress file")
        elif name == "models":
            cmd.add_argument("--host", choices=sorted(HOST_COLUMNS),
                             help="also name the host's model for each tier")
        elif name in ("order", "notes", "grant", "verify", "verdict"):
            cmd.add_argument("id")
            if name == "grant":
                cmd.add_argument("path", help="file or folder, from the project root")
                cmd.add_argument("--note", required=True, help="why; the judges read it")
                continue
            if name == "order":
                cmd.add_argument("--host", choices=sorted(HOST_COLUMNS),
                                 help="the agent that runs the worker with the Models table")
                cmd.add_argument("--tier", choices=list(TIER_GUIDE),
                                 help="the tier the worker really runs on, when you chose it")
                cmd.add_argument("--for", dest="judge", choices=JUDGES,
                                 help="the order of a judge, or of the cold reader of a task that "
                                      "writes what characters say, instead of the worker's")
            cmd.add_argument("--root", help="project folder for the gates")
            if name == "verdict":
                cmd.add_argument("--by", required=True, choices=JUDGES)
                cmd.add_argument("--file", default="-", help="the judge's JSON (default: stdin)")
        elif name == "report":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--decisions", default=".forjia/decisions.json")
            cmd.add_argument("--out", required=True)
            cmd.add_argument("--root", help="project folder for the gates")
    for cmd in sub.choices.values():
        cmd.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                         help="print one JSON object")
    return main
