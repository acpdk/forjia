"""Which entries of `.forjia/decisions.json` are in force.

The log keeps every answer, so a reader that takes it whole gets the old choice beside the new
one. The rules are those of skills/game-orchestrator/scripts/decision_log.py, which writes what
the workers decide; tests/test_decisions.py holds the two together.
"""

from __future__ import annotations


def _flat(value) -> str:
    return " ".join(str(value).lower().split())


def by_person(row: dict) -> bool:
    return row.get("auto") is not True


def _reaches(row: dict, other: dict) -> bool:
    """Both answer one question, and `row` is about the whole game or about the same task."""
    return _flat(row.get("question")) == _flat(other.get("question")) \
        and row.get("task") in (None, other.get("task"))


def _ends(new: dict, old: dict) -> bool:
    if new.get("reopen") is not True:
        return False
    if by_person(new):
        return _reaches(new, old)
    return not by_person(old) and all(_flat(new.get(key)) == _flat(old.get(key))
                                      for key in ("skill", "question", "task"))


def in_force(log: list) -> tuple[list[dict], list[dict]]:
    """(in force, replaced): a later `reopen` replaces the earlier answer, and an automatic
    decision never stands against an answer of the person."""
    rows = [row for row in log if isinstance(row, dict)]
    ended = [any(_ends(new, row) for new in rows[n + 1:]) for n, row in enumerate(rows)]
    person = [row for row, gone in zip(rows, ended, strict=True) if not gone and by_person(row)]
    keep, replaced = [], []
    for row, gone in zip(rows, ended, strict=True):
        gone = gone or (not by_person(row) and any(_reaches(p, row) for p in person))
        (replaced if gone else keep).append(row)
    return keep, replaced
