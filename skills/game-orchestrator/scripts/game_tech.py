"""The technologies a game needs (physics, vehicles, pathfinding, a streamed world, netcode...)
and the skills each one adds to the plan's tasks, from assets/technology.json.

They come from the genre plus the brief's `technology` list. A brief with no list gets the ones
its own words name, so a skill the game needs is never left out in silence.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from engine_skills import pick

TABLE = Path(__file__).resolve().parents[1] / "assets" / "technology.json"
SMALL_TASK = {"tech-demo": "showcase", "prototype": "core-loop"}  # the task that builds it all


def table() -> dict:
    return json.loads(TABLE.read_text(encoding="utf-8"))


def words_of(brief: dict) -> str:
    """The brief's own description of the game, as plain lower-case words."""
    said = " ".join(str(brief.get(k) or "") for k in ("genre", "pitch", "core_loop",
                                                      "deliverable_asked"))
    return " " + re.sub(r"[^a-z0-9]+", " ", said.lower()).strip() + " "


def named(brief: dict) -> list[str]:
    """Technologies the brief's words ask for."""
    said = words_of(brief)
    return [tid for tid, tech in table()["technologies"].items() if fits(tech, brief)
            and any(f" {word} " in said for word in tech["words"])]


def fits(tech: dict, brief: dict) -> bool:
    return "dims" not in tech or brief.get("dims") in tech["dims"]


def technologies(brief: dict, genres: list[str]) -> list[str]:
    """Every technology of the game, in table order: its genres', the brief's, what they need."""
    rows = table()["technologies"]
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    online = content.get("multiplayer") == "online"
    listed = brief["technology"] if "technology" in brief else named(brief)
    active: set[str] = set()

    def turn_on(tid: str) -> None:
        if tid not in active:
            active.add(tid)
            for other in rows[tid].get("needs", []):
                turn_on(other)

    for tid in listed:
        turn_on(tid)
    for tid, tech in rows.items():
        defaults = tech["genres"] + (tech.get("online_genres", []) if online else [])
        if fits(tech, brief) and not active & set(tech.get("unless", [])) \
                and ("*" in defaults or set(defaults) & set(genres)):
            turn_on(tid)
    return [tid for tid in rows if tid in active]


def skills_for(task: str, active: list[str], brief: dict) -> list[str]:
    """The skills the game's technologies add to one template task. A tech demo or a prototype
    has no task per technology, so the one that builds it gets them all."""
    data = table()
    everything = SMALL_TASK.get(brief.get("deliverable")) == task
    result: list[str] = []
    for tid in active:
        tasks = data["technologies"][tid]["tasks"]
        for skill in [s for t, skills in tasks.items() if everything or t == task
                      for s in skills]:
            result += pick(data["engines"][skill], brief) if skill[0] == "{" else [skill]
    return list(dict.fromkeys(result))


def problems(brief: dict) -> list[str]:
    if "technology" not in brief:
        return []
    known, listed = table()["technologies"], brief["technology"]
    if not isinstance(listed, list) or not all(isinstance(t, str) and t in known for t in listed):
        return [f"'technology' must be a list of {', '.join(known)}; got {listed!r}"]
    return []


def idea_warnings(brief: dict, path: Path) -> list[str]:
    """Now is the last moment to let the person choose the idea; the plan checks it later."""
    if brief.get("deliverable", "full-game") not in ("full-game", "demo") \
            or path.with_name("soul").joinpath("ideas.json").is_file():
        return []
    return ["no idea was searched and chosen (.forjia/soul/ideas.json): do it while the person is "
            "here (game-soul, finding the idea reference)"]


def warnings(brief: dict, genres: list[str]) -> list[str]:
    """What the plan assumed, or what the words name and the list leaves out."""
    active = technologies(brief, genres)
    if "technology" not in brief:
        return ["the brief has no 'technology' list; the plan uses what its genre and words name: "
                + (", ".join(active) or "none")]
    missing = [t for t in named(brief) if t not in active]
    return [f"the brief's words name {', '.join(missing)}, which its 'technology' list leaves "
            "out; add them, or keep the list when the word means something else"] if missing else []
