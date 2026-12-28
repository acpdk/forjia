"""Whether the plan says how the game ends, piece by piece. Not a command."""

from __future__ import annotations

import re
from pathlib import Path

from completion_files import read_object, rows, text
from completion_genres import asked, expected_pieces, how_to_research

CONTRACT = "docs/completion.json"
CORE_LOOP = "docs/core-loop.json"
MENUS = "docs/menu-flow.json"
STORY_GRAPH = "docs/story-graph.json"
SMALL = ("tech-demo", "prototype")  # owe what they show, not a whole game
ARC = ("opening", "middle", "climax")
KINDS = ("win", "story", "run", "demo", "lose")
MIN_OWN_PIECES = {"jam": 2, "indie": 3, "aa": 4, "aaa": 5}  # a genre not in the table
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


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
