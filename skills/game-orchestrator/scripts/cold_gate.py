"""The cold read of a task that writes what characters say: before any judge looks at it, a reader
who gets only the exported page says what it understood.

Imported by orchestrate.py; it has no command line. The page, the answer and what is still open
belong to narrative-review (its cold_read.py); this module only says when a task owes them.
Python 3.10+, standard library only.
"""

from __future__ import annotations

from pathlib import Path

import task_gate
from plan_schedule import InputError, sibling_script

READER = "reader"
SCRIPT = "<skills>/narrative-review/scripts/narrative_review.py"
ENOUGH = 3  # readings after which an open scene goes back to its plain draft (common practice)


def _reads():
    return sibling_script("narrative-review", "cold_read")


def _command(task: dict, name: str) -> list[str] | None:
    """The words after `narrative_review.py NAME` in the task's `accept` lines."""
    return next((c[2:] for line in task["accept"] for c in task_gate.commands(line)
                 if c[:2] == [SCRIPT, name] and len(c) > 2), None)


def page_of(task: dict) -> Path | None:
    """The page this task must have read cold: it lies beside the review whose verdict it owes.
    None for a task that writes no conversation."""
    review = _command(task, "verdict")
    return Path(review[0]).with_name(_reads().EXPORT) if review else None


def tables_of(task: dict) -> str:
    """The tables of the task's own export, for the command the judge runs on the same ones."""
    words = _command(task, "export") or []
    named = words[:next((n for n, w in enumerate(words) if w.startswith("--")), len(words))]
    return " ".join(named) or "<each line table of the task>"


def _status(task: dict, root: Path) -> dict:
    try:
        return _reads().status(_state(task, root), root)
    except _reads().InputError as exc:
        raise InputError(str(exc)) from exc


def _state(task: dict, root: Path) -> Path:
    page = page_of(task)
    if page is None:
        raise InputError(f"task {task['id']} writes no conversation: it has no cold reader")
    return root / page.with_name(_reads().STATE)


def order(task: dict, root: Path) -> str:
    """The whole prompt of the reader: the exported page, and not one word of ours."""
    found = _status(task, root)
    if found["state"] == "stale":
        raise InputError(found["problems"][0])
    return (root / page_of(task)).read_text(encoding="utf-8")


def record(task: dict, root: Path, raw: str, plan_path: str) -> tuple[list[str], str]:
    """Keep the reader's answer. (what is wrong with it or still open, who acts next)."""
    path = _state(task, root)
    if task["status"] != "doing":
        raise InputError(f"task {task['id']} is {task['status']}: the cold read comes before its "
                         "review, while it is doing")
    try:
        wrong, _ = _reads().record(path, raw, root)
    except _reads().InputError as exc:
        raise InputError(str(exc)) from exc
    if wrong:
        return wrong, "this answer was not kept: " + _start(task, plan_path)
    return problems(task, root, plan_path)


def problems(task: dict, root: Path, plan_path: str) -> tuple[list[str], str]:
    """Why the task cannot go to its judges yet, and who acts next."""
    if page_of(task) is None:
        return [], ""
    try:
        found = _status(task, root)
    except InputError as exc:
        return [str(exc)], "the worker exports its text (dialogue-writing, the cold read)"
    if found["state"] == "clean":
        return [], f"set {task['id']} review"
    if found["state"] != "open":
        return found["problems"], _start(task, plan_path)
    back = "send the list to the same worker: it rewrites those lines, a scene nobody followed " \
           "whole and from its plain draft, and exports the page again. Then " \
        if found["readings"] < ENOUGH else \
        f"{found['readings']} readers did not follow this: the worker puts the open scenes back " \
        "to their plain draft, with no voice on top, and exports the page again. Then "
    return found["problems"], back + _start(task, plan_path)


def left_open(task: dict, root: Path) -> list[str]:
    """What a reader of this very text could not follow: the worker's own problem, unlike a text
    that nobody has read yet."""
    if page_of(task) is None:
        return []
    try:
        found = _status(task, root)
    except InputError:
        return []
    return [f"cold read: {line}" for line in found["problems"]] if found["state"] == "open" else []


def _start(task: dict, plan_path: str) -> str:
    return f"start a fresh game-{READER} on the strong tier; its whole prompt is the text of " \
           f"`orchestrate.py order {plan_path} {task['id']} --for {READER}` (no file, no story, " \
           "no hint), and its answer is recorded as it came with `orchestrate.py verdict " \
           f"{plan_path} {task['id']} --by {READER}`"


def judging_first(task: dict, blind: bool) -> list[str]:
    """What a judge of the text reads, and in which order: the story last, because whoever knows it
    reads what is not on the page."""
    page = page_of(task)
    if page is None:
        return []
    review = _command(task, "verdict")[0]
    beside = page.with_name(_reads().COMPARISON).as_posix()
    when = "After `blind.md` and before" if blind else "Before"
    return ["## First: what a player understands", "",
            f"This task writes what characters say. {when} the report, the story, the bible or the "
            "line tables, with the skill `narrative-review` (steps 4 to 6):", "",
            f"1. Run `python {SCRIPT} prepare {tables_of(task)} --out {review}` and read "
            f"`{beside}`: what each line means beside what a reader who saw only the game "
            "understood.",
            "2. Write every line understood in another way than meant, sign the comparison, and "
            "score `sense` and `language`. Under 3 of 4, or one line that says something else, is "
            "a `fix` of kind `visible`; plain words never are.",
            "3. Only then open the rest, score the other dimensions and run `verdict`.", ""]
