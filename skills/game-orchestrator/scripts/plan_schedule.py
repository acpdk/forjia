"""Which plan tasks may start now: owned paths, dependencies and the critical path.

Imported by orchestrate.py; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations

import functools
import importlib.util
import posixpath
import re
import sys
from pathlib import Path

FINISHED = {"done", "skipped", "handoff"}  # a dependency on these is satisfied
KEPT = (".git", ".forjia")


class InputError(Exception):
    """Bad input: orchestrate.py prints it and exits 2."""


def normal(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/")).casefold()


def bad_owned(path: str) -> bool:
    flat = path.replace("\\", "/")
    return (flat.startswith("/") or re.match(r"[A-Za-z]:", flat) is not None
            or ".." in flat.split("/") or normal(flat) in (".", ""))


def kept(path: str) -> bool:
    """The repository's own data and the run's state and evidence: no grant or request opens them.
    Windows ignores dots and spaces at the end of a name."""
    return any(part.rstrip(". ") in KEPT for part in normal(path).split("/"))


def overlaps(first: str, second: str) -> bool:
    """Two owned paths overlap when one is the other or lies inside it. Paths are compared
    with forward slashes and without case, because Windows and macOS file systems ignore it."""
    a, b = normal(first), normal(second)
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def covers(owned: list[str], path: str) -> bool:
    """path is one of the owned paths or lies inside one."""
    child = normal(path)
    return any(child == normal(own) or child.startswith(normal(own) + "/") for own in owned)


def grant(plan: dict, task: dict, path: str, why: str) -> bool:
    """Let a task change a path outside its own, on the record: the path joins `owns`, so every
    check that reads owned paths (parallel slots, the report, the code size) knows it, and the
    reason goes to `granted` and to the notes of the worker and its judges. False when the task
    owned the path already."""
    if bad_owned(path):
        raise InputError(f"{path!r} must be a relative path inside the project")
    if kept(path):
        raise InputError(f"{path!r} is never granted: {' and '.join(KEPT)} hold the repository and "
                         "the evidence of the run")
    if not why.strip():
        raise InputError("a grant needs its reason (--note): the judges read it")
    if not task["owns"]:
        raise InputError(f"task {task['id']} owns no paths, so it may change any file already")
    if task["status"] not in ("todo", "doing", "review"):
        raise InputError(f"task {task['id']} is {task['status']}: add a task for the change")
    if covers(task["owns"], path):
        return False
    if task["status"] != "todo":
        for other in plan["tasks"]:
            if other is not task and other["status"] in ("doing", "review") and (
                    not other["owns"] or any(overlaps(path, own) for own in other["owns"])):
                raise InputError(f"{other['id']} is in {other['status']} and owns {path}: ask it "
                                 "in `requests`, or grant the path when that task ends")
    task["owns"].append(path)
    task.setdefault("granted", []).append({"path": path, "why": why.strip()})
    task["notes"].append(f"granted {path}: {why.strip()}")
    return True


def cycle(tasks: dict[str, dict]) -> list[str] | None:
    state: dict[str, int] = {}
    for start in tasks:
        if state.get(start):
            continue
        stack = [(start, iter(tasks[start]["depends"]))]
        path = [start]
        state[start] = 1
        while stack:
            node, deps = stack[-1]
            dep = next(deps, None)
            if dep is None:
                state[node] = 2
                stack.pop()
                path.pop()
            elif dep in tasks and state.get(dep) == 1:
                return [*path[path.index(dep):], dep]
            elif dep in tasks and not state.get(dep):
                state[dep] = 1
                stack.append((dep, iter(tasks[dep]["depends"])))
                path.append(dep)
    return None


def chains(plan: dict) -> dict[str, list[str]]:
    """For each unfinished task, the longest chain of unfinished tasks that starts with it and
    follows the tasks waiting for it. Its length is how many steps the run still needs after
    the task starts, so the longest chains go first."""
    open_ids = {t["id"] for t in plan["tasks"] if t["status"] not in FINISHED}
    waiting_for: dict[str, list[str]] = {tid: [] for tid in open_ids}
    for task in plan["tasks"]:
        if task["id"] in open_ids:
            for dep in task["depends"]:
                if dep in waiting_for:
                    waiting_for[dep].append(task["id"])
    found: dict[str, list[str]] = {}

    def walk(tid: str) -> list[str]:
        if tid not in found:
            found[tid] = [tid]  # guards a cycle in a hand-edited plan; check reports it
            longest = max((walk(n) for n in waiting_for[tid]), key=len, default=[])
            found[tid] = [tid, *longest]
        return found[tid]

    for tid in sorted(open_ids):
        walk(tid)
    return found


def critical_path(plan: dict) -> list[str]:
    """The longest chain of unfinished tasks: the least time the rest of the run can take."""
    return max(chains(plan).values(), key=len, default=[])


def unfinished(plan: dict, ids: list[str]) -> list[str]:
    by_id = {t["id"]: t for t in plan["tasks"]}
    return [i for i in ids if by_id.get(i, {}).get("status") not in FINISHED]


def in_review(plan: dict, ids: list[str]) -> bool:
    """Each of these tasks is built and with its judges, so its files exist. The fun gate does not
    count: its judge may stop the game every later task belongs to."""
    by_id = {t["id"]: t for t in plan["tasks"]}
    return all(by_id.get(i, {}).get("status") == "review" and by_id[i]["phase"] != "fun-gate"
               for i in ids)


def waits(plan: dict, task: dict, early: bool = False) -> list[str]:
    """Why a task may not start now, whoever asks: `next` never offers it, and a model that
    starts it anyway builds on work that does not exist or fights another worker's files. `early`
    lets it start on work that waits only for its judges."""
    needs = unfinished(plan, task["depends"])
    early = early and task.get("role") != "orchestrator" and in_review(plan, needs)
    found = [f"it depends on {', '.join(needs)}, not finished"] if needs and not early else []
    for other in plan["tasks"]:
        if other is task or other["status"] not in ("doing", "review"):
            continue
        if not task["owns"] or not other["owns"]:
            alone = task if not task["owns"] else other
            found.append(f"{alone['id']} owns no paths, so it runs alone, and {other['id']} is "
                         f"in {other['status']}")
        elif any(overlaps(a, b) for a in task["owns"] for b in other["owns"]):
            found.append(f"{other['id']} is in {other['status']} and owns some of its paths")
    return found


def ready(plan: dict) -> tuple[list[dict], list[str]]:
    by_id = {t["id"]: t for t in plan["tasks"]}
    waiting, blocked = [], []
    for task in plan["tasks"]:
        if task["status"] != "todo":
            continue
        deps = [by_id[d] for d in task["depends"] if d in by_id]
        if any(d["status"] == "failed" for d in deps):
            blocked.append(task["id"])
        elif all(d["status"] in FINISHED for d in deps):
            waiting.append(task)
    found = chains(plan)
    waiting.sort(key=lambda t: -len(found.get(t["id"], [])))  # stable: plan order breaks ties
    return waiting, blocked


def early(plan: dict) -> list[str]:
    """Tasks that wait only for the judges of what they build on, and whose paths are free."""
    return [t["id"] for t in plan["tasks"] if t["status"] == "todo"
            and waits(plan, t) and not waits(plan, t, early=True)]


def batch(plan: dict, limit: int, together: bool = False) -> list[dict]:
    """Ready tasks to start now. Owned paths never overlap, with each other or with tasks
    already running, and an ownerless task runs alone. `limit` counts workers building
    (`doing`); a task in `review` keeps its paths, since a fix comes back to them, but not a
    worker slot, so the next task builds while the last one is reviewed. Ready tasks come
    longest remaining chain first, so the critical path never waits for a free slot. `together`:
    the host waits for the whole batch, so a long task never shares it with short ones."""
    running = [t for t in plan["tasks"] if t["status"] in ("doing", "review")]
    building = sum(t["status"] == "doing" for t in running)
    taken = [p for t in running for p in t["owns"]]
    if any(not t["owns"] for t in running):
        return []
    chosen: list[dict] = []
    for task in ready(plan)[0]:
        if len(chosen) + building >= limit:
            break
        if not task["owns"]:
            if not chosen and not running:
                return [task]
            continue
        if any(overlaps(a, b) for a in task["owns"] for b in taken):
            continue
        if together and chosen and bool(task.get("long")) != bool(chosen[0].get("long")):
            continue
        chosen.append(task)
        taken += task["owns"]
    return chosen


@functools.lru_cache
def sibling_script(skill: str, name: str):
    """Load a check script from a skill installed next to this one."""
    script = Path(__file__).resolve().parents[2] / skill / "scripts" / f"{name}.py"
    if not script.is_file():
        raise InputError(f"the orchestrator needs the {skill} skill installed next to this "
                         f"one: its scripts/{name}.py is missing")
    if str(script.parent) not in sys.path:  # it imports modules of its own folder
        sys.path.append(str(script.parent))
    spec = importlib.util.spec_from_file_location(name, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
