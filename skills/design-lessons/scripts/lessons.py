#!/usr/bin/env python3
"""Search, check and apply the design lessons catalogue (patterns and anti-patterns).

Subcommands:
  find    list lessons by --area, --genre, --kind, --text and --verified-only
  check   validate the catalogue: unique kebab-case ids, required fields, kinds, areas and
          genres from fixed lists, a source citation, example years from 1900 to this year,
          boolean verified, and trigger tags on every anti-pattern
  review  every anti-pattern that can happen in the game (its genres and `any`) has an answer in
          the design review: how this game avoids it, or {"accepted": "why it stays"}. An
          unanswered one is printed with its signs and a way out. The answers of core-loop.json,
          in the same folder, count. --areas reviews only those areas

The catalogue defaults to ../assets/lessons.json next to this script; --catalogue overrides it.

Usage:
  lessons.py find [--area A] [--genre G] [--kind pattern|anti-pattern] [--text WORDS] [--json]
  lessons.py check [--json]
  lessons.py review DESIGN.json [--areas A,B] [--json]
Exit codes: 0 ok, 1 problems found (check failures, unanswered anti-patterns), 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; titles hold accents and dashes.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DEFAULT_CATALOGUE = Path(__file__).resolve().parent.parent / "assets" / "lessons.json"
MAX_BYTES = 2_000_000  # the catalogue is ~100 KB; anything this big is not a catalogue
KINDS = ("pattern", "anti-pattern")
AREAS = ("core-loop", "game-feel", "pacing", "onboarding", "level-design", "combat",
         "progression-economy", "difficulty-fairness", "randomness", "narrative", "ui-ux",
         "multiplayer-social", "monetisation", "session-time", "accessibility", "production",
         "art", "audio", "animation", "camera", "controls")
TEAM_AREAS = ("production",)  # errors of the team, not of the game: reviewed at milestones
# Areas a whole game can lack; the rest exist in every game.
OPTIONAL_AREAS = ("combat", "progression-economy", "randomness", "narrative",
                  "multiplayer-social", "monetisation")
MIN_ANSWER_WORDS = 5  # shorter says "avoided", not how; common practice
GENRES = ("any", "action", "adventure", "card-game", "fighting", "fps-shooter", "horror",
          "live-service", "mmo", "mobile", "multiplayer", "platformer", "puzzle", "racing",
          "roguelike", "rpg", "simulation", "sports", "strategy", "survival", "tower-defense",
          "visual-novel")
YEARS = (1900, datetime.date.today().year)  # board games count; no future releases
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
COMMON = ("title", "summary")
BY_KIND = {"pattern": ("when_to_use", "how_to_apply"),
           "anti-pattern": ("why_it_fails", "how_to_avoid")}
TEXT_FIELDS = ("id", "title", "summary", "when_to_use", "how_to_apply", "why_it_fails",
               "how_to_avoid")


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    try:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{what} is larger than {MAX_BYTES} bytes: {path}")
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc


def load_catalogue(path: Path) -> list:
    data = read_json(path, "Catalogue")
    if not isinstance(data, dict) or not isinstance(data.get("lessons"), list):
        raise InputError("The catalogue must be a JSON object with a 'lessons' list.")
    return data["lessons"]


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def string_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(text(v) for v in value)


def check_entry(index: int, entry, seen: set[str], problems: list[str]) -> None:
    if not isinstance(entry, dict):
        problems.append(f"lessons[{index}]: must be an object")
        return
    lid = entry.get("id")
    name = f"'{lid}'" if isinstance(lid, str) else f"lessons[{index}]"
    if not (isinstance(lid, str) and KEBAB.fullmatch(lid)):
        problems.append(f"{name}: 'id' must be kebab-case (lowercase words joined by '-')")
    elif lid in seen:
        problems.append(f"{name}: duplicate id")
    else:
        seen.add(lid)
    kind = entry.get("kind")
    if kind not in KINDS:
        problems.append(f"{name}: 'kind' must be one of {', '.join(KINDS)}; got {kind!r}")
    if entry.get("area") not in AREAS:
        problems.append(f"{name}: 'area' must be one of {', '.join(AREAS)}; "
                        f"got {entry.get('area')!r}")
    for field in COMMON + BY_KIND.get(kind if isinstance(kind, str) else "", ()):
        if not text(entry.get(field)):
            problems.append(f"{name}: '{field}' must be a non-empty string")
    source = entry.get("source")
    if not (isinstance(source, dict) and text(source.get("citation"))):
        problems.append(f"{name}: 'source' must be an object with a non-empty 'citation'")
    elif "url" in source and not (isinstance(source["url"], str)
                                  and source["url"].startswith("https://")):
        problems.append(f"{name}: 'source.url' must be an https:// URL")
    if not isinstance(entry.get("verified"), bool):
        problems.append(f"{name}: 'verified' must be true or false")
    check_examples(name, entry.get("examples"), problems)
    genres = entry.get("genres")
    if not string_list(genres):
        problems.append(f"{name}: 'genres' must be a non-empty list of strings")
    else:
        unknown = sorted({g for g in genres if g not in GENRES})
        if unknown:
            problems.append(f"{name}: unknown genre(s) {', '.join(unknown)} "
                            f"(use {', '.join(GENRES)})")
    triggers = entry.get("triggers")
    if kind == "anti-pattern":
        if not string_list(triggers) or not all(KEBAB.fullmatch(t) for t in triggers):
            problems.append(f"{name}: anti-patterns need 'triggers', a non-empty list of "
                            "kebab-case tags")
    elif triggers is not None:
        problems.append(f"{name}: only anti-patterns carry 'triggers'")
    skill = entry.get("skill")
    if skill is not None and not (isinstance(skill, str) and KEBAB.fullmatch(skill)):
        problems.append(f"{name}: 'skill' must be a kebab-case skill name")


def check_examples(name: str, examples, problems: list[str]) -> None:
    if not isinstance(examples, list) or not examples:
        problems.append(f"{name}: 'examples' must be a non-empty list")
        return
    for i, example in enumerate(examples):
        if not (isinstance(example, dict) and text(example.get("title"))):
            problems.append(f"{name}: examples[{i}] needs a 'title'")
            continue
        year = example.get("year")
        if isinstance(year, bool) or not isinstance(year, int) or \
                not YEARS[0] <= year <= YEARS[1]:
            problems.append(f"{name}: examples[{i}] '{example['title']}' year must be a whole "
                            f"number from {YEARS[0]} to {YEARS[1]}; got {year!r}")
        if "verified" in example and not isinstance(example["verified"], bool):
            problems.append(f"{name}: examples[{i}] 'verified' must be true or false")


def check(lessons: list) -> tuple[list[str], dict]:
    problems: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(lessons):
        check_entry(index, entry, seen, problems)
    if not lessons:
        problems.append("the catalogue has no lessons")
    entries = [e for e in lessons if isinstance(e, dict)]
    data = {"lessons": len(lessons),
            "patterns": sum(e.get("kind") == "pattern" for e in entries),
            "anti_patterns": sum(e.get("kind") == "anti-pattern" for e in entries),
            "verified": sum(e.get("verified") is True for e in entries),
            "areas": {a: sum(e.get("area") == a for e in entries) for a in AREAS}}
    return problems, data


def valid_lessons(path: Path) -> list[dict]:
    lessons = load_catalogue(path)
    problems, _ = check(lessons)
    if problems:
        raise InputError(f"The catalogue has {len(problems)} problem(s); run "
                         f"'lessons.py check' first. First: {problems[0]}")
    return lessons


def haystack(entry: dict) -> str:
    parts = [entry.get(f, "") for f in TEXT_FIELDS]
    parts += [e["title"] for e in entry["examples"]] + entry.get("triggers", [])
    return " ".join(parts).lower()


def find(lessons: list[dict], args) -> list[dict]:
    words = (args.text or "").lower().split()
    found = []
    for entry in lessons:
        if args.area and entry["area"] != args.area:
            continue
        if args.kind and entry["kind"] != args.kind:
            continue
        if args.genre and args.genre not in entry["genres"] and "any" not in entry["genres"]:
            continue
        if args.verified_only and entry["verified"] is not True:
            continue
        if words and not all(w in haystack(entry) for w in words):
            continue
        found.append(entry)
    return found


def read_design(design, card) -> tuple[list[str], dict, dict]:
    """(genres, answers by lesson id, areas the game does not have with their reason). The answers
    of the core-loop card count too, so nothing is answered twice."""
    if not isinstance(design, dict):
        raise InputError('The design must be an object: {"genres": [...], "answers": {...}}.')
    genres, answers, absent = (design.get(k, d) for k, d in
                               (("genres", None), ("answers", {}), ("not_in_game", {})))
    if not string_list(genres) or not set(genres) <= set(GENRES):
        raise InputError(f"'genres' must list the nearest of {', '.join(GENRES)}; 'any' alone "
                         "asks for every known error.")
    if not isinstance(answers, dict) or not isinstance(absent, dict):
        raise InputError("'answers' and 'not_in_game' must be objects.")
    known = card.get("anti_patterns") if isinstance(card, dict) else None
    return genres, {**(known if isinstance(known, dict) else {}), **answers}, absent


def concerns(entry: dict, genres: list[str], areas: list[str]) -> bool:
    """The known error can happen in this game, so the design owes it an answer."""
    if entry["kind"] != "anti-pattern":
        return False
    if entry["area"] not in areas if areas else entry["area"] in TEAM_AREAS:
        return False
    return genres == ["any"] or bool({"any", *genres} & set(entry["genres"]))


def answer_problem(entry: dict, answer) -> str | None:
    if isinstance(answer, dict):
        return None if text(answer.get("accepted")) else "accepted without a reason"
    if not text(answer):
        return (f"no answer. {entry['title']}; signs: {', '.join(entry['triggers'])}. One way "
                f"out: {entry['how_to_avoid']}")
    if len(answer.split()) < MIN_ANSWER_WORDS or answer.strip() == entry["how_to_avoid"]:
        return "the answer must say what this game does, in its own words"
    return None


def review(lessons: list[dict], design, card=None, areas=()) -> tuple[list[str], list[str], dict]:
    """Every known error that can happen in this game has an answer: how the game avoids it, or
    why the person keeps it."""
    genres, answers, absent = read_design(design, card)
    problems, warnings = [], []
    for area, reason in absent.items():
        if area not in OPTIONAL_AREAS or not text(reason):
            problems.append(f"not_in_game.{area}: only {', '.join(OPTIONAL_AREAS)} can be left "
                            "out, each with its reason")
    owed = [e for e in lessons if concerns(e, genres, list(areas)) and e["area"] not in absent]
    seen: dict[str, str] = {}
    accepted = {}
    for entry in owed:
        lid, answer = entry["id"], answers.get(entry["id"])
        problem = answer_problem(entry, answer)
        if problem:
            problems.append(f"{lid}: {problem}")
        elif isinstance(answer, dict):
            accepted[lid] = answer["accepted"]
            warnings.append(f"accepted {lid}: {answer['accepted']}")
        elif (key := " ".join(answer.lower().split())) in seen:
            problems.append(f"{lid}: the same answer as {seen[key]}; each error needs its own")
        else:
            seen[key] = lid
    unknown = sorted(set(answers) - {e["id"] for e in lessons})
    problems += [f"{lid}: not an id of the catalogue" for lid in unknown]
    return problems, warnings, {"owed": [e["id"] for e in owed], "accepted": accepted}


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str], lines: list[str]):
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
        return
    print(summary)
    for line in lines:
        print(f"  {line}")
    for line in warnings:
        print(f"  warning: {line}")


def entry_line(entry: dict) -> str:
    games = ", ".join(f"{e['title']} ({e['year']})" for e in entry["examples"])
    mark = "" if entry["verified"] else " (unverified)"
    return f"[{entry['kind']}] {entry['id']} ({entry['area']}): {entry['title']}{mark} - {games}"


def run(args) -> int:
    catalogue = Path(args.catalogue) if args.catalogue else DEFAULT_CATALOGUE
    if args.command == "check":
        problems, data = check(load_catalogue(catalogue))
        data["problems"] = problems
        ok = not problems
        summary = (f"Catalogue passes: {data['lessons']} lessons ({data['patterns']} patterns, "
                   f"{data['anti_patterns']} anti-patterns, {data['verified']} verified)."
                   if ok else f"{len(problems)} catalogue problem(s).")
        emit(args, ok, summary, data, [], [f"problem: {p}" for p in problems])
        return 0 if ok else 1
    lessons = valid_lessons(catalogue)
    if args.command == "find":
        found = find(lessons, args)
        emit(args, True, f"{len(found)} lesson(s) match.", {"lessons": found}, [],
             [entry_line(e) for e in found])
        return 0
    path = Path(args.design)
    areas = [a for a in (args.areas or "").split(",") if a]
    if not set(areas) <= set(AREAS):
        raise InputError(f"--areas must be from {', '.join(AREAS)}")
    card = path.with_name("core-loop.json")
    problems, warnings, data = review(lessons, read_json(path, "Design"), read_json(
        card, "Core-loop card") if card.is_file() else None, areas)
    data["problems"] = problems
    ok = not problems
    summary = (f"All {len(data['owed'])} known errors of this kind of game have an answer." if ok
               else f"{len(problems)} problem(s) in the answers to {len(data['owed'])} known "
                    "errors.")
    emit(args, ok, summary, data, warnings, [f"problem: {p}" for p in problems])
    return 0 if ok else 1


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    main.add_argument("--catalogue", help="catalogue JSON (default: assets/lessons.json)")
    sub = main.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="print one JSON object")
    common.add_argument("--catalogue", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    f = sub.add_parser("find", parents=[common], help="list matching lessons")
    f.add_argument("--area", choices=AREAS)
    f.add_argument("--genre", choices=GENRES)
    f.add_argument("--kind", choices=KINDS)
    f.add_argument("--text", help="words that must all appear in the lesson")
    f.add_argument("--verified-only", action="store_true", help="only verified lessons")
    sub.add_parser("check", parents=[common], help="validate the catalogue")
    r = sub.add_parser("review", parents=[common], help="every known error has an answer")
    r.add_argument("design", help='design review JSON: {"genres": [...], "answers": {...}}')
    r.add_argument("--areas", help="only these areas, comma-separated")
    return main


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except InputError as exc:
        if args.json:
            print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                              "next": None}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
