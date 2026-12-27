#!/usr/bin/env python3
"""Review whether a game is fun to play: the core-loop card, measured play, the reviewer's scores.

Subcommands (each prints one JSON object with --json):
  loop CARD [--scope S]        the core-loop card (docs/core-loop.json) is complete before any
                               code: 3-5 loop steps, a loop length, why it is fun tied to a
                               pillar and an aesthetic, a first-minute plan, choices with
                               trade-offs, context changes, reference games backed by lesson
                               ids from the design-lessons catalogue, and every core
                               anti-pattern answered, and the depth plan: a
                               progression of steps and ids on every choice and
                               variation, so play can prove them. With --curiosity it also
                               needs the questions the player carries: one open at every
                               step until the last, each answered at a later step
  depth CARD LOG...            the game has depth in play, not only on the card: the bot
                               logs reach every progression step, see every variation,
                               take every choice with two options or more, and repeat the
                               loop (3 successes in one run, 2 kinds of success), and
                               open and answer every question of the card
  play LOG... [--out REVIEW]   bot logs (JSONL, find-the-fun bot log format) meet the play
                               rules: time to first action and first success, longest stretch
                               with nothing happening, the same success repeated, time from a
                               fail back to play, rooms where fails spike. With --out, write
                               the review file with the measures, the failed rules, the score
                               caps they set and an empty score per rubric dimension; scores
                               already written are kept
  verdict REVIEW [--floor N]   the fresh reviewer's scores are complete and honest: every
                               dimension 0-4 (or "n/a" with a reason, at most 2), evidence on
                               every score, a gap under 4, lesson ids that exist, no score above
                               the cap a failed play rule set, none under the floor

Bot log events read by play (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "run_start", "policy": "random"}
  {"run": "r1", "t": 1.2, "event": "action", "action": "jump"}
  {"run": "r1", "t": 9.0, "event": "success", "what": "coin", "room": "r1"}
  {"run": "r1", "t": 20.0, "event": "fail", "what": "fell", "room": "r2"}
  {"run": "r1", "t": 22.0, "event": "choice", "group": "upgrade", "option": "dash"}
  {"run": "r1", "t": 40.0, "event": "progress", "id": "floor-2"}
  {"run": "r1", "t": 41.0, "event": "context", "id": "moths"}
  {"run": "r1", "t": 42.0, "event": "question", "id": "who-lives-here", "state": "open"}
  {"run": "r1", "t": 95.0, "event": "run_end", "result": "win"}
The game logs `progress` when the player reaches a step of the card's progression, `context`
when a variation of the card first appears, `choice` with the card's choice id as `group`, and
`question` with state `open` when the player first meets what makes them wonder, `closed` when
the game answers it.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from fun_card import MIN_REFERENCES, loop
from fun_depth import depth
from fun_files import CATALOGUE, InputError, lesson_ids, read_json, text
from fun_play import play
from fun_rules import DIMENSIONS, caps_for

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_NA = 2
FLOOR = 2  # 2 is "competent" on the rubric; under it the game reads as a prototype


def verdict(args) -> tuple[bool, str, dict, list[str]]:
    review = read_json(Path(args.review), "review")
    scores = review.get("scores") if isinstance(review, dict) else None
    if not isinstance(scores, dict):
        raise InputError(f"{args.review}: no scores object; run play --out first")
    known = lesson_ids(Path(args.catalogue))
    failed = review.get("failed_rules") if isinstance(review.get("failed_rules"), list) else []
    # Caps come from the failed rule ids and the fixed RULES table, never from editable caps.
    caps = caps_for([f for f in failed if isinstance(f, str)])
    problems, gaps, total, reached, not_applicable = [], [], 0, 0, 0
    if not text(review.get("reviewer")):
        problems.append("reviewer: name the fresh reviewer (never the agent that built it)")
    for dim in DIMENSIONS:
        entry = scores.get(dim)
        if not isinstance(entry, dict):
            problems.append(f"{dim}: not scored")
            continue
        score = entry.get("score")
        evidence = str(entry.get("evidence") or "").strip()
        gap = str(entry.get("gap") or "").strip()
        for lid in entry.get("lessons") or []:
            if lid not in known:
                problems.append(f"{dim}: unknown lesson id {lid!r}")
        if score == "n/a":
            not_applicable += 1
            if not evidence:
                problems.append(f"{dim}: n/a needs the reason in evidence")
            continue
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            problems.append(f"{dim}: score must be 0-4 or \"n/a\", got {score!r}")
            continue
        if not evidence:
            problems.append(f"{dim}: score {score} has no evidence (a log, a capture, a measure)")
        if score < 4 and not gap:
            problems.append(f"{dim}: score {score} must name what is missing in gap")
        if dim in caps and score > caps[dim]:
            problems.append(f"{dim}: score {score} is above the cap {caps[dim]} set by a failed "
                            "play rule; fix the game or lower the score")
        if score < args.floor:
            problems.append(f"{dim}: score {score} is under the floor {args.floor}: "
                            f"{gap or 'rework this dimension'}")
        total += 4
        reached += score
        gaps.append((score, dim, gap))
    if not_applicable > MAX_NA:
        problems.append(f"{not_applicable} dimensions are n/a; at most {MAX_NA}")
    percent = round(100 * reached / total) if total else 0
    widest = [{"dimension": d, "score": s, "gap": g} for s, d, g in sorted(gaps)[:3] if s < 4]
    ok = not problems
    summary = (f"fun review reaches {percent}% of the target" if ok
               else f"{len(problems)} problem(s) in the fun review")
    return ok, summary, {"percent": percent, "widest_gaps": widest, "problems": problems}, []


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the core-loop card, the play rules on bot logs and the fun "
                    "reviewer's scores.", epilog="Exit codes: 0 pass, 1 problems, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--catalogue", default=str(CATALOGUE),
                        help="design-lessons catalogue (default: the installed one)")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("loop", help="check the core-loop card before any code")
    c.add_argument("card")
    c.add_argument("--scope", choices=tuple(MIN_REFERENCES), default="indie")
    c.add_argument("--curiosity", action="store_true",
                   help="also require the questions the player carries from step to step")
    c.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    g = sub.add_parser("play", help="measure bot logs against the play rules")
    g.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    g.add_argument("--out", help="write the review file (e.g. .forjia/fun/review.json)")
    g.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    d = sub.add_parser("depth", help="prove the card's progression, variation and choices "
                       "in bot logs")
    d.add_argument("card")
    d.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    d.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    v = sub.add_parser("verdict", help="check the fresh reviewer's scores")
    v.add_argument("review")
    v.add_argument("--floor", type=int, default=FLOOR,
                   help=f"lowest score accepted on any dimension (default {FLOOR})")
    v.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    handler = {"loop": loop, "play": play, "depth": depth, "verdict": verdict}[args.command]
    try:
        ok, summary, data, warnings = handler(args)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    return emit(args.json, ok, summary, data, warnings, 0 if ok else 1)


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
