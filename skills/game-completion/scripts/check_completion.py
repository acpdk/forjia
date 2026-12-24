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
import re
import sys
import traceback
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

GENRES_FILE = Path(__file__).resolve().parents[1] / "assets" / "genre-pieces.json"
CONTRACT = "docs/completion.json"
BRIEF = ".forjia/brief.json"
PLAN = ".forjia/plan.json"
GAME_FILE = "game.yaml"
CORE_LOOP = "docs/core-loop.json"
MENUS = "docs/menu-flow.json"
STORY_GRAPH = "docs/story-graph.json"
RUNS = ".forjia/bot-runs"
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
SMALL = ("tech-demo", "prototype")  # owe what they show, not a whole game
SCOPES = ("jam", "indie", "aa", "aaa")
ARC = ("opening", "middle", "climax")
KINDS = ("win", "story", "run", "demo", "lose")
# Seconds an ending stays before the next screen: shorter is a text flash. Common practice.
MIN_ENDING_S = {"jam": 3.0, "indie": 6.0, "aa": 10.0, "aaa": 10.0}
MIN_OWN_PIECES = {"jam": 2, "indie": 3, "aa": 4, "aaa": 5}  # a genre not in the table
PROVING = ("scripted", "explore")  # as `forjia play check`: other policies measure, not prove
GAME_LEVEL = "game"
MAX_BYTES = 50_000_000
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


class InputError(Exception):
    pass


def read_json(path: Path):
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 50 MB")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise InputError(f"{path}: not UTF-8 JSON ({exc})") from exc


def read_object(path: Path) -> dict:
    """The JSON object in path, {} when there is no file."""
    if not path.is_file():
        return {}
    data = read_json(path)
    if not isinstance(data, dict):
        raise InputError(f"{path}: must be a JSON object")
    return data


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def rows(value) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


# ------------------------------------------------------------------ what was asked


def yaml_value(root: Path, key: str) -> str | None:
    """One plain `key: value` line of game.yaml (no YAML library here)."""
    path = root / GAME_FILE
    if not path.is_file():
        return None
    found = re.search(rf"^\s+{key}\s*:\s*(['\"]?)(.+?)\1\s*(?:\s#.*)?$",
                      path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    return found.group(2).strip() if found else None


def asked(root: Path) -> dict:
    """What the person asked for: deliverable, scope, genre, narrative, trial."""
    brief, plan = read_object(root / BRIEF), read_object(root / PLAN)
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    deliverable = brief.get("deliverable") or yaml_value(root, "deliverable") or "full-game"
    if deliverable not in DELIVERABLES:
        raise InputError(f"deliverable must be one of {', '.join(DELIVERABLES)}; got "
                         f"{deliverable!r}")
    # `orchestrate.py extend` changes the plan's reach, not the brief's
    trial = (plan.get("reach") or brief.get("reach") or "full") != "full"
    if trial and deliverable == "full-game":
        deliverable = "demo"
    scope = brief.get("scope") or yaml_value(root, "scope")
    return {"deliverable": deliverable, "trial": trial,
            "scope": scope if scope in SCOPES else "indie",
            "genre": brief.get("genre") or yaml_value(root, "genre") or "",
            "narrative": content.get("narrative") is True}


# ------------------------------------------------------------------ genres


def genre_table() -> dict[str, dict]:
    if not GENRES_FILE.is_file():
        raise InputError(f"{GENRES_FILE} is missing: reinstall the game-completion skill")
    return read_json(GENRES_FILE)["genres"]


def genres_of(words: str, table: dict[str, dict] | None = None) -> list[str]:
    """Every genre named in the person's words, longest name first: "roguelike deckbuilder" is
    both, and "action roguelite" is a roguelike."""
    table = table or genre_table()
    names = {re.sub(r"[-_/]+", " ", n): gid for gid, g in table.items()
             for n in (gid, *g["aliases"])}
    left = " " + re.sub(r"[^a-z0-9]+", " ", str(words).lower()).strip() + " "
    found = []
    for name in sorted(names, key=len, reverse=True):
        match = re.search(rf" {re.escape(name)}s? ", left)
        if match:
            found.append((match.start(), names[name]))
            # keep positions, so the genre named first stays first
            left = left[:match.start()] + " " + "." * (len(match.group()) - 2) + " " \
                + left[match.end():]
    return list(dict.fromkeys(gid for _, gid in sorted(found)))


def genre_skills(words: str) -> list[str]:
    """The genre skills to load. A deckbuilder's runs belong to card-game, not roguelike."""
    table = genre_table()
    skills = list(dict.fromkeys(table[g]["skill"] for g in genres_of(words, table)
                                if table[g]["skill"]))
    if "card-game" in skills and "roguelike" in skills:
        skills.remove("roguelike")
    return skills


def how_to_research(words: str, need: int) -> str:
    return (f"no list for the genre {words!r}, so research it: find at least three shipped games "
            "that players call by that name (store tags, reviews, design-lessons), note what all "
            "of them have and what players miss when it is absent, and write at least "
            f"{need} of those as pieces, each with 'how' this game has it and 'from', the shipped "
            "game that shows it")


def expected_pieces(words: str) -> dict[str, dict]:
    table = genre_table()
    pieces: dict[str, dict] = {}
    for gid in genres_of(words, table):
        for piece in table[gid]["pieces"]:
            old = pieces.get(piece["id"])
            pieces[piece["id"]] = {**piece, "core": piece["core"] or bool(old and old["core"])}
    return pieces


# ------------------------------------------------------------------ plan


def id_problems(entries: list[dict], key: str) -> list[str]:
    problems, seen = [], set()
    for i, entry in enumerate(entries):
        value = entry.get("id")
        if not (isinstance(value, str) and ID.match(value)):
            problems.append(f"{key}[{i}].id: a lower-case id the game logs")
        elif value in seen:
            problems.append(f"{key}[{i}].id: {value!r} is used twice")
        else:
            seen.add(value)
    return problems


def shows_problems(contract: dict, want: dict) -> list[str]:
    problems = []
    shows = rows(contract.get("shows"))
    if not shows:
        problems.append("shows: list each thing the person asked to see working, with 'id', "
                        "'what' and 'pass'")
    problems += id_problems(shows, "shows")
    for i, item in enumerate(shows):
        for key, meaning in (("what", "what is seen or tried"),
                             ("pass", "the measure or capture that proves it works")):
            if not text(item.get(key)):
                problems.append(f"shows[{i}].{key}: {meaning}")
    if want["deliverable"] == "prototype" and not text(contract.get("question")):
        problems.append("question: the one question this prototype answers")
    return problems


def arc_problems(contract: dict, card: dict) -> list[str]:
    problems = []
    arc = contract.get("arc") if isinstance(contract.get("arc"), dict) else {}
    steps = [s.get("id") for s in rows(card.get("progression"))]
    at = []
    for name in ARC:
        part = arc.get(name) if isinstance(arc.get(name), dict) else {}
        if not text(part.get("what")):
            problems.append(f"arc.{name}.what: what happens in the {name}")
        if part.get("at") not in steps:
            problems.append(f"arc.{name}.at: a progression id of {CORE_LOOP} (the game logs it "
                            f"as a progress event); got {part.get('at')!r}")
        else:
            at.append(steps.index(part["at"]))
    if len(at) == len(ARC) and not at[0] < at[1] < at[2]:
        problems.append("arc: opening, middle and climax must be three steps in play order")
    return problems


def ending_problems(contract: dict, want: dict) -> list[str]:
    problems = []
    endings = rows(contract.get("endings"))
    problems += id_problems(endings, "endings")
    for i, ending in enumerate(endings):
        if ending.get("kind") not in KINDS:
            problems.append(f"endings[{i}].kind: one of {', '.join(KINDS)}")
        for key, meaning in (("how", "what the player does to reach it"),
                             ("shows", "what the player sees and hears"),
                             ("after", "the game state it leads to (the title, results, the "
                                       "world after the ending)")):
            if not text(ending.get(key)):
                problems.append(f"endings[{i}].{key}: {meaning}")
        if ending.get("kind") == "story" and not text(ending.get("resolves")):
            problems.append(f"endings[{i}].resolves: how it answers story.question")
    kinds = {e.get("kind") for e in endings}
    endless = contract.get("endless") if isinstance(contract.get("endless"), dict) else None
    if want["deliverable"] == "demo":
        if "demo" not in kinds:
            problems.append("endings: a demo closes on purpose: one ending of kind 'demo' that "
                            "ends the slice and says what the whole game holds")
        if not text(contract.get("whole_game_ending")):
            problems.append("whole_game_ending: how the whole game will end, in one sentence, so "
                            "the slice leads to it")
    elif endless is not None:
        for key, meaning in (("asked", "the person's words that ask for a game with no end"),
                             ("record", "what a finished run leaves: best score, rank, unlock")):
            if not text(endless.get(key)):
                problems.append(f"endless.{key}: {meaning}")
        if "run" not in kinds:
            problems.append("endings: an endless game still ends each run: one ending of kind "
                            "'run' with its result and the record")
    elif not kinds & {"win", "story"}:
        problems.append("endings: a full game can be finished: at least one ending of kind "
                        "'win' or 'story' (or 'endless' with the person's words asking for it)")
    if want["narrative"]:
        story = contract.get("story") if isinstance(contract.get("story"), dict) else {}
        for key, meaning in (("question", "the question the opening raises"),
                             ("change", "who or what is different at the end")):
            if not text(story.get(key)):
                problems.append(f"story.{key}: {meaning}")
        if want["deliverable"] == "full-game" and "story" not in kinds:
            problems.append("endings: a game with a story ends it: at least one ending of kind "
                            "'story'")
    return problems


def piece_problems(contract: dict, want: dict) -> list[str]:
    problems = []
    pieces = rows(contract.get("pieces"))
    problems += id_problems(pieces, "pieces")
    by_id = {p.get("id"): p for p in pieces}
    built = {pid for pid, p in by_id.items() if text(p.get("how"))}
    expected = expected_pieces(want["genre"])
    demo = want["deliverable"] == "demo"
    for i, piece in enumerate(pieces):
        if not any(text(piece.get(k)) for k in ("how", "cut", "later")):
            problems.append(f"pieces[{i}]: give 'how' (it is built), or 'cut' with the reason")
        if piece.get("later") is not None and not demo:
            problems.append(f"pieces[{i}].later: only a demo or a trial leaves a piece for later")
    for pid, piece in expected.items():
        answer = by_id.get(pid)
        if answer is None:
            if piece["core"] or want["scope"] != "jam":
                problems.append(f"pieces: {pid!r} is missing; the genre asks for it: "
                                f"{piece['what']}")
        elif piece["core"] and pid not in built and not (demo and text(answer.get("later"))) \
                and answer.get("replaced_by") not in built:
            problems.append(f"pieces: {pid!r} is core to the genre ({piece['what']}): build it, "
                            "or name in 'replaced_by' the built piece that does its job")
    if not expected:
        need = MIN_OWN_PIECES[want["scope"]]
        own = [p for p in pieces if p.get("id") in built and text(p.get("from"))]
        if len(own) < need:
            problems.append(f"pieces: {how_to_research(want['genre'], need)}")
    elif not built:
        problems.append("pieces: no piece is built")
    return problems


def screen_problems(contract: dict, menus: dict) -> list[str]:
    """The lose screen is in the menu flow, when that flow is already written."""
    lose = contract.get("lose") if isinstance(contract.get("lose"), dict) else {}
    problems = []
    if text(lose.get("none")):
        return []
    for key, meaning in (("how", "how the player loses"), ("screen", "the game state after it")):
        if not text(lose.get(key)):
            problems.append(f"lose.{key}: {meaning} (or lose.none with the reason the game has "
                            "no way to lose)")
    screens = {s.get("id") for s in rows(menus.get("screens"))}
    if screens and text(lose.get("screen")) and lose["screen"] not in screens:
        problems.append(f"lose.screen: {lose['screen']!r} is not a screen of {MENUS}")
    return problems


def plan_problems(root: Path, want: dict | None = None) -> list[str]:
    want = want or asked(root)
    if not (root / CONTRACT).is_file():
        return [f"{CONTRACT} is missing: game-completion writes what this {want['deliverable']} "
                "owes before any code"]
    contract = read_object(root / CONTRACT)
    problems = []
    if contract.get("deliverable") != want["deliverable"]:
        why = " (a trial closes like a demo)" if want["trial"] else ""
        problems.append(f"deliverable: the person asked for {want['deliverable']}{why}; the "
                        f"contract says {contract.get('deliverable')!r}")
    if want["deliverable"] in SMALL:
        return problems + shows_problems(contract, want)
    if not text(contract.get("starts_at")):
        problems.append("starts_at: the game state a new game begins from (the title)")
    win = contract.get("win") if isinstance(contract.get("win"), dict) else {}
    if not text(win.get("how")) and not isinstance(contract.get("endless"), dict):
        problems.append("win.how: what the player does to finish the game")
    problems += screen_problems(contract, read_object(root / MENUS))
    problems += arc_problems(contract, read_object(root / CORE_LOOP))
    problems += ending_problems(contract, want)
    problems += piece_problems(contract, want)
    ids = {e.get("id") for e in rows(contract.get("endings"))}
    for node in rows(read_object(root / STORY_GRAPH).get("nodes")):
        if node.get("ending") and node.get("id") not in ids and not want["trial"] \
                and want["deliverable"] == "full-game":
            problems.append(f"endings: {STORY_GRAPH} has the ending {node.get('id')!r} and the "
                            "contract does not")
    return problems


# ------------------------------------------------------------------ play


def clean_runs(folders: list[Path]) -> list[dict]:
    """Bot runs with their events, leaving out runs that used cheats or logged errors."""
    found = []
    for folder in folders:
        for file in sorted(folder.rglob("result.json")) if folder.is_dir() else []:
            result = read_json(file)
            log = file.with_name("events.jsonl")
            if not isinstance(result, dict) or result.get("cheats") or \
                    result.get("log_errors") or not log.is_file():
                continue
            events = []
            for number, line in enumerate(log.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                    event["t"] = float(event["t"])
                except (ValueError, KeyError, TypeError) as exc:
                    raise InputError(f"{log}:{number}: not a bot log event ({exc})") from exc
                events.append(event)
            events.sort(key=lambda e: e["t"])
            found.append({"file": str(file), "result": result, "events": events})
    return found


def after(events: list[dict], start: int, kind: str, key: str, value) -> int | None:
    """Index of the first such event past start."""
    return next((i for i in range(start + 1, len(events)) if events[i].get("event") == kind
                 and events[i].get(key) == value), None)


def ending_run(events: list[dict], contract: dict, ending: dict, min_s: float) -> tuple[int, str]:
    """How far one run got towards an ending: (steps passed, what it missed; "" when all)."""
    here = after(events, -1, "state", "state", contract["starts_at"])
    if here is None:
        return 0, f"it never was in the state {contract['starts_at']!r}"
    passed = 1
    for name in ARC:
        step = contract["arc"][name]["at"]
        found = after(events, here, "progress", "id", step)
        if found is None:
            return passed, f"it never reached the {name} (progress {step!r}) after that"
        here, passed = found, passed + 1
    start = after(events, here, "ending", "id", ending["id"])
    if start is None:
        return passed, "the ending never started (no ending event after the climax)"
    end = after(events, start, "state", "state", ending["after"])
    if end is None:
        return passed + 1, f"after the ending it never reached the state {ending['after']!r}"
    stayed = events[end]["t"] - events[start]["t"]
    if stayed < min_s:
        return passed + 2, (f"the ending lasted {stayed:.1f} s before {ending['after']!r}; at "
                            f"least {min_s:g} s, or it is a flash and not an ending")
    return passed + 3, ""


def play_problems(root: Path, folders: list[Path] | None = None) -> list[str]:
    want = asked(root)
    broken = plan_problems(root, want)
    if broken:
        return [f"{CONTRACT}: {p}" for p in broken]
    contract = read_object(root / CONTRACT)
    runs = clean_runs(folders or [root / RUNS])
    if not runs:
        return ["no bot run without cheats or errors: play the game with `forjia play run`"]
    seen = {(e.get("event"), e.get("id")) for r in runs for e in r["events"]}
    states = {e.get("state") for r in runs for e in r["events"] if e.get("event") == "state"}
    if want["deliverable"] in SMALL:
        return [f"shows {item['id']!r} never worked in a bot run: no {{\"event\": \"shown\", "
                f"\"id\": \"{item['id']}\"}} logged" for item in contract["shows"]
                if ("shown", item["id"]) not in seen]
    problems = []
    whole = [r for r in runs if r["result"].get("level") == GAME_LEVEL
             and r["result"].get("policy") in PROVING and r["result"].get("passed")
             and r["result"].get("outcome") == "win"]
    if not whole:
        problems.append("no passing run of the route whose level is 'game' (from the title to "
                        "the ending)")
    for ending in contract["endings"] if whole else []:
        if ending["kind"] == "lose":
            if ("ending", ending["id"]) not in seen:
                problems.append(f"ending {ending['id']!r} never reached")
            continue
        tries = [ending_run(r["events"], contract, ending, MIN_ENDING_S[want["scope"]])
                 for r in whole]
        if all(missed for _, missed in tries):
            problems.append(f"ending {ending['id']!r} never played from start to end; the "
                            f"closest run: {max(tries)[1]}")
    lose = contract["lose"]
    if not text(lose.get("none")) and lose["screen"] not in states:
        problems.append(f"no bot run lost: the state {lose['screen']!r} was never reached")
    for piece in contract["pieces"]:
        if text(piece.get("how")) and ("piece", piece["id"]) not in seen:
            problems.append(f"piece {piece['id']!r} never happened in play: no {{\"event\": "
                            f"\"piece\", \"id\": \"{piece['id']}\"}} logged ({piece['how']})")
    return problems


# ------------------------------------------------------------------ command line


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
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
