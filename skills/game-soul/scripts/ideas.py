#!/usr/bin/env python3
"""Find the idea of a game before the genre's average does: draw, card, check.

A model that is asked for ideas gives the same few to everybody. So the obvious ones are written
first by an agent that sees only the prompt, with the habits every game of that kind shares. This
program (not the model) pairs each habit with a question that doubts it, the model reasons an idea
out of each pair, a judge compares them with the obvious ones and says whether the game is still
the same without its rule, and the person chooses.

Subcommands (each prints one JSON object with --json):
  draw FIRST --out FILE   write FILE (.forjia/soul/ideas.json) with twelve starting points drawn
                          at random: a habit of the genre, a question that doubts it and
                          something that worked in shipped games, with no names. FIRST
                          (.forjia/soul/first-ideas.json) holds the prompt, the ten or more ideas
                          anyone would have and six or more habits: {"written_by", "prompt",
                          "ideas": [...], "habits": [{"does", "why", "now"}]}
  card FILE               check the ideas and print the three to show, in a random order and
                          with none recommended
  check FILE              the ideas come from the points drawn, differ in what the player does,
                          against what and where, none shown is an obvious one in other words,
                          each makes the player decide something new, the judge says the game is
                          not the same without its rule, each has one or two new things and the
                          shipped game closest to it, and the person chose

A person whose own words already hold the idea and its rule skips the search: FILE is then
{"prompt": ..., "own_idea": "<their words, copied from the prompt>"}.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import secrets
import sys
import traceback
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

SKILL = Path(__file__).resolve().parents[1]
STARTS = SKILL / "assets" / "starting-points.json"
MARKET = SKILL.parent / "design-lessons" / "scripts" / "market.py"
MAX_BYTES = 2_000_000
# Sizes are common practice: enough ideas for the last ones to leave the first ones behind, few
# enough to compare one by one, and three to choose from.
MIN_FIRST = 10
MIN_HABITS = 6
DRAWN = 12
SHOWN = 3
SPREAD = {"verb": 8, "conflict": 6, "place": 6}  # different values among the ideas
MIN_KNOWN = 2
MAX_NEW = 2  # interest grows with novelty only while the thing is understood (skill-sources.md)
PARTS = ("mechanic", "look", "structure", "social", "story")
MIN_WORDS = 6
TURNS = 3  # situations only the rule can create, before anybody builds it
SAME_TEXT = 0.8  # share of words two fields may have in common before one is a copy
MIN_OWN_WORDS = 8


class InputError(Exception):
    pass


def text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def words(value) -> list[str]:
    return re.findall(r"\w+", text(value).lower())


def plain(value) -> str:
    return " ".join(words(value))


def rows(value) -> list[dict]:
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def read_json(path: Path, what: str) -> dict:
    try:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path} is too large for {what}")
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise InputError(f"{path}: cannot read {what}: {error}") from None
    if not isinstance(data, dict):
        raise InputError(f"{path}: {what} must be a JSON object")
    return data


# ---------------------------------------------------------------- draw


def principles() -> list[str]:
    spec = importlib.util.spec_from_file_location("ideas_market", MARKET)
    if spec is None or not MARKET.is_file():
        raise InputError("the design-lessons skill is not installed beside this one")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.principles(module.load(module.MARKET))
    except module.InputError as error:
        raise InputError(str(error)) from None


def draw_starts(number: int, habits: list[dict]) -> list[dict]:
    """The same number always gives the same points, so `check` can prove nobody chose them."""
    pool, rng = read_json(STARTS, "the starting points"), random.Random(number)
    does = [text(h.get("does")) for h in habits]
    rng.shuffle(does)  # every habit is used before one repeats
    asks, worked = rng.sample(pool["asks"], DRAWN), rng.sample(principles(), DRAWN)
    return [{"id": f"s{i + 1:02}", "habit": does[i % len(does)], "ask": asks[i],
             "worked": worked[i]} for i in range(DRAWN)]


def habit_problems(habits) -> list[str]:
    listed = [h for h in rows(habits)
              if all(len(words(h.get(k))) >= 3 for k in ("does", "why", "now"))]
    if len({plain(h["does"]) for h in listed}) < MIN_HABITS or len(listed) != len(rows(habits)):
        return [f"at least {MIN_HABITS} different 'habits' are needed, each with what every game "
                "of this kind 'does', 'why' it began and what it costs the player 'now'"]
    return []


def older(data: dict) -> bool:
    """A search drawn before habits existed: a game already being made keeps its idea."""
    return "habits" not in data and any("eyes" in s for s in rows(data.get("starts")))


def first_problems(prompt, ideas) -> list[str]:
    found = []
    if not text(prompt):
        found.append("'prompt' must hold the person's words, all of them")
    listed = ideas if isinstance(ideas, list) else []
    if len({plain(i) for i in listed if words(i)}) < MIN_FIRST:
        found.append(f"at least {MIN_FIRST} different first ideas are needed, written by an agent "
                     "that saw only the prompt")
    return found


def draw(args) -> tuple[list[str], dict, str]:
    first = read_json(Path(args.first), "the first ideas")
    found = first_problems(first.get("prompt"), first.get("ideas"))
    found += habit_problems(first.get("habits"))
    if not text(first.get("written_by")):
        found.append("'written_by' must name the agent that wrote the first ideas")
    if found:
        return found, {}, ""
    out = Path(args.out)
    if out.exists():
        raise InputError(f"{out} already exists. Drawing again until the points please is "
                         "choosing: delete it only when the person changes the prompt")
    number = secrets.randbelow(2**32)
    data = {"prompt": first["prompt"], "first_ideas": first["ideas"],
            "habits": first["habits"], "number": number,
            "starts": draw_starts(number, first["habits"]), "fixed": {},
            "author": "", "judge": "", "ideas": [], "shown": [], "chosen": {}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return [], {"starts": data["starts"]}, f"{DRAWN} starting points drawn into {out}."


# ---------------------------------------------------------------- check


def fixed_problems(fixed, prompt: str) -> list[str]:
    """What the person already decided does not have to vary, and their words must say it."""
    if not isinstance(fixed, dict):
        return ["'fixed' must be an object: verb, conflict or place, with the person's words"]
    return [f"fixed.{key}: only {', '.join(SPREAD)} can be fixed, by words copied from the prompt"
            for key, quote in fixed.items()
            if key not in SPREAD or not words(quote) or plain(quote) not in plain(prompt)]


def nearest_problems(name: str, idea: dict, first: list) -> list[str]:
    nearest = idea.get("nearest")
    if not isinstance(nearest, dict) or nearest.get("first_idea") not in first:
        return [f"{name}: 'nearest.first_idea' must copy the first idea closest in meaning"]
    if not isinstance(nearest.get("same"), bool):
        return [f"{name}: 'nearest.same' must be true or false: would the player do the same?"]
    if not nearest["same"] and len(words(nearest.get("difference"))) < MIN_WORDS:
        return [f"{name}: 'nearest.difference' must say in a sentence what the player does that "
                "the first idea does not have"]
    return []


def pool_problems(data: dict) -> list[str]:
    first = data.get("first_ideas") if isinstance(data.get("first_ideas"), list) else []
    number = data.get("number")
    found = first_problems(data.get("prompt"), first)
    habits = [] if older(data) else habit_problems(data.get("habits"))
    found += habits
    if not habits and not older(data) and (
            isinstance(number, bool) or not isinstance(number, int)
            or data.get("starts") != draw_starts(number, rows(data["habits"]))):
        found.append("'starts' are not the points this program drew: run ideas.py draw and leave "
                     "'number' and 'starts' as they are")
    fixed = data.get("fixed") or {}
    found += fixed_problems(fixed, text(data.get("prompt")))
    author, judge = plain(data.get("author")), plain(data.get("judge"))
    if not author or not judge or author == judge:
        found.append("'author' and 'judge' must name two different agents: whoever has an idea "
                     "finds it original")
    ideas, starts = rows(data.get("ideas")), {s["id"] for s in rows(data.get("starts"))
                                              if "id" in s}
    if starts - {i.get("start") for i in ideas}:
        found.append("every starting point needs an idea; missing: "
                     + ", ".join(sorted(starts - {i.get("start") for i in ideas})))
    if len({text(i.get("id")) for i in ideas} - {""}) != len(ideas):
        found.append("every idea needs its own 'id'")
    for index, idea in enumerate(ideas):
        name = text(idea.get("id")) or f"ideas[{index}]"
        missing = [k for k in ("line", *SPREAD) if not words(idea.get(k))]
        if missing or idea.get("start") not in starts:
            found.append(f"{name}: needs {', '.join(missing) or 'a start that was drawn'}")
        keeps = plain(idea.get("keeps"))
        if not keeps or keeps not in plain(data.get("prompt")):
            found.append(f"{name}: 'keeps' must copy the words of the prompt the idea holds on to")
        found += nearest_problems(name, idea, first)
    for key, least in SPREAD.items():
        kinds = {plain(i.get(key)) for i in ideas}
        if isinstance(fixed, dict) and key not in fixed and len(kinds) < least:
            found.append(f"the ideas repeat themselves: {len(kinds)} different '{key}' among "
                         f"{len(ideas)}, at least {least} needed")
    return found


def market_problems(name: str, market) -> list[str]:
    if isinstance(market, dict) and all(words(market.get(k)) for k in ("game", "worked", "failed")):
        if text(market.get("source")).startswith("https://"):
            return []
        if len(words(market.get("unchecked"))) >= 3:
            return []
    return [f"{name}: 'market' needs the shipped game closest to it, what 'worked' and what "
            "'failed' in it, and the https:// 'source' that says so ('unchecked' with the reason "
            "when the network is off)"]


def copies(texts: dict[str, str]) -> list[str]:
    """The names of the fields that say what an earlier field said, in the same words."""
    seen, found = [], []
    for name, value in texts.items():
        mine = set(words(value))
        if any(mine and len(mine & other) >= SAME_TEXT * max(len(mine), len(other))
               for other in seen):
            found.append(name)
        elif mine:
            seen.append(mine)
    return found


def play_problems(name: str, entry: dict) -> list[str]:
    """What the player does with the rule, and what the judge says is left without it."""
    found = []
    decision = entry.get("decision") if isinstance(entry.get("decision"), dict) else {}
    between = decision.get("between") if isinstance(decision.get("between"), list) else []
    if len(words(decision.get("when"))) < MIN_WORDS or \
            len({plain(b) for b in between if len(words(b)) >= 3}) < 2:
        found.append(f"{name}: 'decision' needs 'when' the rule makes the player choose, and the "
                     "two or more things it is 'between', each with what it gives and costs")
    turns = [t for t in entry["turns"] if len(words(t)) >= MIN_WORDS] \
        if isinstance(entry.get("turns"), list) else []
    if len(turns) < TURNS:
        found.append(f"{name}: 'turns' needs {TURNS} situations that only this rule can create; "
                     "if they do not come, the rule is a decoration")
    if len(words(entry.get("fits"))) < MIN_WORDS:
        found.append(f"{name}: 'fits' must say why this place and this hero need this rule")
    said = {"rule": entry.get("rule"), "first_minute": entry.get("first_minute"),
            "decision.when": decision.get("when"),
            **{f"turns[{i}]": t for i, t in enumerate(turns)}, "fits": entry.get("fits")}
    if same := copies(said):
        found.append(f"{name}: {', '.join(same)} repeat the words of another field; each answers "
                     "a different question")
    without = entry.get("without") if isinstance(entry.get("without"), dict) else {}
    if len(words(without.get("left"))) < MIN_WORDS or without.get("same_game") is not False \
            or without.get("holds_together") is not True:
        found.append(f"{name}: the judge must write in 'without' what is 'left' to play when the "
                     "rule is taken out, with 'same_game' false and 'holds_together' true; when "
                     "the hands would do the same, show another idea")
    return found


def shown_problems(data: dict) -> list[str]:
    ideas = {text(i.get("id")): i for i in rows(data.get("ideas"))}
    shown = rows(data.get("shown"))
    found = []
    if len({s.get("idea") for s in shown}) != SHOWN or len(shown) != SHOWN:
        found.append(f"show {SHOWN} different ideas")
    for index, entry in enumerate(shown):
        idea = ideas.get(text(entry.get("idea")))
        if idea is None:
            found.append(f"shown[{index}]: 'idea' must be the id of an idea")
            continue
        name = f"shown {entry['idea']}"
        if isinstance(idea.get("nearest"), dict) and idea["nearest"].get("same") is not False:
            found.append(f"{name}: it is a first idea in other words "
                         f"('{idea['nearest'].get('first_idea')}'); show another")
        if not words(entry.get("rule")) or not words(entry.get("feeling")):
            found.append(f"{name}: needs its 'rule' and its 'feeling'")
        if len(words(entry.get("first_minute"))) < MIN_WORDS:
            found.append(f"{name}: 'first_minute' must say what the hands do and what answers on "
                         "the screen; an idea nobody can picture is not clear yet")
        known, new, parts = (entry.get(k) if isinstance(entry.get(k), list) else []
                             for k in ("known", "new", "new_in"))
        if len([k for k in known if words(k)]) < MIN_KNOWN:
            found.append(f"{name}: 'known' needs {MIN_KNOWN} or more things players already know")
        if not 1 <= len([n for n in new if words(n)]) <= MAX_NEW:
            found.append(f"{name}: one or two new things: none is a copy, more is not understood")
        if not parts or any(p not in PARTS for p in parts) or set(parts) == {"story"}:
            found.append(f"{name}: 'new_in' must be among {', '.join(PARTS)}, and not only story: "
                         "new play sells, a new kind of story alone does not (market.json)")
        if "recommended" in entry:
            found.append(f"{name}: no idea is recommended; the person chooses")
        found += [] if older(data) else play_problems(name, entry)
        found += market_problems(name, entry.get("market"))
    fixed = data.get("fixed") if isinstance(data.get("fixed"), dict) else {}
    for key in SPREAD:
        kinds = [plain(ideas[s["idea"]].get(key)) for s in shown if s.get("idea") in ideas]
        if key not in fixed and len(set(kinds)) < len(kinds):
            found.append(f"two of the ideas shown have the same '{key}': that is one choice, "
                         "not two")
    return found


def chosen_problems(data: dict) -> list[str]:
    chosen = data.get("chosen") if isinstance(data.get("chosen"), dict) else {}
    found = []
    if chosen.get("idea") not in [*(s.get("idea") for s in rows(data.get("shown"))), "own"]:
        found.append("'chosen.idea' must be one of the ideas shown, or 'own' for the person's own")
    if chosen.get("by") not in ("person", "delegated") or not words(chosen.get("words")):
        found.append("'chosen' needs 'by' (person, or delegated when they said 'you decide') and "
                     "the 'words' they answered")
    if chosen.get("by") == "delegated" and len(words(chosen.get("why"))) < MIN_WORDS \
            and not older(data):
        found.append("'chosen.why' must say which idea gives the player the most new decisions, as "
                     "the judge compared them: nobody chose it by taste")
    return found


def problems(data: dict, chosen: bool) -> list[str]:
    if "own_idea" in data:
        own = plain(data["own_idea"])
        if len(own.split()) < MIN_OWN_WORDS or own not in plain(data.get("prompt")):
            return ["'own_idea' must copy from the prompt the words that already hold the idea "
                    f"and its rule ({MIN_OWN_WORDS} or more); a short prompt goes through draw"]
        return []
    return pool_problems(data) + shown_problems(data) + (chosen_problems(data) if chosen else [])


def card(data: dict) -> list[dict]:
    ideas = {i["id"]: i for i in rows(data["ideas"])}
    options = [{"idea": s["idea"], "line": ideas[s["idea"]]["line"], "rule": s["rule"],
                "first_minute": s["first_minute"], "feeling": s["feeling"],
                "decision": s.get("decision"), "known": s["known"], "new": s["new"],
                "market": s["market"]} for s in data["shown"]]
    random.Random(data["number"]).shuffle(options)
    return options


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find the idea of a game: draw, card, check.",
                                     epilog="Exit codes: 0 pass, 1 problems, 2 bad input.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, about in (("draw", "draw twelve starting points"),
                        ("card", "print the three ideas to show the person"),
                        ("check", "check the ideas and the person's choice")):
        command = commands.add_parser(name, help=about)
        command.add_argument("first" if name == "draw" else "file")
        command.add_argument("--json", action="store_true", help="print one JSON object")
        if name == "draw":
            command.add_argument("--out", default=".forjia/soul/ideas.json")
    args = parser.parse_args(argv)
    try:
        if args.command == "draw":
            found, payload, summary = draw(args)
        else:
            data = read_json(Path(args.file), "the ideas")
            found, payload = problems(data, args.command == "check"), {}
            summary = "The ideas pass." if args.command == "check" else "Show these three."
            if args.command == "card" and not found:
                if "own_idea" in data:
                    raise InputError("the person's own words hold the idea: there is no card")
                payload["options"] = card(data)
    except InputError as error:
        found, payload, summary = [], {}, str(error)
        print(json.dumps({"ok": False, "summary": summary, "data": {}, "warnings": [],
                          "next": None}) if args.json else summary)
        return 2
    if found:
        summary = f"{len(found)} problem(s) with the ideas."
    if args.json:
        print(json.dumps({"ok": not found, "summary": summary, "data": {**payload,
                          "problems": found}, "warnings": [], "next": None}, ensure_ascii=False))
    else:
        print(summary)
        for line in found:
            print(f"  problem: {line}")
        for start in payload.get("starts", []):
            print(f"  {start['id']}: {start['habit']} | {start['ask']} | "
                  f"{start['worked']}")
        for option in payload.get("options", []):
            print(f"  - {option['line']} Rule: {option['rule']} Feels: {option['feeling']}")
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
