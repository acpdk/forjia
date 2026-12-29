"""The task gate: what a task must prove before review and before done, checked by the plan.

Imported by orchestrate.py; it has no command line. A plan made by `init` has "checks":
"enforced" and passes through here; a plan from before that field keeps the old rules.

- review: the worker's report (.forjia/reports/<id>.json) is complete, every changed file exists
  and is the task's own, every check the plan cannot run has an artifact on disk, and every
  `accept` command the plan can run passes.
- done: each judge the task needs has recorded `accept` for this round, and every `accept`
  command passes, the ones a judge's scores feed included.

Only check scripts of the installed skills and a few read-only `forjia` commands are run, never
through a shell. Python 3.10+, standard library only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import judge_proof
from decision_log import against_the_person
from plan_join import parts_of
from plan_schedule import InputError, unfinished
from task_accept import accept_problems
from task_report import read_report, report_problems, strangers

GUARDED_ROLES = ("designer", "artist", "audio", "ui")
GUARDED_TASKS = ("soul-review",)
JUDGES = ("reviewer", "guardian")

# What sends a task back. Anything else a judge sees is a note, kept for a polish round.
BLOCKERS = {
    "broken": "the game, or a part of it, does not work",
    "unfinishable": "the game cannot be played from its title to its ending",
    "request": "it breaks what the person asked: the brief, a decision of theirs, the seed or the "
               "style bible",
    "visible": "a player would notice it as a fault",
    "accept": "an `accept` line is not true, with its number in `accept`; a line that is true "
              "but could be better is a note",
}
REGRESSION = "regression"  # later rounds only: this round's change broke something that worked


def review_problems(plan: dict, task: dict, root: Path) -> tuple[dict, list[str], list[str]]:
    """(report, problems, warnings): why the task cannot go to review."""
    report, found = read_report(root, task["id"])
    if found:
        return report, found, []
    found = report_problems(task, report, root) + against_the_person(root, task, report)
    failed, warnings = accept_problems(task, root, judged=False)
    return report, found + failed, warnings + strangers(plan, task, root)


def judges_of(plan: dict, task: dict) -> tuple[str, ...]:
    """Who judges this round. A creative task has a reviewer and a guardian; in a plan with one
    judge per task (`judges: one`) the guardian does both checks, on the stronger model. A later
    round has only the judges that sent the task back: the others have nothing left to judge."""
    guarded = plan.get("soul", True) and any(
        p["role"] in GUARDED_ROLES or p["id"] in GUARDED_TASKS for p in parts_of(task))
    if plan.get("judges") == "one":
        return JUDGES[1:] if guarded else JUDGES[:1]
    judges = JUDGES if guarded else JUDGES[:1]
    back = task.get("sent_back_by") if task.get("attempts") else None
    return tuple(j for j in judges if j in back or (
        j == JUDGES[0] and task.get("left_to_reviewer"))) if back else judges


def open_blockers(task: dict) -> list[str]:
    """What sent the task back last round; empty on a first round."""
    return task.get("blockers", []) if task.get("attempts") else []


def close_round(task: dict) -> None:
    """The task starts over: the next review is a first round again."""
    for key in ("blockers", "sent_back_by"):
        task.pop(key, None)


def send_back(task: dict, note: str | None) -> str:
    """Record what the next round is judged on, and return it as the note for the worker."""
    rows = task.get("verdicts", {})
    task["sent_back_by"] = [] if note else [j for j, v in rows.items() if v["verdict"] == "fix"]
    task["blockers"] = [line for line in (note or "").splitlines() if line.strip()] + [
        f"{judge}: {fix}" for judge, row in rows.items() for fix in row["fixes"]]
    return "\n".join(task["blockers"])


def _fix(row, task: dict) -> str:
    """One entry of `fixes` as a line, or InputError when it is not a blocker."""
    past = open_blockers(task)
    kinds = [*BLOCKERS, *([REGRESSION] if past else [])]
    said = row.get("fix") if isinstance(row, dict) else None
    if not (isinstance(said, str) and said.strip()) or row.get("blocker") not in kinds:
        raise InputError('each entry of \'fixes\' is {"blocker": KIND, "fix": "..."}, with KIND '
                         f"one of {', '.join(kinds)}; what is none of them goes in 'notes' and "
                         "does not send the task back")
    kind, line = row["blocker"], row.get("accept")
    if kind == "accept" and (isinstance(line, bool) or not isinstance(line, int)
                             or not 1 <= line <= len(task["accept"])):
        raise InputError("a fix of kind accept needs 'accept', the number of the line")
    was = row.get("was")
    if past and kind != REGRESSION and (isinstance(was, bool) or not isinstance(was, int)
                                        or not 1 <= was <= len(past)):
        raise InputError("a later round is judged only on the blockers of the last one: give the "
                         f"number of the one still open in 'was' (1 to {len(past)}), use the kind "
                         f"{REGRESSION} for what this round's change broke, or make it a note")
    return f"[{kind}{f' {line}' if kind == 'accept' else ''}] {said.strip()}"


def judge_answer(task: dict, raw: str) -> dict:
    text = raw.strip()
    fence = re.fullmatch(r"```\w*\n(.*)\n```", text, re.DOTALL)  # models often wrap their JSON
    try:
        data = json.loads(fence[1] if fence else text)
    except (ValueError, RecursionError) as exc:
        raise InputError(f"the verdict is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("task") != task["id"]:
        raise InputError(f"the verdict must be a JSON object with 'task' {task['id']!r}")
    return data


def seen_answer(plan: dict, task: dict, judge: str, root: Path, now: str) -> dict | None:
    """The answer the agent program saw the judge give; None where no program sees it."""
    row = judge_proof.answer(root, plan, task["id"], judge)
    host = judge_proof.seen_by(root, now)
    if row is None and host and not judge_proof.unread(root, plan, task["id"], judge):
        raise InputError(f"no `game-{judge}` subagent answered about {task['id']} in this round, "
                         f"and {host} shows ForjIA every answer: start a fresh `game-{judge}` "
                         f"that runs `order PLAN {task['id']} --for {judge}`, and let it "
                         "answer with its JSON. A verdict nobody gave is never recorded")
    return row


def fun_of(task: dict, data: dict, root: Path) -> dict | None:
    """The scores the judge says it gave, which must be the ones in the fun review file."""
    if not judge_proof.owes_fun(task) or data["verdict"] != "accept":
        return None
    said, kept = data.get("fun"), judge_proof.fun_scores(root)
    if not isinstance(said, dict) or not said or said != kept:
        raise InputError("'fun' must hold the score the judge gave to each dimension, the same as "
                         f"in {judge_proof.REVIEW}: the judge writes both, nobody else")
    return said


def record_verdict(plan: dict, task: dict, judge: str, raw: str, root: Path, now: str) -> dict:
    """Store a judge's JSON answer in the task; it counts for this review round only. Its notes go
    to the plan's `polish_list`. The answer the agent program saw wins over the text given."""
    if task["status"] != "review":
        raise InputError(f"task {task['id']} is {task['status']}: a verdict needs a task in "
                         "review")
    judges = judges_of(plan, task)
    if judge not in judges:
        raise InputError(f"task {task['id']} has no {judge} in this round; its judges: "
                         f"{', '.join(judges)}")
    seen = seen_answer(plan, task, judge, root, now)
    data = seen["answer"] if seen else judge_answer(task, raw)
    fixes, evidence, notes = data.get("fixes", []), data.get("evidence"), data.get("notes", [])
    if data.get("verdict") not in ("accept", "fix"):
        raise InputError("'verdict' must be accept or fix")
    if not isinstance(evidence, list) or not evidence:
        raise InputError("'evidence' must list what the judge opened or ran")
    if not isinstance(fixes, list) or bool(fixes) != (data["verdict"] == "fix"):
        raise InputError("'fixes' must list each blocker with `fix`, and be empty with `accept`")
    if not isinstance(notes, list):
        raise InputError("'notes' must be a list: what could be better and blocks nothing")
    fixes = [_fix(row, task) for row in fixes]
    evidence = [str(e) for e in evidence]
    unproved = [n for n in task.get("left_to_reviewer", {}) if not any(
        re.match(rf"accept {n}\b", e.strip(), re.IGNORECASE) for e in evidence)]
    if judge == judges[0] and data["verdict"] == "accept" and unproved:
        raise InputError("the worker left accept " + ", ".join(unproved) + " to you: prove each, "
                         f"with an 'evidence' entry that starts with \"accept {unproved[0]}:\"")
    copied = [t["id"] for t in plan["tasks"] if t is not task and any(
        v["evidence"] == evidence for v in t.get("verdicts", {}).values())]
    if copied:
        raise InputError(f"'evidence' is the same as in {copied[0]}: each verdict lists what the "
                         "judge opened or ran for this task")
    fun = fun_of(task, data, root) if judge == judges[0] else None
    task.setdefault("verdicts", {})[judge] = {
        "verdict": data["verdict"], "evidence": evidence, "fixes": fixes,
        "proof": judge_proof.proof(seen) if seen else None, **({"fun": fun} if fun else {})}
    kept = plan.setdefault("polish_list", [])
    for note in notes:
        row = {"task": task["id"], "note": str(note).strip()}
        if row["note"] and row not in kept:
            kept.append(row)
    return task["verdicts"]


def base_sent_back(plan: dict, tid: str) -> None:
    """Tasks that started early on this one are told it went back, and are judged again."""
    for task in plan["tasks"]:
        if tid in task.get("early", []) and task["status"] in ("doing", "review"):
            task["notes"].append(f"{tid}, which this task built on before it was accepted, went "
                                 "back to its worker: check your work again when it is done")
            task.pop("verdicts", None)


def missing_judges(plan: dict, task: dict) -> list[str]:
    return [j for j in judges_of(plan, task) if j not in task.get("verdicts", {})]


def done_problems(plan: dict, task: dict, root: Path) -> tuple[list[str], list[str]]:
    found = [f"the {judge} has not judged this round: start a fresh one, then record its answer "
             f"with `verdict {task['id']} --by {judge}`" for judge in missing_judges(plan, task)]
    found += [f"the {judge} asked for fixes: set it todo" for judge, row
              in task.get("verdicts", {}).items() if row["verdict"] == "fix"]
    if task.get("early") and (left := unfinished(plan, task["depends"])):
        found.append(f"it started early: it stays in review until {', '.join(left)} finished")
    if found:
        return found, []
    return accept_problems(task, root, judged=True)


def evidence_note(task: dict) -> str:
    return "accepted: " + "; ".join(f"{judge}: {row['evidence'][0]}" for judge, row
                                    in task.get("verdicts", {}).items())
