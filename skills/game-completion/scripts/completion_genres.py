"""What the person asked for, and the genres and pieces that follow from it. Not a command."""

from __future__ import annotations

import re
from pathlib import Path

from completion_files import InputError, read_json, read_object, yaml_value

GENRES_FILE = Path(__file__).resolve().parents[1] / "assets" / "genre-pieces.json"
BRIEF = ".forjia/brief.json"
PLAN = ".forjia/plan.json"
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
SCOPES = ("jam", "indie", "aa", "aaa")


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
