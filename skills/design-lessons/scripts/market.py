#!/usr/bin/env python3
"""What the market did with real ideas: shipped games, what was new in each, how it went.

Subcommands (each prints one JSON object with --json):
  principles   what the games that worked have in common with a new one, with no name and no
               theme, and the market facts: read before writing ideas, so that nobody starts
               from another game
  games        the games with their known and new parts, figures and source: read after writing
               ideas, to compare them [--outcome hit|miss] [--new-in PART]
  stores       what stores and studies measured about players, with the month of each figure and
               its source: read one topic when that decision comes [--about TOPIC]
  check        validate assets/market.json: every game has its outcome, known parts, at most
               two new ones, a figure and a source; hits have a principle, misses what to avoid;
               every store figure has its topic, month and source

--file reads another market file. Exit codes: 0 ok, 1 problems found, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MARKET = Path(__file__).resolve().parents[1] / "assets" / "market.json"
OUTCOMES = {"hit": "principle", "miss": "avoid"}  # outcome -> what the entry must teach
PARTS = ("mechanic", "look", "structure", "social", "story", "business")
MAX_NEW = 2
TOPICS = ("hardware", "controls", "languages", "opening", "saves", "demo", "page", "dates",
          "early-access", "ai-content", "where-to-sell")  # the decision a store figure helps
MONTH = re.compile(r"20\d\d-(0[1-9]|1[0-2])")


class InputError(Exception):
    pass


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def texts(value, least: int = 0) -> bool:
    return isinstance(value, list) and len(value) >= least and all(text(v) for v in value)


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{path}: cannot read the market file: {error}") from None
    if not isinstance(data, dict) or not all(
            isinstance(data.get(key), list) and all(isinstance(row, dict) for row in data[key])
            for key in ("games", "facts", "stores")):
        raise InputError(f"{path}: needs 'games', 'facts' and 'stores', three lists of objects")
    return data


def source_problems(name: str, source) -> list[str]:
    if isinstance(source, dict) and text(source.get("citation")) \
            and str(source.get("url")).startswith("https://"):
        return []
    return [f"{name}: 'source' needs a citation and an https:// url"]


def problems(data: dict) -> list[str]:
    found, seen = [], set()
    for index, game in enumerate(data["games"]):
        name = game["game"] if text(game.get("game")) else f"games[{index}]"
        if name in seen:
            found.append(f"{name}: listed twice")
        seen.add(name)
        lesson = OUTCOMES.get(str(game.get("outcome")))
        if lesson is None:
            found.append(f"{name}: 'outcome' must be one of {', '.join(OUTCOMES)}")
        elif not text(game.get(lesson)):
            found.append(f"{name}: a {game['outcome']} needs '{lesson}'")
        elif lesson == "principle" and name.lower() in game[lesson].lower():
            found.append(f"{name}: its principle names the game")
        if not texts(game.get("known"), 1):
            found.append(f"{name}: 'known' must list what players already knew")
        new = game.get("new")
        if not texts(new) or len(new) > MAX_NEW or (game.get("outcome") == "hit" and not new):
            found.append(f"{name}: 'new' must list one or two things (a miss may have none)")
        parts = game.get("new_in")
        if not texts(parts) or set(parts) - set(PARTS) or bool(parts) != bool(new):
            found.append(f"{name}: 'new_in' must say where the new part is: {', '.join(PARTS)}")
        if not text(game.get("figures")) or not isinstance(game.get("year"), int):
            found.append(f"{name}: needs 'year' and 'figures', as its source gives them")
        found += source_problems(name, game.get("source"))
    for index, fact in enumerate(data["facts"]):
        name = fact["id"] if text(fact.get("id")) else f"facts[{index}]"
        if not text(fact.get("text")) or not text(fact.get("use")):
            found.append(f"{name}: needs 'text' and 'use'")
        found += source_problems(name, fact.get("source"))
    ids = [row.get("id") for row in data["stores"]]
    for index, row in enumerate(data["stores"]):
        name = row["id"] if text(row.get("id")) else f"stores[{index}]"
        if not text(row.get("id")) or ids.count(row["id"]) > 1:
            found.append(f"{name}: needs an 'id' of its own")
        if not text(row.get("text")) or not text(row.get("use")):
            found.append(f"{name}: needs 'text' and 'use'")
        if row.get("about") not in TOPICS:
            found.append(f"{name}: 'about' must be one of {', '.join(TOPICS)}")
        if not MONTH.fullmatch(str(row.get("as_of"))):
            found.append(f"{name}: 'as_of' must be the month of the figure, YYYY-MM")
        found += source_problems(name, row.get("source"))
    return found


def principles(data: dict) -> list[str]:
    return [game["principle"] for game in data["games"] if game.get("outcome") == "hit"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="What the market did with real ideas.",
                                     epilog="Exit codes: 0 ok, 1 problems found, 2 bad input.")
    parser.add_argument("--file", type=Path, default=MARKET, help="market file")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, about in (("principles", "what worked, with no names (before writing ideas)"),
                        ("games", "the games, figures and sources (after writing ideas)"),
                        ("stores", "what stores and studies measured about players, by topic"),
                        ("check", "validate the market file")):
        command = commands.add_parser(name, help=about)
        command.add_argument("--json", action="store_true", help="print one JSON object")
        if name == "games":
            command.add_argument("--outcome", choices=tuple(OUTCOMES))
            command.add_argument("--new-in", choices=PARTS)
        if name == "stores":
            command.add_argument("--about", choices=TOPICS)
    args = parser.parse_args(argv)
    found, lines = [], []
    try:
        market = load(args.file)
        found = problems(market)
    except InputError as error:
        print(json.dumps({"ok": False, "summary": str(error), "data": {}, "warnings": [],
                          "next": None}) if args.json else str(error))
        return 2
    payload: dict = {"problems": found}
    summary = f"{len(found)} problem(s) in the market file."
    if not found and args.command == "principles":
        payload |= {"principles": principles(market), "facts": market["facts"]}
        lines = payload["principles"] + [f"{f['text']} {f['use']}" for f in market["facts"]]
        summary = "What worked, with no names: start from these, then write your own idea."
    elif not found and args.command == "games":
        games = [g for g in market["games"] if args.outcome in (None, g["outcome"])
                 and (args.new_in is None or args.new_in in g["new_in"])]
        payload["games"] = games
        lines = [f"{g['game']} ({g['year']}, {g['outcome']}): new: {'; '.join(g['new']) or '-'}. "
                 f"{g[OUTCOMES[g['outcome']]]} {g['figures']} ({g['source']['citation']})"
                 for g in games]
        summary = f"{len(games)} game(s)."
    elif not found and args.command == "stores":
        rows = [row for row in market["stores"] if args.about in (None, row["about"])]
        payload["stores"] = rows
        lines = [f"{row['text']} {row['use']} ({row['as_of']}; {row['source']['citation']})"
                 for row in rows]
        summary = f"{len(rows)} store figure(s). An old month: read the source again first."
    elif not found:
        summary = f"{len(market['games'])} games, {len(market['facts'])} facts "
        summary += f"and {len(market['stores'])} store figures, all sourced."
    if args.json:
        print(json.dumps({"ok": not found, "summary": summary, "data": payload, "warnings": [],
                          "next": None}, ensure_ascii=False))
    else:
        print("\n".join([summary, *(f"  - {line}" for line in found or lines)]))
    return 1 if found else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
