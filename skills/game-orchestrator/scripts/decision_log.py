"""The decision log of a run: what a worker decides goes in, a later choice replaces the earlier
one, and nothing a worker says replaces an answer of the person.

Imported by orchestrate.py; it has no command line. `current` follows the same rules as
src/forjia/project/decisions.py, which writes what the workers read.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from plan_files import write_atomic
from plan_schedule import InputError
from task_report import objects_in

DECISIONS = ".forjia/decisions.json"


def _flat(value) -> str:
    return " ".join(str(value).lower().split())


def _reaches(row: dict, other: dict) -> bool:
    """Both answer one question, and `row` is about the whole game or about the same task."""
    return _flat(row.get("question")) == _flat(other.get("question")) \
        and row.get("task") in (None, other.get("task"))


def _ends(new: dict, old: dict) -> bool:
    if new.get("auto") is not True:
        return new.get("reopen") is True and _reaches(new, old)
    return new.get("reopen") is True and old.get("auto") is True and _same(new, old)


def _same(row: dict, other: dict) -> bool:
    return all(_flat(row.get(key)) == _flat(other.get(key))
               for key in ("skill", "question", "task"))


def current(log: list) -> list[dict]:
    """The decisions in force: not replaced by a later one, nor against the person's answer."""
    rows = [row for row in log if isinstance(row, dict)]
    left = [row for n, row in enumerate(rows) if not any(_ends(new, row) for new in rows[n + 1:])]
    person = [row for row in left if row.get("auto") is not True]
    return [row for row in left
            if row.get("auto") is not True or not any(_reaches(p, row) for p in person)]


def read(root: Path) -> list:
    path = root / DECISIONS
    try:
        log = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"cannot read {DECISIONS}: {exc}") from exc
    if not isinstance(log, list):
        raise InputError(f"{DECISIONS} must be a JSON list")
    return log


def against_the_person(root: Path, task: dict, report: dict) -> list[str]:
    """The report's decisions that answer again, in another way, what the person answered."""
    rows = objects_in(report, "decisions")[0]
    person = [d for d in current(read(root)) if d.get("auto") is not True] if rows else []
    return [f"report: the person already answered '{row.get('question')}': "
            f"\"{said.get('choice')}\". Build that and take this row out of 'decisions'; a detail "
            "their answer leaves open is a question of its own"
            for row in rows for said in person
            if _reaches(said, {**row, "task": task["id"]})
            and _flat(row.get("choice")) != _flat(said.get("choice"))]


def record(root: Path, task: dict, report: dict) -> int:
    """Append the report's decisions with the date, the task and "auto": true. One that changes
    what this task decided before is marked "reopen"; one that says the same is not repeated."""
    log, count = read(root), 0
    person = [d for d in current(log) if d.get("auto") is not True]
    for row in objects_in(report, "decisions")[0]:
        new = {"date": datetime.date.today().isoformat(), **row, "task": task["id"], "auto": True}
        new.pop("reopen", None)
        before = [d for d in log if isinstance(d, dict) and d.get("auto") is True
                  and _same(d, new)]
        if any(_reaches(said, new) for said in person) or (
                before and _flat(before[-1].get("choice")) == _flat(new.get("choice"))):
            continue
        log.append({**new, "reopen": True} if before else new)
        count += 1
    if count:
        write_atomic(root / DECISIONS, json.dumps(log, indent=2, ensure_ascii=False) + "\n")
    return count
