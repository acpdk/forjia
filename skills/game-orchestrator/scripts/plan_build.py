"""Expand the template into the plan of a brief."""

from __future__ import annotations

import code_gate
import engine_skills
import game_tech
import plan_join
from engine_skills import content_root, owned_paths
from plan_brief import (
    SCOPES,
    SMALL,
    TRIAL_LEVELS,
    budget_of,
    deliverable_of,
    devices,
    effort_of,
    mode_of,
    polish_of,
    reach_of,
    technologies,
    total_levels,
)
from plan_check import PHASES, PLAN_FORMAT
from plan_files import now
from plan_schedule import InputError, sibling_script

WHOLE = ("full-game", "demo")  # template tasks with no `when.deliverable` are for these
DELIVERIES = {"later": "playable", "now": "polished"}  # what the delivery gate asks for

# Improvement passes per effort, from the game-loop skill's effort table; ultra has no cap there,
# so the plan starts with 32 and the run adds passes while the reviewer still finds real gains.
PASSES = {"quick": 3, "arcade": 8, "overdrive": 16, "insane": 32, "ultra": 32}
ATTEMPTS = {"max": 4, "balanced": 3, "min": 2}  # common practice: fewer rounds spend less


def scope_index(scope: str) -> int:
    return SCOPES.index(scope) if scope in SCOPES else 1


def applies(when: dict, brief: dict) -> bool:
    content = brief.get("content", {})
    for key, value in when.items():
        if key == "scope_at_least":
            if scope_index(brief["scope"]) < scope_index(value):
                return False
        elif key == "engine":
            if brief["engine"] not in value:
                return False
        elif key == "dims":
            if brief["dims"] not in value:
                return False
        elif key == "multiplayer":
            if content.get("multiplayer", "none") not in value:
                return False
        elif key == "cinematics":
            if content.get("cinematics", "none") not in value:
                return False
        elif key == "sound":  # any of these parts is in the game
            if not any(content.get(part, True) for part in value):
                return False
        elif key == "technology":
            if not set(technologies(brief)) & set(value):
                return False
        elif key == "device":
            if not devices(brief) & set(value):
                return False
        elif key == "targets":  # any of these systems is a target
            if not set(brief.get("targets", [])) & set(value):
                return False
        elif key == "languages_over_one":
            if (len(set(content.get("languages", ["en"]))) > 1) != value:
                return False
        elif key == "deliverable":
            if deliverable_of(brief) not in value:
                return False
        elif key == "polish":
            if polish_of(brief) not in value:
                return False
        elif key == "visual_target":
            if brief.get("visual_target") not in value:
                return False
        elif key == "full_game":
            if (reach_of(brief) == "full") != value:
                return False
        elif bool(content.get(key, False)) != value:
            return False
    return True


def wanted(row: dict, brief: dict) -> bool:
    """A template task runs for a full game and a demo unless its `when` names others."""
    return applies({"deliverable": WHOLE, **row.get("when", {})}, brief)


def expand_skills(skills: list[str], brief: dict) -> list[str]:
    genre = sibling_script("game-completion", "check_completion").genre_skills(
        brief.get("genre") or "")
    return engine_skills.expand(skills, brief, {"{genre}": genre})


def counts(brief: dict) -> dict[str, int]:
    """Levels built now (a trial builds the first ones of the full design) and passes."""
    total = total_levels(brief)
    return {"levels": min(total, TRIAL_LEVELS.get(reach_of(brief), total)),
            "passes": PASSES[effort_of(brief)]}


def for_brief(items: list, brief: dict) -> list[str]:
    """The `accept` or `owns` entries this brief needs: strings, and {"text", "when"} that match."""
    return [item if isinstance(item, str) else item["text"] for item in items
            if isinstance(item, str) or applies(item.get("when", {}), brief)]


def make_task(row: dict, task_id: str, number: str, depends: list[str], brief: dict) -> dict:
    skills = expand_skills(row["skills"] + game_tech.skills_for(
        row["id"], technologies(brief), brief), brief)
    code = [code_gate.ACCEPT] if code_gate.CODE_SKILL in skills else []
    return {
        "id": task_id, "phase": row["phase"], "role": row["role"],
        "title": row["title"].replace("{n}", number),
        "skills": skills,
        "owns": owned_paths({**row, "owns": for_brief(row["owns"], brief)}, number, brief),
        "depends": list(dict.fromkeys(depends)),
        "accept": [a.replace("{n}", number).replace("{content}", content_root(brief))
                   .replace("{delivery}", DELIVERIES[polish_of(brief)])
                   .replace("<scope from game.yaml>", brief["scope"])
                   for a in for_brief(row["accept"], brief)] + code,
        "human": bool(row.get("human", False)),
        "essential": bool(row.get("essential", False)),
        "status": "todo", "attempts": 0, "notes": [],
        **({"gate": row["gate"]} if row.get("gate") else {}),
        **({"long": True} if row.get("long") else {}),
    }


def add_stops(tasks: list[dict], stops: list[dict]) -> list[dict]:
    """Phased mode: after the phases a stop names, the orchestrator asks the person a few key
    cards; every task of a later phase waits for the answers."""
    result = list(tasks)
    for stop in stops:
        after = [t["id"] for t in result if t["phase"] in stop["after"]
                 and t["role"] != "orchestrator"]
        if not after:  # a tech demo or a prototype has no such phase
            continue
        ask = {"id": stop["id"], "phase": stop["phase"], "role": "orchestrator",
               "title": stop["title"], "skills": ["decision-cards"], "owns": [],
               "depends": after, "accept": [stop["accept"]], "ask": list(stop["questions"]),
               "human": False, "essential": False, "status": "todo", "attempts": 0,
               "notes": []}
        later = PHASES.index(stop["phase"])
        for task in result:
            if PHASES.index(task["phase"]) > later and ask["id"] not in task["depends"]:
                task["depends"].append(ask["id"])
        result.append(ask)
    return result


def joins_of(brief: dict, template: dict, joined: bool | None) -> list[dict]:
    """The joins of a small game's plan. A plan that exists keeps the form it was made with."""
    joins = template.get("joins", {})
    if deliverable_of(brief) in SMALL or not (
            brief["scope"] in joins.get("scopes", []) if joined is None else joined):
        return []
    return [row for row in joins["tasks"] if applies(row.get("when", {}), brief)]


def build_plan(brief: dict, template: dict, joined: bool | None = None) -> dict:
    rows = [row for row in template["tasks"] if wanted(row, brief)]
    every = {row["id"] for row in template["tasks"]}
    repeat = counts(brief)
    widths = {"levels": total_levels(brief), "passes": repeat["passes"]}
    instances: dict[str, list[str]] = {}
    for row in rows:
        total = repeat[row["repeat"]] if "repeat" in row else 0
        # ids are sized for the whole game, so a trial's level-01 is the full game's level-01
        width = max(2, len(str(widths[row["repeat"]]))) if "repeat" in row else 2
        instances[row["id"]] = ([f"{row['id']}-{n:0{width}d}" for n in range(1, total + 1)]
                                if total else [row["id"]])
    tasks = []
    for row in rows:
        for index, task_id in enumerate(instances[row["id"]]):
            number = task_id.rsplit("-", 1)[1] if "repeat" in row else ""
            depends: list[str] = []
            for dep in row.get("depends", []):
                if dep in instances:
                    depends += instances[dep]
                elif dep in every:
                    continue  # this brief does not need that task
                elif dep in PHASES:
                    depends += [t for r in rows if r["phase"] == dep for t in instances[r["id"]]]
                else:
                    raise InputError(f"template task {row['id']}: unknown dependency {dep!r}")
            if row.get("chain") and index:
                depends.append(instances[row["id"]][index - 1])
            tasks.append(make_task(row, task_id, number, depends, brief))
    joins = joins_of(brief, template, joined)
    tasks = plan_join.join(tasks, joins, PHASES) if joins else tasks
    if mode_of(brief) == "phased":
        tasks = add_stops(tasks, template.get("stops", []))
    return {"format": PLAN_FORMAT, "game": brief["game"], "scope": brief["scope"],
            "effort": effort_of(brief),
            "mode": mode_of(brief), "reach": reach_of(brief),
            "deliverable": deliverable_of(brief),
            "delivery": DELIVERIES[polish_of(brief)],
            "technology": technologies(brief),
            "levels_total": total_levels(brief), "content_root": content_root(brief),
            "budget": budget_of(brief), "guidance": brief.get("guidance") or "auto",
            "checks": "enforced", "soul": bool(brief.get("soul")), "created": now(),
            "max_attempts": ATTEMPTS[budget_of(brief)], "joined": bool(joins),
            "judges": "one" if brief["scope"] in template.get("joins", {}).get("scopes", [])
            else "all",
            "search_budget": plan_join.search_budget(brief["scope"]),
            "phases": [p for p in PHASES if any(r["phase"] == p for r in rows)],
            "tasks": tasks, "log": []}
