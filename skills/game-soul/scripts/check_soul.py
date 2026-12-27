#!/usr/bin/env python3
"""Check that a game keeps its soul: no obvious choices, a style bible, no clichés, no look-alikes.

Subcommands (each prints one JSON object with --json):
  obvious FILE [--judged]   .forjia/soul/obvious.json: every key decision discarded the five most
                            obvious options, explains its choice from the seed and does not
                            repeat the choice of another game of the person. With --judged, or
                            once 'judge' is filled: an agent that did not write the choices
                            listed the obvious options again without seeing them, compared each
                            choice with the nearest of all, and found another idea, not other
                            words for the same one. A game with a story (content.narrative in
                            the brief) also decides its ending
  bible FILE                docs/style-bible.md: every section filled, references from outside
                            video games, a palette that is not all grey, a seed trace, and no
                            reference that models repeat (assets/repeated-ideas.json) or that
                            another game of the person already used
  text PATH... [--bible F]  player-facing text with no vetoed cliché (assets/cliches.json) and
                            none of the bible's own banned phrases. The working notes of a line
                            table (meaning, context and the like) are not player-facing
  screenshots FILE          .forjia/soul/screenshot-test.json: every capture and text was described
                            blind, every track measured, and none is mistaken for a known game
  cohesion FILE --bible F   .forjia/soul/cohesion.json: every artifact of the finished game was
                            judged against each cohesion rule of its domain in the bible, every
                            domain has artifacts, and nothing breaks a rule (one game, not a
                            collage of styles)

The person's other games are the ForjIA projects (a game.yaml or .forjia/brief.json) in the folder
that holds this one. What the person asked for in their own words (quoted in .forjia/brief.json)
wins: a work or an earlier game of theirs that they named is never refused.

When the person asked for a game with no music or no sound effects (check_audio_map.py
`left_out`, read from the current folder's brief or game.yaml), the checks that need them are
dropped.

--json goes before or after the subcommand.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from soul_bible import COMMENT_RE, bible_problems, cohesion_rules, read_bible, sections
from soul_files import InputError, read_json, text
from soul_options import obvious_problems
from soul_repeats import repeated_choices, repeated_references
from soul_review import cohesion_problems, level_ids, screenshot_problems
from soul_text import text_files, text_hits

# Windows consoles default to a legacy code page; game text may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str] | None = None) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data,
                          "warnings": warnings or [], "next": None},
                         indent=2, ensure_ascii=False))
    else:
        print(summary)
        for line in data.get("problems", []):
            print(f"  problem: {line}")
        for hit in data.get("hits", []):
            print(f"  {hit['file']}:{hit['line']}: {hit['cliche']}: {hit['match']}")
        for line in warnings or []:
            print(f"  warning: {line}")
    return 0 if ok else 1


def run(args) -> int:
    if args.command == "obvious":
        data = read_json(Path(args.file), "obvious-options")
        found = obvious_problems(data, args.judged) + repeated_choices(Path(args.file), data)
        waiting = [] if found or text(data.get("judge")) else [
            "not judged yet: a fresh agent fills 'fresh', 'nearest' and 'judge', then --judged"]
        return emit(args, not found, "Every key decision pushed past the obvious." if not found
                    else f"{len(found)} problem(s) with the obvious options.",
                    {"problems": found}, waiting)
    if args.command == "bible":
        markdown = read_bible(Path(args.file))
        found, info = bible_problems(markdown)
        found += repeated_references(Path(args.file), markdown, info["allowed"])
        return emit(args, not found, "Style bible passes." if not found
                    else f"{len(found)} problem(s) in the style bible.",
                    {"problems": found, **info})
    if args.command == "text":
        allowed, banned = {}, []
        if args.bible:
            _, info = bible_problems(read_bible(Path(args.bible)))
            allowed, banned = info["allowed"], info["banned"]
        files, warnings = text_files([Path(p) for p in args.paths])
        if not files:
            return emit(args, True, "No player-facing text file found; nothing to check.",
                        {"files": 0, "hits": [], "allowed": sorted(allowed)},
                        [*warnings, "no text file found: keep player-facing text in data "
                         "files (localization) so it can be checked"])
        hits = text_hits(files, allowed, banned)
        return emit(args, not hits, f"{len(files)} file(s) checked, {len(hits)} cliché(s) found.",
                    {"files": len(files), "hits": hits, "allowed": sorted(allowed)}, warnings)
    if args.command == "cohesion":
        bible = read_bible(Path(args.bible))
        bible_found, _ = bible_problems(bible)
        rules, _ = cohesion_rules(sections(COMMENT_RE.sub("", bible)).get("cohesion"))
        if not rules:
            raise InputError(f"{args.bible} has no cohesion rules; run the bible check first")
        levels = level_ids(Path(args.levels)) if args.levels else []
        found = cohesion_problems(read_json(Path(args.file), "cohesion review"), rules,
                                  Path(args.root), levels)
        return emit(args, not found, "Every artifact follows the bible's cohesion rules."
                    if not found else f"{len(found)} cohesion problem(s).",
                    {"problems": found, "rules": sorted(rules)},
                    [f"bible: {p}" for p in bible_found])
    found = screenshot_problems(read_json(Path(args.file), "screenshot test"), Path(args.root))
    return emit(args, not found, "Nothing could be mistaken for a known game." if not found
                else f"{len(found)} problem(s) in the screenshot test.", {"problems": found})


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    main.add_argument("--json", action="store_true", help="print one JSON object")
    sub = main.add_subparsers(dest="command", required=True)
    options = sub.add_parser("obvious", help="check .forjia/soul/obvious.json")
    options.add_argument("file")
    options.add_argument("--judged", action="store_true",
                         help="fail until another agent judged the choices")
    sub.add_parser("bible", help="check docs/style-bible.md").add_argument("file")
    scan = sub.add_parser("text", help="scan player-facing text for clichés")
    scan.add_argument("paths", nargs="+")
    scan.add_argument("--bible", help="style bible: its allowed ids and banned phrases apply")
    shots = sub.add_parser("screenshots", help="check .forjia/soul/screenshot-test.json")
    shots.add_argument("file")
    shots.add_argument("--root", default=".", help="folder the artifact paths are relative to")
    together = sub.add_parser("cohesion", help="check .forjia/soul/cohesion.json")
    together.add_argument("file")
    together.add_argument("--bible", required=True, help="docs/style-bible.md: its cohesion rules")
    together.add_argument("--levels", help="docs/levels/progression.json: every level judged")
    together.add_argument("--root", default=".", help="folder the file paths are relative to")
    for command in sub.choices.values():  # SUPPRESS keeps a --json given before the subcommand
        command.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                             help="print one JSON object")
    return main


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except (InputError, AttributeError, LookupError, RecursionError, TypeError, ValueError) as exc:
        error = exc if isinstance(exc, InputError) else f"bad input: {type(exc).__name__}: {exc}"
        if args.json:
            print(json.dumps({"ok": False, "summary": str(error), "data": {}, "warnings": [],
                              "next": None}, ensure_ascii=False))
        else:
            print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
