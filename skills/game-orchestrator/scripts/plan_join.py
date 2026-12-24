"""A plan as long as the game is big: at the scopes of `joins` in the plan template, tasks that
overlap become one, and one agent judges each task.

Imported by orchestrate.py; it has no command line. A joined task keeps every `accept` line, owned
path and skill of its parts, so joining never drops a check: it only saves the hand-overs. Python
3.10+, standard library only.
"""

from __future__ import annotations

from plan_schedule import overlaps

# Most runs and minutes of one search for numbers by bots or simulation (balance, difficulty,
# timing) in a task: common practice, so a small game never waits for a large search.
SEARCH = {"jam": (200, 10), "indie": (1000, 30), "aa": (3000, 60), "aaa": (10000, 120)}


def search_budget(scope: str) -> dict:
    runs, minutes = SEARCH[scope]
    return {"runs": runs, "minutes": minutes}


def parts_of(task: dict) -> list[dict]:
    """The template tasks this one stands for: itself when it joins none."""
    return task.get("parts") or [task]


def holds(task: dict, name: str) -> bool:
    return task["id"] == name or any(part["id"] == name for part in task.get("parts", []))


def task_of(tasks: list[dict], name: str) -> dict | None:
    """The task with this id, else the one that joined it."""
    return next((t for t in tasks if t["id"] == name), None) or \
        next((t for t in tasks if holds(t, name)), None)


def _outer(paths: list[str]) -> list[str]:
    """The paths without those that lie inside another one."""
    kept: list[str] = []
    for path in sorted(dict.fromkeys(paths), key=lambda p: len(p.rstrip("/"))):
        if not any(overlaps(path, k) for k in kept):
            kept.append(path)
    return [p for p in dict.fromkeys(paths) if p in kept]


def _before(part: dict, by_id: dict[str, dict]) -> set[str]:
    """Everything the full plan finishes before this part starts."""
    found, left = set(), list(part["depends"])
    while left:
        name = left.pop()
        if name in by_id and name not in found:
            found.add(name)
            left += by_id[name]["depends"]
    return found


def _in_order(parts: list[dict], by_id: dict[str, dict]) -> list[dict]:
    """The parts as the full plan would do them; its row's order where nothing depends."""
    left, done = list(parts), []
    while left:
        names = {p["id"] for p in left}
        done.append(next((p for p in left if not names & _before(p, by_id)), left[0]))
        left.remove(done[-1])
    return done


def _accept(parts: list[dict]) -> list[str]:
    """Every check once. One that several parts ask for says that it is about all of them, so
    evidence about the first never passes for the others."""
    asked: dict[str, list[str]] = {}
    for part in parts:
        for line in dict.fromkeys(part["accept"]):
            asked.setdefault(line, []).append(part["id"])
    return [line if len(names) == 1 else
            f"{line.rstrip('.')}; the evidence covers every joined part: {', '.join(names)}"
            for line, names in asked.items()]


def _owns(parts: list[dict], by_id: dict[str, dict]) -> list[str]:
    """What the parts own. A part that owns nothing (the models put into every scene) changes what
    the tasks before it built, so it brings their paths and the other parts keep theirs."""
    built = [task for task in by_id.values() if task["phase"] not in ("setup", "design")]
    return _outer([path for p in parts for path in p["owns"] or
                   [own for t in built if t["id"] in _before(p, by_id) for own in t["owns"]]])


def _merged(row: dict, parts: list[dict], by_id: dict[str, dict]) -> dict:
    parts = _in_order(parts, by_id)

    def union(key: str) -> list[str]:
        return list(dict.fromkeys(value for part in parts for value in part[key]))

    gate = next((p["gate"] for p in parts if p.get("gate")), None)
    return {"id": row["id"], "phase": row["phase"], "role": row["role"], "title": row["title"],
            "skills": union("skills"), "owns": _owns(parts, by_id),
            "depends": union("depends"), "accept": _accept(parts), "human": False,
            "essential": any(p["essential"] for p in parts), "status": "todo", "attempts": 0,
            "notes": [], **({"gate": gate} if gate else {}),
            **({"long": True} if any(p.get("long") for p in parts) else {}),
            "parts": [{k: p[k] for k in ("id", "role", "title", "skills")} for p in parts]}


def join(tasks: list[dict], rows: list[dict], phases: tuple[str, ...]) -> list[dict]:
    """The same plan with the parts of each row in one task. A row with fewer than two parts in
    this plan changes nothing. What waited for a part waits for the task that holds it, unless that
    task comes in a later phase: then the part's check moved there."""
    by_id = {t["id"]: t for t in tasks}
    where, first = {}, {}
    for row in rows:
        parts = [by_id[name] for name in row["parts"] if name in by_id]
        if len(parts) > 1:
            merged = _merged(row, parts, by_id)
            where.update({p["id"]: merged for p in parts})
            first[id(merged)] = min(tasks.index(p) for p in parts)
    result = [t for t in tasks if t["id"] not in where]
    result += {id(t): t for t in where.values()}.values()
    order = {t["id"]: n for n, t in enumerate(tasks)}
    result.sort(key=lambda t: (phases.index(t["phase"]), first.get(id(t), order.get(t["id"], 0))))
    for task in result:
        held = [where.get(d) or by_id[d] for d in task["depends"]]
        task["depends"] = list(dict.fromkeys(
            d["id"] for d in held if d is not task
            and phases.index(d["phase"]) <= phases.index(task["phase"])))
    return result
