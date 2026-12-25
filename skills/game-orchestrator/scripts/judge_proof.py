"""Who wrote a verdict: the judge's own answer, as the agent program saw it.

In a program with a hook for the end of a subagent (Claude Code, Codex), `forjia flow hook`
writes to ANSWERS every answer a `game-reviewer` or a `game-guardian` gives, one JSON object per
line, and the agent may not write that file:

  {"kind": "answer", "at": T, "agent": A, "judge": "reviewer", "id": SUBAGENT, "answer": {...}}
  {"kind": "unread", "at": T, "agent": A, "judge": J, "id": SUBAGENT}   it held no readable verdict
  {"kind": "asked", "at": T, "agent": A}    the `verdict` command starts in such a program

`verdict` then records the judge's answer from here, never the text it was given. In any other
program nothing sees the judges: the verdict is recorded with no proof, and the delivery gate and
the report say so.

Imported by orchestrate.py and by release-checklist's delivery_gate.py, so it imports no other
script; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

ANSWERS = ".forjia/judge-answers.jsonl"
STAMP = "%Y-%m-%dT%H:%M:%SZ"
ASKED_S = 900  # from the hook to the command, with time to approve it (common practice)
REVIEW = ".forjia/fun/review.json"


def rows(root: Path) -> list[dict]:
    try:
        lines = (root / ANSWERS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("at"), str):
            found.append(row)
    return found


def seen_by(root: Path, now: str) -> str | None:
    """The program that runs this `verdict` and can see its judges, or None."""
    asked = [row for row in rows(root) if row.get("kind") == "asked"]
    if not asked:
        return None
    try:
        age = (datetime.datetime.strptime(now, STAMP)
               - datetime.datetime.strptime(asked[-1]["at"], STAMP)).total_seconds()
    except ValueError:
        return None
    return str(asked[-1].get("agent")) if age <= ASKED_S else None


def round_start(plan: dict, tid: str) -> str:
    """When the task last went to review; an older answer judged another round."""
    return next((e["at"] for e in reversed(plan.get("log") or [])
                 if e.get("task") == tid and e.get("to") == "review"), "")


def answer(root: Path, plan: dict, tid: str, judge: str) -> dict | None:
    """The judge's last answer about this round of the task."""
    since = round_start(plan, tid)
    return next((row for row in reversed(rows(root)) if row.get("kind") == "answer"
                 and row.get("judge") == judge and row["at"] >= since
                 and isinstance(row.get("answer"), dict)
                 and row["answer"].get("task") == tid), None)


def unread(root: Path, plan: dict, tid: str, judge: str) -> bool:
    """A judge ran in this round and the program showed no verdict of it: nobody is to blame."""
    since = round_start(plan, tid)
    return any(row.get("kind") == "unread" and row.get("judge") == judge and row["at"] >= since
               for row in rows(root))


def proof(row: dict) -> dict:
    return {key: row.get(key) for key in ("agent", "id", "at")}


# ------------------------------------------------------------------ the fun scores


def owes_fun(task: dict) -> bool:
    return any("fun_review.py verdict" in str(line) for line in task.get("accept") or [])


def fun_scores(root: Path) -> dict:
    """The scores of the fun review file, {} when there are none."""
    try:
        review = json.loads((root / REVIEW).read_text(encoding="utf-8-sig"))
        return {dim: row.get("score") for dim, row in review["scores"].items()
                if row.get("score") is not None}
    except (OSError, ValueError, LookupError, TypeError, AttributeError):
        return {}


# ------------------------------------------------------------------ the delivery


def problems(root: Path, plan: dict, tasks: list[dict]) -> tuple[list[str], list[str]]:
    """(problems, warnings) of the verdicts recorded in these tasks."""
    broken, unproven, scored = [], [], []
    for task in tasks:
        verdicts = task.get("verdicts")
        for judge, said in (verdicts if isinstance(verdicts, dict) else {}).items():
            if not isinstance(said, dict):
                continue
            row = answer(root, plan, task["id"], judge)
            if row and row["answer"].get("verdict") != said.get("verdict"):
                broken.append(f"{task['id']}: the plan says the {judge} said "
                              f"{said.get('verdict')}, and it said "
                              f"{row['answer'].get('verdict')}")
            elif said.get("proof") and (row is None or row["answer"].get("fun")
                                        != said.get("fun")):
                broken.append(f"{task['id']}: its {judge} verdict is not what the judge "
                              f"answered in {ANSWERS}: judge it again")
            elif not said.get("proof"):
                unproven.append(f"{task['id']} ({judge})")
            if said.get("fun"):
                scored.append(said["fun"])
    judging = any(owes_fun(t) and t.get("status") == "review" and not any(
        v.get("fun") for v in (t.get("verdicts") or {}).values()) for t in tasks)
    if scored and not judging and fun_scores(root) not in scored:
        broken.append(f"the scores in {REVIEW} are not the ones a judge gave: a fresh reviewer "
                      "scores the game again")
    warnings = [f"nobody can prove who judged {len(unproven)} verdict(s): this program does not "
                "show ForjIA the answers of its subagents, so the agent that built the game may "
                f"have written them: {', '.join(unproven[:12])}"
                f"{'...' if len(unproven) > 12 else ''}"] if unproven else []
    return broken, warnings
