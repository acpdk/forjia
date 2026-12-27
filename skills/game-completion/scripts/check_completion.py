#!/usr/bin/env python3
"""Check that a game is the thing the person asked for, and that it can be played to its end.

What was asked is the `deliverable` of .forjia/brief.json (or game.yaml in a guided project):
  full-game   a beginning, a middle, a climax and an ending, and the pieces of its genre
  demo        a slice with its own arc, closed on purpose; a trial (`reach`) counts as a demo
  tech-demo   named technical things shown working; no story, levels or ending owed
  prototype   one question answered by a playable test; no story, levels or ending owed
Missing means full-game, the strictest.

Subcommands (each reads the game folder --root and prints one JSON object with --json):
  plan          docs/completion.json, written before any code, owes what the deliverable owes:
                win, lose, arc, endings, what comes after, the genre's pieces
  play          the bot runs prove it: one run without cheats goes from the title through the
                opening, middle and climax to an ending, stays on it, and reaches the screen
                after it; every ending reached; the lose screen reached; every piece met.
                tech-demo and prototype: every item of `shows` met
  pieces GENRE  the pieces a genre asks for (any words: "action roguelite", "puzzle platformer")

Bot log events the game writes (the `state` events come from the bridge's game.state):
  {"event": "ending", "id": "lamp-lit"}   when an ending starts
  {"event": "piece", "id": "permadeath"}  when a genre piece happens in play
  {"event": "shown", "id": "water"}       tech-demo and prototype: an item of `shows` worked

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from completion_files import InputError
from completion_genres import asked, expected_pieces, genre_skills, genres_of, how_to_research
from completion_plan import MIN_OWN_PIECES, plan_problems
from completion_runs import RUNS, play_problems

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def run(args) -> tuple[bool, str, dict]:
    if args.command == "pieces":
        found = genres_of(args.genre)
        pieces = list(expected_pieces(args.genre).values())
        summary = f"{', '.join(found)}: {len(pieces)} pieces." if found else (
            f"Not a failure: {how_to_research(args.genre, MIN_OWN_PIECES['indie'])}.")
        return True, summary, {"genres": found, "skills": genre_skills(args.genre),
                               "pieces": pieces}
    root = Path(args.root).resolve()
    if not root.is_dir():
        raise InputError(f"game folder not found: {root}")
    want = asked(root)
    if args.command == "plan":
        problems = plan_problems(root, want)
        good = f"The contract covers what a {want['deliverable']} owes."
    else:
        problems = play_problems(root, [Path(r).resolve() for r in args.runs or []] or None)
        good = f"The bot proved this {want['deliverable']} is complete."
    return not problems, good if not problems else (
        f"{len(problems)} problem(s): this is not a complete {want['deliverable']} yet."), \
        {"asked": want, "problems": problems}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "play", "pieces"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--json", action="store_true")
        if name == "pieces":
            cmd.add_argument("genre")
            continue
        cmd.add_argument("--root", default=".", help="game folder (default: this one)")
        if name == "play":
            cmd.add_argument("--runs", nargs="*", help=f"bot-run folders (default ROOT/{RUNS})")
    args = parser.parse_args(argv)
    try:
        ok, summary, data = run(args)
        code = 0 if ok else 1
    except InputError as exc:
        ok, summary, data, code = False, str(exc), {}, 2
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        for piece in data.get("pieces", []):
            print(f"  {piece['id']}{' (core)' if piece['core'] else ''}: {piece['what']}")
        for line in data.get("problems", []):
            print(f"  problem: {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
