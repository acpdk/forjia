"""Grow a plan that has already run: a trial into the full game, or a polish round."""

from __future__ import annotations

import re

import plan_join
from plan_brief import SMALL, delivery_of, effort_of, total_levels
from plan_build import PASSES, build_plan, make_task
from plan_check import PHASES, plan_problems
from plan_files import now
from plan_schedule import InputError

PASS_RE = re.compile(r"^polish-(\d+)$")
LEVEL_RE = re.compile(r"^level-\d+$")
ROUTES_LINE = ("a route in docs/qa/cases/ for each case docs/qa/coverage.md marked later, written "
               "before the cases are played")
EXTEND_REOPEN = ("environment-art",)  # built for the trial's levels, redone for the new ones


def add_passes(plan: dict, brief: dict, template: dict, effort: str, ids: set) -> list[dict]:
    """New improvement passes numbered after the last one. Whatever waited for the last pass,
    or for the wired game when there was none, waits for the new ones."""
    passes = sorted((t for t in plan["tasks"] if PASS_RE.match(t["id"])),
                    key=lambda t: int(PASS_RE.match(t["id"]).group(1)))
    row = next(r for r in template["tasks"] if r["id"] == "polish")
    last = passes[-1]["id"] if passes else None
    width = len(PASS_RE.match(last).group(1)) if last else 2
    start = int(PASS_RE.match(last).group(1)) if last else 0
    # a phased run asks at the earlier stops before any new pass starts
    stops = [t["id"] for t in plan["tasks"] if t.get("role") == "orchestrator"
             and PHASES.index(t["phase"]) < PHASES.index(row["phase"])]
    result, previous = [], last
    for n in range(start + 1, start + PASSES[effort] + 1):
        number = f"{n:0{width}d}"
        depends = [d for d in row["depends"] if d in ids] + ([previous] if previous else [])
        result.append(make_task(row, f"polish-{number}", number, depends + stops, brief))
        previous = result[-1]["id"]
    for task in plan["tasks"]:
        waits = last in task["depends"] if last else \
            "integration" in task["depends"] and task["phase"] in ("polish", "release")
        if waits and not PASS_RE.match(task["id"]):
            task["depends"] += [p["id"] for p in result]
    return result


def reopen_after(plan: dict, new: set[str], note: str, added_note: str) -> list[str]:
    """Send every finished task that waits for a new one back to todo, and log both."""
    stamp, reopen, changed = now(), set(new), True
    while changed:
        changed = False
        for task in plan["tasks"]:
            # a skipped task was cut on purpose and stays cut
            if task["id"] in reopen or PASS_RE.match(task["id"]) \
                    or task["status"] not in ("done", "handoff"):
                continue
            if any(d in reopen for d in task["depends"]):
                plan["log"].append({"at": stamp, "task": task["id"], "from": task["status"],
                                    "to": "todo", "note": note})
                task.update(status="todo", attempts=0)
                task["notes"].append(note)
                reopen.add(task["id"])
                changed = True
    plan["log"] += [{"at": stamp, "task": t["id"], "from": None, "to": "todo",
                     "note": added_note} for t in plan["tasks"] if t["id"] in new]
    return sorted(reopen - new)


def extend_plan(plan: dict, brief: dict, template: dict) -> dict:
    """Grow a trial into the full game. The full design was written for every level, so only
    the missing levels, the store page and (in a polished plan) new improvement passes are
    added; tasks that must replay with the bigger game (integration, reviews, builds, later
    phase stops) go back to todo. Finished levels, art, music and the trial's
    passes stay as they are."""
    if plan.get("reach", "full") == "full":
        raise InputError("the plan already builds the full game; nothing to extend")
    full = build_plan(dict(brief, reach="full", mode=plan.get("mode", "oneshot")), template,
                      bool(plan.get("joined")))
    by_id = {t["id"]: t for t in plan["tasks"]}
    # a design task this plan never had comes from a newer template: the design is finished,
    # so adding it would reopen everything built on it
    added = [t for t in full["tasks"] if t["id"] not in by_id and not PASS_RE.match(t["id"])
             and t["phase"] not in ("setup", "design")]
    final_ids = set(by_id) | {t["id"] for t in added}
    for task in full["tasks"]:
        if task["id"] in by_id:
            mine = by_id[task["id"]]
            if LEVEL_RE.match(mine["id"]) and mine["status"] == "done":  # never built again
                continue
            mine["depends"] += [d for d in task["depends"]
                                if d in final_ids and d not in mine["depends"]]
    # new improvement passes for the new content only when this plan polishes before delivering
    new_passes = add_passes(plan, brief, template, plan.get("effort") or effort_of(brief),
                            final_ids) if delivery_of(plan) == "polished" else []
    contract = next((r for r in template["tasks"] if r["id"] == "completion-contract"), None)
    if contract and plan_join.task_of(plan["tasks"], "completion-contract") \
            and "integration" in by_id:
        # the trial closed like a demo; the full game owes its own ending and pieces
        whole = make_task(dict(contract, phase="production"), "completion-contract-full", "",
                          [], brief)
        whole["title"] = "The contract rewritten for the full game: its real ending and pieces"
        by_id["integration"]["depends"].append(whole["id"])
        added.append(whole)
    plan["tasks"] += added + new_passes
    reopen = {t["id"] for t in added + new_passes}
    # scenery is made per level by environment-art, not by the level tasks
    for task in plan["tasks"]:
        if any(plan_join.holds(task, name) for name in EXTEND_REOPEN) \
                and task["status"] in ("done", "handoff"):
            task["depends"] += [t["id"] for t in added if t["phase"] == task["phase"]
                                and t["id"] not in task["depends"] and LEVEL_RE.match(t["id"])]
    reopened = reopen_after(plan, reopen, "reopened: the trial grows into the full game; keep "
                            "what is finished and add only what the new levels need",
                            "added: the trial grows into the full game")
    plan["reach"] = "full"
    plan["levels_total"] = total_levels(brief)
    problems, _ = plan_problems(plan)
    if problems:
        raise InputError("extending broke the plan: " + "; ".join(problems[:5]))
    return {"added": [t["id"] for t in added + new_passes],
            "reopened": reopened}


def polish_plan(plan: dict, brief: dict, template: dict, effort: str) -> dict:
    """A polish round on a delivered game: improvement passes, the QA left for later, and the
    reviews and builds again. Levels, art and music already made are not rebuilt."""
    if plan.get("deliverable") in SMALL:
        raise InputError(f"a {plan['deliverable']} has no polish round; make it the full game "
                         "first")
    final = next((t for t in plan["tasks"] if t["id"] == "final-review"), None)
    if final is None or final["status"] != "done":
        raise InputError("deliver the playable game first: final-review is not done")
    now_brief = dict(brief, polish="now", reach=plan.get("reach", "full"), mode="oneshot")
    full = {t["id"]: t for t in build_plan(now_brief, template,
                                           bool(plan.get("joined")))["tasks"]}
    by_id = {t["id"]: t for t in plan["tasks"]}
    # the first round adds what the playable delivery left out; later rounds find it there
    added = [t for t in full.values() if t["id"] not in by_id and not PASS_RE.match(t["id"])
             and t["phase"] in ("polish", "release")]
    for task in added:
        task["depends"] = [d for d in task["depends"] if not PASS_RE.match(d)]
    plan["tasks"] += added
    ids = {t["id"] for t in plan["tasks"]}
    new_passes = add_passes(plan, now_brief, template, effort, ids)
    new_passes[0]["notes"] += [f"polish list, {row['task']}: {row['note']}"
                               for row in plan.pop("polish_list", [])]
    fresh = {t["id"] for t in added + new_passes}
    for task in plan["tasks"]:
        whole = full.get(task["id"])
        if whole is None or task["id"] in fresh or PASS_RE.match(task["id"]):
            continue
        if whole["phase"] in ("polish", "release"):
            for key in ("accept", "skills", "parts"):  # the checks of a polished delivery
                if key in whole:
                    task[key] = whole[key]
            task["owns"] += [p for p in whole["owns"] if p not in task["owns"]]
            task["depends"] += [d for d in whole["depends"]
                                if d in ids and d not in task["depends"]]
    plan["tasks"] += new_passes
    # the limits and combinations get their routes in feature-qa, not in a rebuilt test plan
    qa = plan_join.task_of(plan["tasks"], "feature-qa")
    if qa is not None and ROUTES_LINE not in qa["accept"]:
        qa["accept"].insert(0, ROUTES_LINE)
    reopened = reopen_after(plan, set(fresh), "reopened: polish round", "added: polish round")
    plan["delivery"] = "polished"
    plan["effort"] = effort
    problems, _ = plan_problems(plan)
    if problems:
        raise InputError("the polish round broke the plan: " + "; ".join(problems[:5]))
    return {"added": sorted(fresh), "reopened": reopened}
