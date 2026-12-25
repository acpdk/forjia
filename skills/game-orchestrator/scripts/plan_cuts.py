"""Which tasks of a run may be skipped and still leave a game that can be delivered.

Imported by orchestrate.py and by release-checklist's delivery_gate.py, so it imports no other
script; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations

import re

SOUND = ("music", "sfx")
SOUND_TASKS = {"music": {"music"}, "sfx": {"sfx"}, "audio-system": set(SOUND),
               "audio-mix": set(SOUND)}  # a task goes when all its parts are left out
# Never cut, whatever the plan says: plans made before these were essential hold them too.
KEPT = re.compile(r"fun-gate|level-\d+")


def parts(task: dict) -> list[str]:
    return [p["id"] for p in task.get("parts") or [task]]


def kept(task: dict) -> bool:
    """The game is not finished without this task: it is replaced by a smaller one, never cut."""
    return bool(task.get("essential")) or any(KEPT.fullmatch(i) for i in parts(task))


def unwanted(task: dict, silent: set[str]) -> bool:
    """The task makes only the music or sound the person asked, in their words, not to have."""
    made = [SOUND_TASKS.get(i) for i in parts(task)]
    return None not in made and set().union(*made) <= silent


def replaced(tasks: list[dict], tid: str, seen: frozenset = frozenset()) -> bool:
    """Another task does this one's work, itself or through the one that replaced it."""
    seen = seen | {tid}
    return any(t.get("status") != "skipped" or replaced(tasks, t["id"], seen)
               for t in tasks if t.get("replaces") == tid and t["id"] not in seen)


def cuts(tasks: list[dict], silent: set[str]) -> tuple[list[dict], list[dict]]:
    """The skipped tasks nothing replaces: (those the game needs, those it can go without)."""
    cut = [t for t in tasks if t.get("status") == "skipped" and not replaced(tasks, t["id"])
           and not unwanted(t, silent)]
    return [t for t in cut if kept(t)], [t for t in cut if not kept(t)]
