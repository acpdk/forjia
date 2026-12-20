#!/usr/bin/env python3
"""Search, check and apply the design lessons catalogue (patterns and anti-patterns).

Subcommands:
  find    list lessons by --area, --genre, --kind, --text and --verified-only
  check   validate the catalogue: unique kebab-case ids, required fields, kinds, areas and
          genres from fixed lists, a source citation, example years from 1900 to this year,
          boolean verified, and trigger tags on every anti-pattern
  review  read a design description (feature tags) and report the anti-patterns it triggers

The catalogue defaults to ../assets/lessons.json next to this script; --catalogue overrides it.

Usage:
  lessons.py find [--area A] [--genre G] [--kind pattern|anti-pattern] [--text WORDS] [--json]
  lessons.py check [--json]
  lessons.py review DESIGN.json [--json]
Exit codes: 0 ok, 1 problems found (check failures, triggered anti-patterns), 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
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
         "multiplayer-social", "monetisation", "session-time", "accessibility", "production")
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


def design_tags(design) -> tuple[list[str], list[dict]]:
    """Feature tags and accepted (id, reason) exceptions from a design description."""
    if isinstance(design, list):
        features, accepted = design, []
    elif isinstance(design, dict):
        features, accepted = design.get("features"), design.get("accepted", [])
    else:
        raise InputError("The design must be a list of feature tags or an object with "
                         "'features'.")
    if not isinstance(features, list) or not all(isinstance(t, str) for t in features):
        raise InputError("'features' must be a list of tag strings.")
    if not isinstance(accepted, list) or not all(
            isinstance(a, dict) and isinstance(a.get("id"), str) for a in accepted):
        raise InputError("'accepted' must be a list of objects with 'id' and 'reason'.")
    return [t.strip().lower() for t in features if t.strip()], accepted


def review(lessons: list[dict], design) -> tuple[list[str], list[str], dict]:
    tags, accepted = design_tags(design)
    reasons = {a["id"]: a.get("reason") for a in accepted}
    known = {t for e in lessons for t in e.get("triggers", [])}
    by_id = {e["id"]: e for e in lessons}
    problems: list[str] = []
    warnings: list[str] = []
    hits = []
    for entry in lessons:
        matched = sorted(set(entry.get("triggers", [])) & set(tags))
        if not matched:
            continue
        hit = {"id": entry["id"], "title": entry["title"], "matched": matched,
               "how_to_avoid": entry["how_to_avoid"], "source": entry["source"]["citation"],
               "accepted": entry["id"] in reasons}
        hits.append(hit)
        line = f"{entry['id']} ({', '.join(matched)}): {entry['how_to_avoid']}"
        if entry["id"] not in reasons:
            problems.append(line)
        elif not text(reasons[entry["id"]]):
            problems.append(f"{entry['id']}: accepted without a 'reason'")
        else:
            warnings.append(f"accepted {entry['id']}: {reasons[entry['id']]}")
    for tag in sorted(set(tags) - known):
        warnings.append(f"tag '{tag}' matches no anti-pattern trigger")
    for lid in sorted(set(reasons) - set(by_id)):
        warnings.append(f"accepted id '{lid}' is not in the catalogue")
    return problems, warnings, {"features": tags, "anti_patterns": hits}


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
    design = read_json(Path(args.design), "Design")
    problems, warnings, data = review(lessons, design)
    data["problems"] = problems
    ok = not problems
    summary = ("No anti-pattern triggered." if ok
               else f"{len(problems)} anti-pattern(s) triggered.")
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
    r = sub.add_parser("review", parents=[common], help="flag anti-patterns in a design")
    r.add_argument("design", help="design JSON: a list of tags or {\"features\": [...]}")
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
    sys.exit(main())
