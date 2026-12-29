#!/usr/bin/env python3
"""Look for a rule among the rules of shipped games, to learn if it exists and where.

Subcommands (prints one JSON object with --json):
  search SAID...   the entries of the Game Mechanic Compendium that share the most words with
                   SAID, each with its definition, its page and the games that have it. Each SAID
                   is one way, in English and in quotes, of telling what the player does, with no
                   theme. Several ways find more than one [--limit N]

Only for a rule that is already written: the list is never a place to take ideas from. It
compares words, not meanings: a match has to be read, and no match does not make a rule new.

It downloads the catalogue (https://compendium.tallmove.com, CC BY 4.0) and, when the folder has
a .forjia, keeps it in .forjia/cache/known-rules.json for 30 days.

Exit codes: 0 searched, 1 not searched (the catalogue cannot be read), 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
import time
import traceback
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

SITE = "https://compendium.tallmove.com"
CREDIT = f"Game Mechanic Compendium, James West Jr., CC BY 4.0, {SITE}"
# file of entries -> file of the games that have them
FILES = {"mechanics": "examples", "abilities": "ability-examples", "crafting": "crafting-examples",
         "scaling": "scaling-examples", "synergies": "synergy-examples",
         "weapons": "weapon-examples", "systems": "system-examples"}
ENTRY = ("id", "name", "status", "definition", "aliases", "url")
GAME = ("title", "year", "note")
CACHE = Path(".forjia/cache/known-rules.json")
CACHE_DAYS = 30  # common practice
MAX_BYTES = 30_000_000
TIMEOUT_S = 60
WEIGHTS = {"name": 3, "definition": 2, "games": 1}  # common practice: a name says more than a note
GAMES_SHOWN = 3
STOP = set(re.findall(r"\w+", """
    a an and are as at be been but by can each every for from game games has have if in into is it
    its may more must no not of off on one only or other others out over own player players so some
    such than that the their them then there these they this those to up use used uses using what
    when where which while who with without you your"""))


class NotSearched(Exception):
    pass


def http_get(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "forjia"}), timeout=TIMEOUT_S) as reply:
        data = reply.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise NotSearched(f"{url} is too large")
    return data


# ---------------------------------------------------------------- the catalogue


def table(name: str, columns: tuple[str, ...], opener) -> list[dict]:
    text = opener(f"{SITE}/data/{name}.csv").decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    if not rows or any(row.get(column) is None for row in rows for column in columns):
        raise NotSearched(f"{name}.csv has changed its format: it needs the columns "
                          f"{', '.join(columns)}")
    return rows


def download(opener) -> list[dict]:
    entries = []
    for kind, examples in FILES.items():
        games: dict[str, list[dict]] = {}
        for row in table(examples, GAME, opener):
            owner = next(iter(row.values()))  # the first column is the id of the entry
            games.setdefault(owner, []).append({key: row[key] for key in GAME})
        entries += [{"kind": kind, **{key: row[key] for key in ENTRY},
                     "games": games.get(row["id"], [])} for row in table(kind, ENTRY, opener)]
    return entries


def kept(cache: Path) -> tuple[list[dict], float] | None:
    """The copy on disk and its age in days; a broken one counts as none."""
    try:
        entries = json.loads(cache.read_text(encoding="utf-8"))["entries"]
        documents(entries)
        return entries, (time.time() - cache.stat().st_mtime) / 86400
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return None


def catalogue(cache: Path, opener) -> tuple[list[dict], list[str]]:
    copy = kept(cache)
    if copy and copy[1] < CACHE_DAYS:
        return copy[0], []
    try:
        entries = download(opener)
    except (OSError, ValueError, csv.Error, NotSearched) as error:
        if copy:
            return copy[0], [f"the catalogue cannot be read now ({error}): this is the copy of "
                             f"{copy[1]:.0f} days ago"]
        raise NotSearched(str(error)) from None
    if cache.parent.parent.is_dir():
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps({"credit": CREDIT, "entries": entries}, ensure_ascii=False),
                         encoding="utf-8")
    return entries, []


# ---------------------------------------------------------------- the search


def stem(word: str) -> str:
    for end in ("ing", "ies", "ied", "es", "ed", "s", "e", "y"):
        if word.endswith(end) and len(word) - len(end) >= 3:
            word = word[:-len(end)]
            break
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word


def stems(text: str) -> set[str]:
    return {stem(w) for w in re.findall(r"\w+", text.lower()) if w not in STOP and len(w) > 1}


def documents(entries: list[dict]) -> list[dict[str, set[str]]]:
    return [{"name": stems(f"{e['name']} {e['aliases'].replace('|', ' ')}"),
             "definition": stems(e["definition"]),
             "games": stems(" ".join(g["note"] for g in e["games"]))} for e in entries]


def search(entries: list[dict], said: list[str], limit: int) -> list[dict]:
    read = documents(entries)
    common = Counter(word for parts in read for word in set().union(*parts.values()))
    rare = {word: math.log(len(entries) / count) for word, count in common.items()}
    found = []
    for entry, parts in zip(entries, read, strict=True):
        best, shared = 0.0, set()
        for wanted in map(stems, said):
            both = wanted & set().union(*parts.values())
            if len(both) < min(2, len(wanted)):
                continue
            score = sum(rare[word] * max(weight for part, weight in WEIGHTS.items()
                                         if word in parts[part]) for word in both)
            score /= sum(rare.get(word, math.log(len(entries))) for word in wanted) or 1
            if score > best:
                best, shared = score, both
        if best:
            found.append((best, entry, shared))
    found.sort(key=lambda row: (-row[0], row[1]["name"]))
    return [{"name": e["name"], "kind": e["kind"], "status": e["status"],
             "definition": e["definition"], "page": SITE + e["url"], "shares": sorted(shared),
             "games": sorted(e["games"], key=lambda g: -len(stems(g["note"]) & shared))
             [:GAMES_SHOWN]}
            for _, e, shared in found[:limit]]


def main(argv: list[str] | None = None, opener=http_get) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("search")
    one.add_argument("said", nargs="+", help="what the player does, in English, without the theme")
    one.add_argument("--limit", type=int, default=8)
    one.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    facts, warnings, after = {}, [], None
    if args.limit < 1 or any(len(stems(s)) < 2 for s in args.said):
        code, summary = 2, ("--limit must be 1 or more, and each way of telling the rule needs two "
                            "or more words that say something, in quotes")
    else:
        try:
            entries, warnings = catalogue(CACHE, opener)
            rules = search(entries, args.said, args.limit)
            code, facts = 0, {"rules": rules, "searched": len(entries), "credit": CREDIT}
            summary = (f"Closest in words: {len(rules)} of {len(entries)} known rules."
                       if rules else
                       f"None of {len(entries)} known rules shares enough words with this one.")
            after = ("Read the page of each that may ask the player for the same decision, then "
                     "search the web too: this list does not hold every rule.")
        except NotSearched as error:
            code, summary = 1, f"Not searched: {error}"
            after = "Search the web instead. This says nothing about whether the rule is new."
    if args.json:
        print(json.dumps({"ok": code == 0, "summary": summary, "data": facts,
                          "warnings": warnings, "next": after}, ensure_ascii=False))
        return code
    print(summary)
    for line in warnings:
        print(f"  warning: {line}")
    for rule in facts.get("rules", []):
        print(f"\n{rule['name']} ({rule['kind']}, {rule['status']}) {rule['page']}\n"
              f"  {rule['definition']}")
        for game in rule["games"]:
            print(f"  - {game['title']} ({game['year'] or 'no year'}): {game['note']}")
    if after:
        print(f"\n{after}")
    if facts:
        print(facts["credit"])
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
