"""What is wrong with a plan: ids, roles, phases, dependencies, ownership and statuses."""

from __future__ import annotations

from pathlib import Path

from plan_brief import ID_RE, SMALL
from plan_files import read_json, text
from plan_schedule import InputError, bad_owned, cycle

# Other programs read the plan (docs/EDITOR-CONTRACT.md): a new field keeps the number.
PLAN_FORMAT = 1
PHASES = ("setup", "design", "prototype", "fun-gate", "production", "systems", "polish",
          "release")

# "orchestrator": a phase stop the orchestrator handles itself (it asks the person), no worker.
ROLES = ("designer", "programmer", "artist", "audio", "ui", "qa", "reviewer", "guardian",
         "orchestrator")
STATUSES = ("todo", "doing", "review", "done", "failed", "skipped", "handoff")
GATES = ("delivery", "code")


def later_phase(dep: dict, task: dict) -> bool:
    phases = (dep.get("phase"), task.get("phase"))
    return all(p in PHASES for p in phases) and \
        PHASES.index(phases[0]) > PHASES.index(phases[1])


def plan_problems(plan) -> tuple[list[str], list[str]]:
    if not isinstance(plan, dict) or not isinstance(plan.get("tasks"), list):
        return ["the plan must be an object with a 'tasks' list"], []
    problems: list[str] = []
    warnings: list[str] = []
    tasks: dict[str, dict] = {}
    for index, task in enumerate(plan["tasks"]):
        label = f"tasks[{index}]"
        if not isinstance(task, dict):
            problems.append(f"{label}: must be an object")
            continue
        tid = task.get("id")
        if not (isinstance(tid, str) and ID_RE.match(tid)):
            problems.append(f"{label}: 'id' must be lowercase words joined by hyphens")
            continue
        if tid in tasks:
            problems.append(f"task {tid}: id used twice")
            continue
        tasks[tid] = task
        label = f"task {tid}"
        if task.get("phase") not in PHASES:
            problems.append(f"{label}: phase must be one of {', '.join(PHASES)}")
        if task.get("role") not in ROLES:
            problems.append(f"{label}: role must be one of {', '.join(ROLES)}")
        if task.get("status") not in STATUSES:
            problems.append(f"{label}: status must be one of {', '.join(STATUSES)}")
        if text(task.get("title")) is None:
            problems.append(f"{label}: needs a title")
        for key in ("skills", "owns", "depends", "accept", "notes"):
            value = task.get(key)
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                problems.append(f"{label}: '{key}' must be a list of strings")
                task[key] = []
        if not task["accept"]:
            problems.append(f"{label}: needs at least one acceptance check; 'done' must be "
                            "provable")
        if any(bad_owned(p) for p in task["owns"]):
            problems.append(f"{label}: owned paths must be relative, inside the project and not "
                            "the whole project (leave 'owns' empty to run the task alone)")
        attempts = task.get("attempts")
        if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 0:
            problems.append(f"{label}: 'attempts' must be a whole number >= 0")
        if task.get("status") == "handoff" and not task.get("human"):
            problems.append(f"{label}: only a task marked human can be handed off")
        if not isinstance(task.get("essential", False), bool):
            problems.append(f"{label}: 'essential' must be true or false")
        if task.get("gate") not in (None, *GATES):
            problems.append(f"{label}: 'gate' must be one of {', '.join(GATES)}")
        if task.get("role") == "orchestrator":
            ask = task.get("ask")
            if not isinstance(ask, list) or not ask or not all(text(q) for q in ask):
                problems.append(f"{label}: a phase stop needs 'ask', the key questions to put "
                                "to the person")
            if task["owns"]:
                problems.append(f"{label}: a phase stop owns no paths")
    for tid, task in tasks.items():
        if "replaces" in task and task["replaces"] not in tasks:
            problems.append(f"task {tid}: replaces unknown task {task['replaces']!r}")
        for dep in task["depends"]:
            if dep not in tasks:
                problems.append(f"task {tid}: depends on unknown task {dep!r}")
            elif later_phase(tasks[dep], task):
                problems.append(f"task {tid}: depends on {dep}, which is in a later phase")
    loop = cycle(tasks)
    if loop:
        problems.append("dependency cycle: " + " -> ".join(loop))
    present = [t.get("phase") for t in tasks.values()]
    small = plan.get("deliverable") in SMALL
    missing = [p for p in (("setup", "design", "release") if small else PHASES)
               if p not in present]
    if missing:
        problems.append("phases with no task: " + ", ".join(missing)
                        + "; a one-shot plan runs every phase from setup to release")
    if "final-review" not in tasks:
        warnings.append("no final-review task; add one that checks every acceptance criterion")
    return problems, warnings


def load_plan(path: Path) -> dict:
    plan = read_json(path, "plan")
    problems, _ = plan_problems(plan)
    if problems:
        raise InputError(f"{path} is not a valid plan: " + "; ".join(problems[:5]))
    return plan
