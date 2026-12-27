"""Move, add and count the tasks of a plan."""

from __future__ import annotations

import json
from pathlib import Path

import code_gate
import plan_cuts
import plan_join
import task_gate
import task_report
from plan_check import PHASES, STATUSES, plan_problems
from plan_files import now, text
from plan_schedule import (
    FINISHED,
    InputError,
    critical_path,
    ready,
    sibling_script,
    unfinished,
    waits,
)
from run_models import MAX_ATTEMPTS

# Milestone reached when every task of the phase and of the phases before it is finished. Alpha is
# playable from start to end (scope-and-milestones), which `integration` proves in systems.
PHASE_MILESTONE = {"design": "concept", "fun-gate": "prototype", "production": "vertical-slice",
                   "systems": "alpha", "polish": "beta", "release": "release"}
TRANSITIONS = {
    "todo": {"doing", "skipped", "handoff"},
    "doing": {"review", "todo", "failed", "handoff"},
    "review": {"done", "todo", "failed", "handoff"},
    "failed": {"todo", "skipped"},
    "done": {"todo"},
    "skipped": {"todo"},
    "handoff": {"todo"},
}
NOTE_REQUIRED = {"skipped", "failed", "handoff"}


def left_out(root: Path, task: dict) -> bool:
    """The task makes only music or sound the person asked, in their words, not to have."""
    return plan_cuts.unwanted(task, sibling_script("audio-to-engine",
                                                   "check_audio_map").left_out(root))


def no_task(plan: dict, tid: str) -> InputError:
    holder = plan_join.task_of(plan["tasks"], tid)
    return InputError(f"no task {tid!r} in the plan" + (
        f": it is one part of {holder['id']!r}" if holder else ""))


def set_status(plan: dict, tid: str, status: str, note: str | None,
               unwanted: bool = False, ahead: bool = False) -> dict:
    task = next((t for t in plan["tasks"] if t["id"] == tid), None)
    if task is None:
        raise no_task(plan, tid)
    if status not in STATUSES:
        raise InputError(f"status must be one of {', '.join(STATUSES)}")
    current = task["status"]
    stop = task.get("role") == "orchestrator"
    if stop and status == "review":
        raise InputError(f"task {tid}: a phase stop has no review; set it done with the answers")
    if stop and status == "done" and current == "doing":
        if not text(note):
            raise InputError(f"task {tid}: 'done' needs --note with the person's answers")
    elif status not in TRANSITIONS[current]:
        raise InputError(f"task {tid}: cannot go from {current} to {status}; allowed: "
                         + ", ".join(sorted(TRANSITIONS[current])))
    if status in NOTE_REQUIRED and not text(note):
        raise InputError(f"task {tid}: '{status}' needs --note saying why")
    if status == "handoff" and not task.get("human"):
        raise InputError(f"task {tid}: only a task marked human can be handed off")
    if status == "skipped" and plan_cuts.kept(task) and not unwanted and \
            not any(t.get("replaces") == tid for t in plan["tasks"]):
        raise InputError(f"task {tid} is essential (the game is not finished without it): "
                         f"never cut it; add a smaller version with `add --replaces {tid}` "
                         "first, then skip it")
    if status == "doing" and task_report.enforced(plan):
        if why := waits(plan, task, ahead):
            hint = "" if ahead or waits(plan, task, early=True) else \
                "; --early starts it while they are judged"
            raise InputError(f"task {tid} cannot start yet: " + "; ".join(why) + hint)
        task.pop("early", None)
        if built_on := unfinished(plan, task["depends"]):
            task["early"] = built_on
    if status == "done" and current == "review" and not text(note):
        raise InputError(f"task {tid}: 'done' needs --note naming the evidence that passed")
    if current == "failed" and status == "todo":
        task["attempts"] = 0  # a replanned task gets its full review rounds again
    if current in ("failed", "done") and status == "todo":
        task_gate.close_round(task)
    if current == "review" and status == "todo":
        task["attempts"] += 1
        if task["attempts"] >= plan.get("max_attempts", MAX_ATTEMPTS):
            status = "failed"
            note = (note or "") + f" (failed after {task['attempts']} review rounds; replan it)"
        task_gate.base_sent_back(plan, tid)
    task["status"] = status
    if text(note):
        task["notes"].append(note.strip())
    plan.setdefault("log", []).append({"at": now(), "task": tid, "from": current,
                                       "to": status, "note": (note or "").strip()})
    return task


def add_task(plan: dict, raw: str, replaces: str | None = None,
             feeds: list[str] | None = None) -> dict:
    try:
        task = json.loads(raw)
    except ValueError as exc:
        raise InputError(f"--task is not valid JSON: {exc}") from exc
    if not isinstance(task, dict):
        raise InputError("--task must be a JSON object")
    if task.get("status", "todo") != "todo" or task.get("attempts") or task.get("verdicts"):
        raise InputError("a new task starts as 'todo', with no attempts and no verdicts")
    for key, value in (("status", "todo"), ("attempts", 0), ("human", False),
                       ("essential", False)):
        task.setdefault(key, value)
    for key in ("skills", "owns", "depends", "accept", "notes"):
        task.setdefault(key, [])
    if task.get("role") == "programmer" and isinstance(task["skills"], list):
        task["skills"] = code_gate.with_code_skill(task["skills"])
    by_id = {t["id"]: t for t in plan["tasks"]}
    targets = [(plan_join.task_of(plan["tasks"], f) or {"id": f})["id"] for f in feeds or []]
    if replaces:
        if replaces not in by_id:
            raise InputError(f"--replaces: no task {replaces!r}")
        targets += [t["id"] for t in plan["tasks"] if replaces in t["depends"]]
        task["replaces"] = replaces
        # the smaller version of an essential task is essential too: music stays music
        task["essential"] = bool(task.get("essential") or by_id[replaces].get("essential"))
    unknown = [t for t in targets if t not in by_id]
    if unknown:
        raise InputError("--feeds: unknown task(s) " + ", ".join(unknown))
    trial_tasks = [dict(t, depends=t["depends"] + [task.get("id")])
                   if t["id"] in targets and task.get("id") not in t["depends"] else t
                   for t in plan["tasks"]]
    trial = dict(plan, tasks=[*trial_tasks, task])
    problems, _ = plan_problems(trial)
    if problems:
        raise InputError("the new task breaks the plan: " + "; ".join(problems))
    plan["tasks"] = trial["tasks"]
    plan.setdefault("log", []).append({"at": now(), "task": task["id"], "from": None,
                                       "to": "todo", "note": "added"})
    return task


def summary(plan: dict) -> dict:
    phases = {}
    for phase in PHASES:
        tasks = [t for t in plan["tasks"] if t["phase"] == phase]
        phases[phase] = {s: sum(t["status"] == s for t in tasks) for s in STATUSES
                         if any(t["status"] == s for t in tasks)}
        phases[phase]["total"] = len(tasks)
    milestone = None
    for phase in PHASES:
        if all(t["status"] in FINISHED for t in plan["tasks"] if t["phase"] == phase):
            milestone = PHASE_MILESTONE.get(phase, milestone)
        else:
            break
    current = next((p for p in PHASES if any(t["status"] not in FINISHED
                                             for t in plan["tasks"] if t["phase"] == p)), None)
    total = len(plan["tasks"])
    finished = sum(t["status"] in FINISHED for t in plan["tasks"])
    skipped = [t["id"] for t in plan["tasks"] if t["status"] == "skipped"]
    waiting, blocked = ready(plan)
    done_phases = [p for p in PHASES if phases[p]["total"]
                   and all(t["status"] in FINISHED for t in plan["tasks"] if t["phase"] == p)]
    return {"game": plan.get("game"), "current_phase": current, "milestone_reached": milestone,
            "finished_phases": done_phases,
            "finished": finished, "total": total, "complete": finished == total,
            "skipped": skipped,
            "ready": [t["id"] for t in waiting], "blocked_by_failed": blocked,
            "failed": [t["id"] for t in plan["tasks"] if t["status"] == "failed"],
            "running": [t["id"] for t in plan["tasks"] if t["status"] in ("doing", "review")],
            "critical_path": critical_path(plan), "phases": phases,
            "polish_list": plan.get("polish_list", [])}
