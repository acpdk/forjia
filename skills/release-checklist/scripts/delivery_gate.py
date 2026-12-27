#!/usr/bin/env python3
"""The delivery gate: a game is not finished, packaged or QA-approved while any of these fails.

1. Feature QA (feature-qa): docs/qa/test-plan.json matches docs/mechanics.json and
   docs/menu-flow.json, every case is proven again by its own bot run
   (qa_cases.py check, rerun here), and docs/qa/coverage.md was written by
   `qa_cases.py check --report` with every case of the plan `pass` (a flow case `n/a` with its
   reason). Goals the agent wrote for itself (its own check script, its own route, a
   `.forjia/qa.json` that says "passed") are not evidence: only the test plan generated from
   the design files counts. The first delivery (`delivery: playable` in .forjia/plan.json, or
   no plan) may leave the limits, combinations and rapid-input cases `later`; a polished one
   (a polish round, or a plan with no `delivery`) needs every case.
2. Music in every state, heard: docs/audio-map.json passes check_audio_map.py plan (a title,
   play and ending state, music on title and play states) and covers every title, main menu,
   pause, game over and results screen of docs/menu-flow.json with music (pause may give a
   reasoned silence instead); the bot logs show each state's cue playing (check_audio_map.py
   play --only music, rerun here); and the sound the bridge measured at the game's real output
   stayed audible for at least 8 s in a row in one bot run, and for at least half of the time
   the bot spent on each music state, measured over at least 3 s of it. Short effects (beeps
   per event), a running AudioContext with nothing playing, and music only during play fail.
   When the person asked, in quoted words, for no music (check_audio_map.py `left_out`), only
   the plan is checked: every state is silent on purpose, and a warning says so.
3. Depth in play: docs/core-loop.json passes fun_review.py loop (a progression, variations and
   choices with ids) and the bot logs prove it (fun_review.py depth, rerun here): every
   progression step reached, every variation seen, every choice taken two ways, the loop
   repeated with two kinds of success. A first screen that looks impressive with nothing
   behind it fails.
4. Completion (game-completion): docs/completion.json covers what the person asked for and the
   bot proved it (check_completion.py play, rerun here): one run from the title through the
   opening, middle and climax to an ending and the screen after it, every ending, the lose
   screen and every piece of the genre met. A good loop with no end fails.
5. The known errors of game history (design-lessons): docs/design-review.json answers every one
   that can happen in this game (lessons.py review, rerun here), and the full bot runs meet the
   play rules that can be measured: first action, first success, quiet stretches, repeated
   successes, time to retry, difficulty spikes (fun_review.py play, rerun here). An error the
   person keeps on purpose is accepted in the review and does not block.
6. The fun gate passed: .forjia/fun-gate.json passes check_fun_gate.py --require-passed.
7. The plan is done: every task of .forjia/plan.json is finished and each judged by its judges,
   except this gate's own task, what comes after it and what is the person's. A brief with no
   plan fails. While a build task runs, only the tasks it waits for count. A skipped task is not
   a finished one: an essential task, the fun gate or a level blocks unless another task replaced
   it or the person asked not to have it, and every other cut is a warning. A verdict that is not
   what the judge answered blocks, and one nobody can prove (an agent program that does not show
   ForjIA the answers of its subagents) is a warning.
8. Credits: a CREDITS file (CREDITS, CREDITS.md or CREDITS.txt) at the project root with text,
   not only a heading; with --build, also a CREDITS file inside the build folder or zip.
9. The code of the whole project passes game-code-quality's check_code_size.py, with or without a
   plan: a game built outside the plan had no other check of its code.

A tech demo or a prototype (the brief's `deliverable`) owes only 4, 7, 8 and 9: every item it
promised to show worked in a bot run, its plan done (which reviews what it shows and sounds
like), the credits and its code. A prototype owes 6 too.

Usage:
  delivery_gate.py [--root DIR] [--runs DIR ...] [--build DIR] [--json]
--runs defaults to ROOT/.forjia/bot-runs. Exit codes: 0 pass, 1 the game may not be delivered,
2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from delivery_credits import credit_problems
from delivery_design import depth_problems, error_problems, rule_problems
from delivery_files import RUNS, InputError, sibling
from delivery_music import music_problems
from delivery_plan import completion_problems, deliverable, fun_problems, plan_problems
from delivery_qa import qa_problems

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

SMALL = ("tech-demo", "prototype")  # as check_completion.py; a prototype owes the fun gate


def maintainable_problems(root: Path, build: Path | None) -> tuple[list[str], list[str], dict]:
    code = sibling("game-orchestrator", "code_gate")
    whole_project = {"skills": [code.CODE_SKILL], "owns": []}
    problems = code.code_problems(whole_project, root)
    if build is not None and build.is_relative_to(root) and build != root:  # an engine wrote it
        shipped = f"{build.relative_to(root).as_posix()}/"
        problems = [p for p in problems if not p.startswith(shipped)]
    return problems, [], {}


def gate(root: Path, runs: list[Path] | None = None, build: Path | None = None) -> dict:
    """Every check; `ok` is true only when all of them pass."""
    if not root.is_dir():
        raise InputError(f"project folder not found: {root}")
    runs = runs or [root / RUNS]
    asked = deliverable(root)
    whole = (("feature_qa", qa_problems), ("music", music_problems), ("depth", depth_problems),
             ("signature_rule", rule_problems), ("known_errors", error_problems))
    found = [(name, check(root, runs)) for name, check in whole] if asked not in SMALL else []
    found += [("fun_gate", fun_problems(root, runs))] if asked != "tech-demo" else []
    found += [("completion", completion_problems(root, runs)), ("plan", plan_problems(root, runs)),
              ("credits", credit_problems(root, build)),
              ("code", maintainable_problems(root, build))]
    checks = {}
    for name, (problems, warnings, data) in found:
        checks[name] = {"ok": not problems, "problems": problems, "warnings": warnings, **data}
    problems = [f"{name}: {p}" for name, c in checks.items() for p in c["problems"]]
    warnings = [f"{name}: {w}" for name, c in checks.items() for w in c["warnings"]]
    return {"ok": not problems, "checks": checks, "problems": problems, "warnings": warnings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project folder (holds docs/ and .forjia/)")
    parser.add_argument("--runs", nargs="*", help=f"bot-run folders (default ROOT/{RUNS})")
    parser.add_argument("--build", help="build folder or zip to be shipped: must hold CREDITS "
                        "too")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        result = gate(root, [Path(r).resolve() for r in args.runs] if args.runs else None,
                      Path(args.build).resolve() if args.build else None)
    except InputError as exc:
        result, code = {"ok": False, "summary": str(exc), "problems": [], "warnings": []}, 2
    else:
        failed = [n for n, c in result["checks"].items() if not c["ok"]]
        result["summary"] = (f"It may be delivered: {', '.join(result['checks'])} passed."
                             if result["ok"] else
                             f"Delivery blocked: {', '.join(failed)} failed.")
        code = 0 if result["ok"] else 1
    next_step = None if code == 0 else (
        "Fix each problem in the game or its design files, rerun the bot and qa_cases.py "
        "check --report, then run this gate again. Never write a pass file yourself.")
    if args.json:
        print(json.dumps({"ok": result["ok"], "summary": result["summary"],
                          "data": {k: v for k, v in result.items()
                                   if k not in ("ok", "summary", "warnings")},
                          "warnings": result["warnings"], "next": next_step},
                         indent=2, ensure_ascii=False))
    else:
        print(result["summary"])
        for line in result["problems"]:
            print(f"  problem: {line}")
        for line in result["warnings"]:
            print(f"  warning: {line}")
    return code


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
