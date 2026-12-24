#!/usr/bin/env python3
"""Plan and track a game run: brief in, finished game out, no stops in between (one shot) or a
few key questions at the end of each phase (phased).

Subcommands (each prints one JSON object with --json):
  check-brief BRIEF            check .forjia/brief.json (format: references/brief-format.md)
  init --brief B --out PLAN    expand assets/plan-template.json for the brief into a plan
  check PLAN                   ids, roles, phases, dependencies, ownership and statuses
  next PLAN [--max N]          ready tasks to start now: owned paths never overlap, at most N
                               workers building at once, longest remaining chain first
  set PLAN ID STATUS [--note] [--root DIR]
                               move a task: todo, doing, review, done, failed, skipped, handoff;
                               an essential task (music, sound, art, integration...) is skipped
                               only after a smaller version replaces it (add --replaces); a task
                               with "gate": "delivery" (final-review) reaches done only when
                               release-checklist's delivery_gate.py passes on the project; a
                               task that writes code reaches review only when its files pass
                               game-code-quality's size check (code_gate.py); review and done
                               also need the proof task_gate.py asks for
  add PLAN --task JSON         add a task the run discovered (a split, a fix, an extra pass)
  extend PLAN --brief B        grow a trial (one level or a few) into the full game: add the
                               missing levels and passes, reopen what must replay; nothing
                               finished is rebuilt
  polish PLAN --brief B [--effort E]
                               a polish round on a delivered game: add improvement passes and
                               the full QA, reopen the reviews and builds; repeatable
  models PLAN [--host H]       model tier and effort of each role for the run's token budget
                               (Models table of references/roles.md), with the host's models
  order PLAN ID [--host H | --tier T]
                               the task written for its worker: open, standard or closed steps
                               by the tier it runs on (run_models.py); unknown tier: standard
  verify PLAN ID [--root DIR]  what still keeps the task out of review (task_gate.py)
  verdict PLAN ID --by JUDGE [--file F]
                               record a judge's JSON answer (stdin by default); every judge the
                               task needs must accept before `set ID done`
  status PLAN [--progress MD]  counts per phase, milestone reached, and the progress file
  report PLAN --brief B [--decisions D] --out MD [--root DIR]
                               the final report for the person, with the delivery gate's verdict

--root is the project folder (default: the folder that holds the plan's .forjia/).
Exit codes: 0 ok, 1 problems (or, for report, the plan is not finished or the delivery gate
fails: no feature-qa coverage all green, no music heard, or no CREDITS), 2 bad input.
Python 3.10+, standard library only. Every write is atomic, so an interrupted run resumes from
the last saved state.
"""

from __future__ import annotations

import argparse
import datetime
import functools
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

import code_gate
import engine_skills
import game_tech
import task_gate
import work_order
from engine_skills import content_root, owned_paths
from plan_schedule import FINISHED, InputError, bad_owned, batch, critical_path, cycle, ready, waits
from run_models import (
    BUDGETS,
    GUIDES,
    HOST_COLUMNS,
    MAX_ATTEMPTS,
    TIER_GUIDE,
    guide_of,
    role_models,
)

# Windows consoles default to a legacy code page; plans and notes may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "plan-template.json"
MAX_BYTES = 5_000_000  # a plan for a large game is a few hundred kilobytes
PHASES = ("setup", "design", "prototype", "fun-gate", "production", "systems", "polish",
          "release")
# Milestone reached when every task of the phase and of the phases before it is finished. Alpha is
# playable from start to end (scope-and-milestones), which `integration` proves in systems.
PHASE_MILESTONE = {"design": "concept", "fun-gate": "prototype", "production": "vertical-slice",
                   "systems": "alpha", "polish": "beta", "release": "release"}
# "orchestrator": a phase stop the orchestrator handles itself (it asks the person), no worker.
ROLES = ("designer", "programmer", "artist", "audio", "ui", "qa", "reviewer", "guardian",
         "orchestrator")
STATUSES = ("todo", "doing", "review", "done", "failed", "skipped", "handoff")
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
SCOPES = ("jam", "indie", "aa", "aaa")
# oneshot: no stops after the kickoff; phased: a stop with a few key cards after some phases.
MODES = ("oneshot", "phased")
# full: every level; one-level and few-levels: a finished trial, extended later with `extend`.
REACHES = ("full", "one-level", "few-levels")
TRIAL_LEVELS = {"one-level": 1, "few-levels": 3}  # few: enough to show the progression
# What the person asked for (game-completion). The small ones owe what they show, not a game.
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
SMALL = ("tech-demo", "prototype")
WHOLE = ("full-game", "demo")  # template tasks with no `when.deliverable` are for these
# later: the first delivery is complete and playable, with no improvement passes; a polish round
# follows when the person asks (`polish`). now: the passes run before the first delivery.
POLISH = ("later", "now")
DELIVERIES = {"later": "playable", "now": "polished"}  # what the delivery gate asks for
ROUND_EFFORT = "quick"  # passes of a polish round when the person did not choose: short, repeatable
PASS_RE = re.compile(r"^polish-(\d+)$")
LEVEL_RE = re.compile(r"^level-\d+$")
ROUTES_LINE = ("a route in docs/qa/cases/ for each case docs/qa/coverage.md marked later, written "
               "before the cases are played")
EXTEND_REOPEN = ("environment-art",)  # built for the trial's levels, redone for the new ones
# How much of the story is told in scenes: none, a short intro and ending, or every key moment.
CINEMATICS = ("none", "short", "full")
SOUND_PARTS = ("music", "sfx")
CONTENT = ("levels", "narrative", "cinematics", "voice", "combat", "enemies", "economy",
           "multiplayer", *SOUND_PARTS, "languages", "publish")
# What the person decides. `settled` says where each answer came from, so a doubt is asked at
# kickoff and never filled in by the agent.
SETTLED = ("deliverable", "scope", "dims", "genre", "style_family", "platform",
           "lowest_hardware", *CONTENT)
SETTLED_SMALL = ("deliverable", "dims", "platform", "lowest_hardware")  # a tech demo or a prototype
SOURCES = ("said", "implied", "asked", "delegated")
SOUND_TASKS = {"music": {"music"}, "sfx": {"sfx"}, "audio-system": set(SOUND_PARTS),
               "audio-mix": set(SOUND_PARTS)}  # a task goes when all its parts are left out
SOUL_KEYS = ("seed", "core_emotion", "odd_rule")
DIMS = ("2d", "2.5d", "3d")
EFFORTS = ("quick", "arcade", "overdrive", "insane", "ultra")
ENGINES = ("godot", "unity", "unreal", "o3de", "cryengine", "threejs", "other")
# Improvement passes per effort, from the game-loop skill's effort table; ultra has no cap there,
# so the plan starts with 32 and the run adds passes while the reviewer still finds real gains.
PASSES = {"quick": 3, "arcade": 8, "overdrive": 16, "insane": 32, "ultra": 32}
DEFAULT_LEVELS = {"jam": 1, "indie": 5, "aa": 12, "aaa": 30}  # common practice
DEFAULT_EFFORT = {"jam": "arcade", "indie": "overdrive", "aa": "insane", "aaa": "ultra"}
VISUAL_TARGETS = ("aaa",)  # the brief's visual_target; absent means no target beyond the style
ATTEMPTS = {"max": 4, "balanced": 3, "min": 2}  # common practice: fewer rounds spend less
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ---------------------------------------------------------------- files


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than {MAX_BYTES // 1_000_000} MB; not a {what}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"cannot read {path} as UTF-8 JSON: {exc}") from exc


def write_atomic(path: Path, text: str) -> None:
    """Write through a temporary file and rename, so a crash never leaves half a plan."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        mask = os.umask(0)
        os.umask(mask)
        os.chmod(temp, 0o666 & ~mask)  # mkstemp makes 0600; keep the user's usual permissions
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def save_plan(path: Path, plan: dict) -> None:
    write_atomic(path, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")


def now() -> str:
    utc = datetime.timezone.utc  # noqa: UP017 - skill scripts support Python 3.10
    return datetime.datetime.now(utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


# ---------------------------------------------------------------- brief


def real_date(value) -> bool:
    if not (isinstance(value, str) and DATE_RE.match(value)):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def effort_of(brief: dict) -> str:
    return brief.get("effort") or DEFAULT_EFFORT[brief["scope"]]


def budget_of(brief: dict) -> str:
    return brief.get("budget") or "balanced"


def mode_of(brief: dict) -> str:
    return brief.get("mode") or "oneshot"


def reach_of(brief: dict) -> str:
    return brief.get("reach") or "full"


def polish_of(brief: dict) -> str:
    return brief.get("polish") or "later"


def delivery_of(plan: dict) -> str:
    """playable or polished. A plan from before this field always ran its passes."""
    return plan.get("delivery") or "polished"


def deliverable_of(brief: dict) -> str:
    return brief.get("deliverable") or "full-game"


def deliverable_problems(brief: dict) -> list[str]:
    """What was asked is decided at kickoff from the person's words, never assumed later."""
    kind = brief.get("deliverable")
    if kind not in DELIVERABLES:
        return [f"'deliverable' must say what the person asked for: {', '.join(DELIVERABLES)}; "
                f"got {kind!r}"]
    found = []
    if kind != "full-game" and text(brief.get("deliverable_asked")) is None:
        found.append(f"'deliverable_asked' must quote the person's words that ask for a {kind}; "
                     "without them build the full game")
    if kind in SMALL and reach_of(brief) != "full":
        found.append(f"'reach' {brief['reach']} is a trial of a whole game: a {kind} uses full")
    return found


def settled_problems(brief: dict) -> list[str]:
    """Each choice that is the person's has a source in their words: they said it, their words
    imply it, they answered a card, or they told the agent to decide."""
    small = brief.get("deliverable") in SMALL
    settled = brief.get("settled")
    if not isinstance(settled, dict):
        return ["'settled' must say where each choice came from (said, implied, asked or "
                "delegated, with the person's words); ask the person about every open one"]
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    found = []
    for key in SETTLED_SMALL if small else SETTLED:
        entry = settled.get(key)
        if not isinstance(entry, dict):
            found.append(f"'settled.{key}' is missing: nothing the person said settles it, so "
                         "ask them; never choose it for them")
            continue
        if entry.get("from") not in SOURCES:
            found.append(f"'settled.{key}.from' must be one of {', '.join(SOURCES)}; got "
                         f"{entry.get('from')!r}")
        if text(entry.get("words")) is None:
            found.append(f"'settled.{key}.words' must quote the person's words that settle it")
        if key in CONTENT and key not in content:
            found.append(f"'content.{key}' must hold the settled answer")
        if key in SOUND_PARTS and content.get(key) is False \
                and entry.get("from") not in ("said", "asked"):
            found.append(f"'content.{key}' false needs the person to say so or answer a card: "
                         "leaving it out is never implied or delegated")
    platform = brief.get("platform") if isinstance(brief.get("platform"), dict) else {}
    profiles = platform.get("profiles") if isinstance(platform.get("profiles"), list) else []
    found += [f"'platform.profiles[{i}].lowest_hardware' must name the weakest machine the game "
              "has to run well on" for i, p in enumerate(profiles)
              if isinstance(p, dict) and text(p.get("lowest_hardware")) is None]
    return found


def brief_problems(brief) -> list[str]:
    if not isinstance(brief, dict):
        return ["the brief must be a JSON object"]
    found = deliverable_problems(brief) + settled_problems(brief)
    small = brief.get("deliverable") in SMALL
    for key in ("game", "pitch", "player_experience", "core_loop"):
        if key == "core_loop" and brief.get("deliverable") == "tech-demo":
            continue
        if text(brief.get(key)) is None:
            found.append(f"'{key}' must be a non-empty string")
    if text(brief.get("game")) and not ID_RE.match(brief["game"]):
        found.append("'game' must be lowercase words joined by hyphens, as in game.yaml")
    if "effort" in brief and brief["effort"] not in EFFORTS:
        found.append(f"'effort' must be one of {', '.join(EFFORTS)}; got {brief['effort']!r}")
    for key, allowed in (("mode", MODES), ("reach", REACHES), ("budget", BUDGETS),
                         ("polish", POLISH), ("guidance", ("auto", *GUIDES))):
        if key in brief and brief[key] not in allowed:
            found.append(f"'{key}' must be one of {', '.join(allowed)}; got {brief[key]!r}")
    trial = TRIAL_LEVELS.get(brief.get("reach"))
    if trial and brief.get("scope") in SCOPES and isinstance(brief.get("content", {}), dict):
        levels = brief.get("content", {}).get("levels")
        whole = levels if isinstance(levels, int) else DEFAULT_LEVELS[brief["scope"]]
        if whole <= trial:
            found.append(f"'reach' {brief['reach']} builds {trial} level(s) but the game has "
                         f"{whole}: use reach full")
    for key, allowed in (("scope", SCOPES), ("dims", DIMS), ("engine", ENGINES)):
        if brief.get(key) not in allowed:
            found.append(f"'{key}' must be one of {', '.join(allowed)}; got {brief.get(key)!r}")
    targets = brief.get("targets")
    if not isinstance(targets, list) or not targets or not all(text(t) for t in targets):
        found.append("'targets' must list at least one platform")
    content = brief.get("content", {})
    if not isinstance(content, dict):
        found.append("'content' must be an object")
    else:
        levels = content.get("levels")
        if levels is not None and (isinstance(levels, bool) or not isinstance(levels, int)
                                   or not 1 <= levels <= 500):
            found.append("'content.levels' must be a whole number from 1 to 500")
        for flag in ("narrative", "voice", "combat", "economy", "enemies", "music", "sfx",
                     "publish"):
            if flag in content and not isinstance(content[flag], bool):
                found.append(f"'content.{flag}' must be true or false")
        if content.get("cinematics", "none") not in CINEMATICS:
            found.append(f"'content.cinematics' must be one of {', '.join(CINEMATICS)}")
        if content.get("multiplayer", "none") not in ("none", "local", "online"):
            found.append("'content.multiplayer' must be none, local or online")
        languages = content.get("languages", ["en"])
        if not isinstance(languages, list) or not languages or \
                not all(text(x) for x in languages):
            found.append("'content.languages' must list at least one language code")
    found += visual_target_problems(brief) + game_tech.problems(brief)
    found += platform_problems(brief.get("platform"), targets)
    if not small or "style_family" in brief:
        found += sibling_script("art-style-profiles", "style_profile").family_problems(
            brief.get("style_family"), brief.get("dims"))
    if not small or "soul" in brief:
        found += soul_problems(brief.get("soul"))
    found += acceptance_problems(brief.get("acceptance"))
    allowed = brief.get("allowed", {})
    if not isinstance(allowed, dict) or not all(isinstance(v, bool) for v in allowed.values()):
        found.append("'allowed' must map actions (install_tools, paid_tools, network) to "
                     "true or false")
    if not real_date(brief.get("date")):
        found.append("'date' must be the kickoff date, YYYY-MM-DD")
    return found


def visual_target_problems(brief: dict) -> list[str]:
    """The AAA target describes realistic 3D frames (art-style-profiles' aaa-target.md)."""
    if "visual_target" not in brief:
        return []
    if brief["visual_target"] not in VISUAL_TARGETS:
        return [f"'visual_target' must be one of {', '.join(VISUAL_TARGETS)}; got "
                f"{brief['visual_target']!r}"]
    if brief.get("dims") != "3d" or brief.get("style_family") != "realistic":
        return ["'visual_target' aaa needs dims 3d and style_family realistic: the target is "
                "a realistic 3D frame"]
    return []


@functools.lru_cache
def sibling_script(skill: str, name: str):
    """Load a check script from a skill installed next to this one."""
    script = Path(__file__).resolve().parents[2] / skill / "scripts" / f"{name}.py"
    if not script.is_file():
        raise InputError(f"the orchestrator needs the {skill} skill installed next to this "
                         f"one: its scripts/{name}.py is missing")
    spec = importlib.util.spec_from_file_location(name, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GATES = ("delivery", "code")


def project_root(plan_path: Path, root: str | None) -> Path:
    """The game project: --root, else the folder that holds the plan's .forjia/."""
    if root:
        return Path(root).resolve()
    folder = plan_path.resolve().parent
    return folder.parent if folder.name == ".forjia" else folder


def delivery_gate(root: Path) -> dict:
    """release-checklist's delivery gate: feature-qa coverage all green, music the bot heard,
    and CREDITS. No pass file an agent wrote counts."""
    module = sibling_script("release-checklist", "delivery_gate")
    try:
        return module.gate(root)
    except module.InputError as exc:
        return {"ok": False, "problems": [str(exc)], "warnings": [], "checks": {}}


def platform_problems(platform, targets) -> list[str]:
    """Devices, screens and orientation from the kickoff, checked by platform-profile's script."""
    return sibling_script("platform-profile", "check_platform").profile_problems(
        platform, targets if isinstance(targets, list) else [])


def devices(brief: dict) -> set[str]:
    platform = brief.get("platform")
    profiles = platform.get("profiles") if isinstance(platform, dict) else None
    return {p["device"] for p in profiles or [] if isinstance(p, dict)
            and isinstance(p.get("device"), str)}


def soul_problems(soul) -> list[str]:
    """The soul comes from the person at kickoff; without it the run builds a generic game."""
    if not isinstance(soul, dict):
        return ["'soul' must hold the kickoff's seed, core_emotion and odd_rule (game-soul)"]
    found = [f"'soul.{key}' must be a non-empty string" for key in SOUL_KEYS
             if text(soul.get(key)) is None]
    for key in ("personal_details", "banned"):
        if key in soul and (not isinstance(soul[key], list)
                            or not all(text(x) for x in soul[key])):
            found.append(f"'soul.{key}' must be a list of non-empty strings")
    if soul.get("seed_source", "person") not in ("person", "agent"):
        found.append("'soul.seed_source' must be person or agent")
    return found


def acceptance_problems(items) -> list[str]:
    if not isinstance(items, list) or not items:
        return ["'acceptance' must list at least one measurable criterion"]
    found, seen = [], set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            found.append(f"acceptance[{index}] must be an object")
            continue
        cid = text(item.get("id"))
        if cid is None or cid in seen:
            found.append(f"acceptance[{index}]: needs a unique 'id'")
        seen.add(cid)
        for key in ("criterion", "check"):
            if text(item.get(key)) is None:
                found.append(f"acceptance[{index}]: '{key}' must say "
                             + ("what must be true" if key == "criterion" else
                                "the command or artifact that proves it"))
    return found


# ---------------------------------------------------------------- init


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


def genres(brief: dict) -> list[str]:
    return sibling_script("game-completion", "check_completion").genres_of(
        brief.get("genre") or "")


def technologies(brief: dict) -> list[str]:
    return game_tech.technologies(brief, genres(brief))


def total_levels(brief: dict) -> int:
    """Levels of the whole game, designed in every reach."""
    return brief.get("content", {}).get("levels") or DEFAULT_LEVELS[brief["scope"]]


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


def build_plan(brief: dict, template: dict) -> dict:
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
    if mode_of(brief) == "phased":
        tasks = add_stops(tasks, template.get("stops", []))
    return {"game": brief["game"], "scope": brief["scope"], "effort": effort_of(brief),
            "mode": mode_of(brief), "reach": reach_of(brief),
            "deliverable": deliverable_of(brief),
            "delivery": DELIVERIES[polish_of(brief)],
            "technology": technologies(brief),
            "levels_total": total_levels(brief), "content_root": content_root(brief),
            "budget": budget_of(brief), "guidance": brief.get("guidance") or "auto",
            "checks": "enforced", "soul": bool(brief.get("soul")), "created": now(),
            "max_attempts": ATTEMPTS[budget_of(brief)],
            "phases": [p for p in PHASES if any(r["phase"] == p for r in rows)],
            "tasks": tasks, "log": []}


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
    full = build_plan(dict(brief, reach="full", mode=plan.get("mode", "oneshot")), template)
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
    if contract and "completion-contract" in by_id and "integration" in by_id:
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
        if task["id"] in EXTEND_REOPEN and task["status"] in ("done", "handoff"):
            task["depends"] += [t["id"] for t in added if t["phase"] == task["phase"]
                                and t["id"] not in task["depends"] and LEVEL_RE.match(t["id"])]
    reopened = reopen_after(plan, reopen, "reopened: the trial grows into the full game",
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
    full = {t["id"]: t for t in build_plan(now_brief, template)["tasks"]}
    by_id = {t["id"]: t for t in plan["tasks"]}
    # the first round adds what the playable delivery left out; later rounds find it there
    added = [t for t in full.values() if t["id"] not in by_id and not PASS_RE.match(t["id"])
             and t["phase"] in ("polish", "release")]
    for task in added:
        task["depends"] = [d for d in task["depends"] if not PASS_RE.match(d)]
    plan["tasks"] += added
    ids = {t["id"] for t in plan["tasks"]}
    new_passes = add_passes(plan, now_brief, template, effort, ids)
    fresh = {t["id"] for t in added + new_passes}
    for task in plan["tasks"]:
        whole = full.get(task["id"])
        if whole is None or task["id"] in fresh or PASS_RE.match(task["id"]):
            continue
        if whole["phase"] in ("polish", "release"):
            task["accept"] = whole["accept"]  # the checks of a polished delivery
            task["depends"] += [d for d in whole["depends"]
                                if d in ids and d not in task["depends"]]
    plan["tasks"] += new_passes
    # the limits and combinations get their routes in feature-qa, not in a rebuilt test plan
    qa = next((t for t in plan["tasks"] if t["id"] == "feature-qa"), None)
    if qa is not None and ROUTES_LINE not in qa["accept"]:
        qa["accept"].insert(0, ROUTES_LINE)
    reopened = reopen_after(plan, set(fresh), "reopened: polish round", "added: polish round")
    plan["delivery"] = "polished"
    plan["effort"] = effort
    problems, _ = plan_problems(plan)
    if problems:
        raise InputError("the polish round broke the plan: " + "; ".join(problems[:5]))
    return {"added": sorted(fresh), "reopened": reopened}


# ---------------------------------------------------------------- check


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


# ---------------------------------------------------------------- next, set, add


def left_out(root: Path, tid: str) -> bool:
    """The task makes only music or sound the person asked, in their words, not to have."""
    parts = SOUND_TASKS.get(tid)
    return parts is not None and \
        parts <= sibling_script("audio-to-engine", "check_audio_map").left_out(root)


def set_status(plan: dict, tid: str, status: str, note: str | None,
               unwanted: bool = False) -> dict:
    task = next((t for t in plan["tasks"] if t["id"] == tid), None)
    if task is None:
        raise InputError(f"no task {tid!r} in the plan")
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
    if status == "skipped" and task.get("essential") and not unwanted and \
            not any(t.get("replaces") == tid for t in plan["tasks"]):
        raise InputError(f"task {tid} is essential (the game is not finished without it): "
                         f"never cut it; add a smaller version with `add --replaces {tid}` "
                         "first, then skip it")
    if status == "doing" and task_gate.enforced(plan) and (why := waits(plan, task)):
        raise InputError(f"task {tid} cannot start yet: " + "; ".join(why))
    if status == "done" and current == "review" and not text(note):
        raise InputError(f"task {tid}: 'done' needs --note naming the evidence that passed")
    if current == "failed" and status == "todo":
        task["attempts"] = 0  # a replanned task gets its full review rounds again
    if current == "review" and status == "todo":
        task["attempts"] += 1
        if task["attempts"] >= plan.get("max_attempts", MAX_ATTEMPTS):
            status = "failed"
            note = (note or "") + f" (failed after {task['attempts']} review rounds; replan it)"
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
    targets = list(feeds or [])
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


# ---------------------------------------------------------------- status and report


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
    waiting, blocked = ready(plan)
    done_phases = [p for p in PHASES if phases[p]["total"]
                   and all(t["status"] in FINISHED for t in plan["tasks"] if t["phase"] == p)]
    return {"game": plan.get("game"), "current_phase": current, "milestone_reached": milestone,
            "finished_phases": done_phases,
            "finished": finished, "total": total, "complete": finished == total,
            "ready": [t["id"] for t in waiting], "blocked_by_failed": blocked,
            "failed": [t["id"] for t in plan["tasks"] if t["status"] == "failed"],
            "running": [t["id"] for t in plan["tasks"] if t["status"] in ("doing", "review")],
            "critical_path": critical_path(plan), "phases": phases}


def progress_markdown(plan: dict, data: dict) -> str:
    lines = [f"# Progress: {plan.get('game')}", "",
             f"- Updated: {now()}",
             f"- Phase: {data['current_phase'] or 'finished'}",
             f"- Tasks finished: {data['finished']} of {data['total']}",
             f"- Milestone reached: {data['milestone_reached'] or 'none yet'}",
             f"- Running: {', '.join(data['running']) or 'none'}",
             f"- Ready next: {', '.join(data['ready'][:8]) or 'none'}",
             f"- Critical path ({len(data['critical_path'])} tasks): "
             f"{' -> '.join(data['critical_path'][:12]) or 'none'}",
             f"- Failed, to replan: {', '.join(data['failed']) or 'none'}", "",
             "## Resume", "",
             "Run `orchestrate.py status .forjia/plan.json`, set every `doing` task back to "
             "`todo` (its worker stopped with the session), send every `review` task to a fresh "
             "reviewer again (never set it to `todo`, which would count a review round), then "
             "continue the loop in game-orchestrator. Never ask the person anything to resume"
             + (" except the cards of a phase stop that is not done yet." if
                plan.get("mode") == "phased" else "."),
             "",
             "## Last events", ""]
    for event in plan.get("log", [])[-10:]:
        lines.append(f"- {event['at']} {event['task']}: {event['from']} -> {event['to']}"
                     + (f" ({event['note']})" if event.get("note") else ""))
    return "\n".join(lines) + "\n"


def token_lines(tokens: list) -> list[str]:
    """The Tokens section: weighted spend per phase from .forjia/tokens.jsonl (forjia tokens)."""
    if not tokens:
        return []
    by_phase: dict[str, float] = {}
    for row in tokens:
        cost = (row.get("input", 0) + row.get("output", 0) + row.get("cache_write", 0)
                + 0.1 * row.get("cache_read", 0))
        by_phase[row.get("phase") or "unknown"] = by_phase.get(row.get("phase") or "unknown",
                                                               0) + cost
    estimated = sum(1 for r in tokens if r.get("estimated"))
    lines = ["", "## Tokens", "",
             f"About {sum(by_phase.values()):,.0f} weighted tokens (cache reads count a tenth). "
             "`forjia tokens report` compares each phase with the budget's allowance."
             + (f" {estimated} entries were estimated from text size." if estimated else ""), ""]
    lines += [f"- {phase}: {cost:,.0f}" for phase, cost in by_phase.items()]
    return lines


def gate_markdown(verdict: dict) -> str:
    if verdict["ok"]:
        lines = ["", "## Delivery gate", "",
                 ("Passed: every feature-qa case this delivery asks for is proven by a bot run "
                  "(docs/qa/coverage.md), "
                  + ("" if verdict["checks"].get("music", {}).get("left_out") else
                     "the bot heard the music play, ")
                  + "it played from the title to the ending, and "
                  "CREDITS lists every author.") if "feature_qa" in verdict["checks"] else
                 ("Passed: everything it promised to show worked in a bot run, and CREDITS "
                  "lists every author.")]
    else:
        lines = ["", "## Delivery gate: blocked", "",
                 "The game is not finished and must not be shipped until these are fixed:", ""]
        lines += [f"- {p}" for p in verdict["problems"]]
    lines += [f"- Warning: {w}" for w in verdict.get("warnings", [])]
    later = verdict["checks"].get("feature_qa", {}).get("later", [])
    if later:
        lines += ["", "## Left for a polish round", "",
                  "The game is complete and playable. These finer cases (mechanics at their "
                  "limits, combinations, rapid input) are not proven yet. Say \"polish it\" and a "
                  "short round of improvements covers them:", ""]
        lines += [f"- {case}" for case in later]
    return "\n" + "\n".join(lines) + "\n"


def settled_lines(brief: dict) -> list[str]:
    """What the game includes and the person's words behind each choice."""
    settled = brief.get("settled") if isinstance(brief.get("settled"), dict) else {}
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    why = {"said": "you said", "implied": "from your words", "asked": "you answered",
           "delegated": "you left it to me"}
    lines = []
    for key in CONTENT:
        entry = settled.get(key)
        if isinstance(entry, dict) and key in content:
            value = content[key]
            shown = {True: "yes", False: "no"}[value] if isinstance(value, bool) else \
                ", ".join(map(str, value)) if isinstance(value, list) else str(value)
            lines.append(f"- {key}: {shown} ({why.get(entry.get('from'), 'unknown')}: "
                         f"\"{entry.get('words')}\")")
    return ["", "## What the game includes", "", *lines] if lines else []


def report_markdown(plan: dict, brief: dict, decisions: list, tokens: list | None = None) -> str:
    data = summary(plan)
    tasks = plan["tasks"]
    style = "phased" if plan.get("mode") == "phased" else "one-shot"
    lines = [f"# {brief.get('game')}: {style} report", "", brief.get("pitch", ""), "",
             f"Scope {brief.get('scope')}, effort {plan.get('effort')}, token budget "
             f"{plan.get('budget', 'balanced')}, engine "
             f"{brief.get('engine')}. {data['finished']} of {data['total']} tasks finished.", ""]
    kind = deliverable_of(brief)
    if kind != "full-game":
        lines += [f"This is a {kind}, as you asked: \"{brief.get('deliverable_asked')}\". "
                  "Say \"make it the full game\" to go further.", ""]
    if plan.get("reach", "full") != "full":
        built = sum(1 for t in tasks if t["phase"] == "production"
                    and re.match(r"^level-\d+$", t["id"]))
        lines += [f"This is a trial: {built} of {plan.get('levels_total')} levels, finished "
                  "with art, music and polish. The whole game is already designed. Say "
                  "\"extend to the full game\" and the run adds the other levels from that "
                  "design without redoing anything.", ""]
    soul = brief.get("soul") if isinstance(brief.get("soul"), dict) else {}
    if soul or kind not in SMALL:
        lines += ["## The soul of the game", "",
                  f"- Seed: {soul.get('seed', '')}",
                  f"- Core emotion: {soul.get('core_emotion', '')}",
                  f"- Odd rule: {soul.get('odd_rule', '')}"]
    if soul.get("seed_source") == "agent":
        lines.append("- You did not give a seed, so I wrote one from your pitch. Tell me one "
                     "true thing of yours and the game can be rebuilt around it.")
    if kind not in SMALL:
        lines += ["- Clichés kept on purpose: see the Allowed on purpose section of "
                  "docs/style-bible.md."]
    if kind in SMALL:
        pass  # its art was never scored against a style target
    elif brief.get("visual_target") == "aaa":
        lines += ["", "## The AAA look", "",
                  "You asked for a AAA look. Every art, lighting and post task aimed at it, and "
                  "each level was scored against it: the percent reached, the three widest gaps "
                  "and what would close each are in the AAA target section of "
                  "docs/final-review.md. The target is the goal, not a promise; the gap is "
                  "reported as measured."]
    elif brief.get("style_family"):
        lines += ["", "## The style target", "",
                  f"Every art task aimed at the best of the {brief['style_family']} style, and "
                  "each level was scored against its target: the percent reached, the three "
                  "widest gaps and what would close each are in the style target section of "
                  "docs/final-review.md. Put screenshots of the look you want in "
                  "docs/style-references/ and the next round scores against them."]
    lines += settled_lines(brief)
    lines += ["", "## Acceptance criteria", ""]
    for item in brief.get("acceptance", []):
        lines.append(f"- **{item.get('id')}** {item.get('criterion')} Evidence: "
                     f"{item.get('evidence', 'see docs/final-review.md')}")
    auto = [d for d in decisions if isinstance(d, dict) and d.get("auto") is True]
    lines += ["", "## Decisions taken without asking", "",
              f"{len(auto)} decision(s) were taken during the run. Say any of "
              "them in your own words to change it.", ""]
    for entry in auto:
        lines.append(f"- {entry.get('question')} **{entry.get('choice')}** "
                     f"({entry.get('skill')})"
                     + (f". Why: {entry['reason']}" if entry.get("reason") else ""))
    handoffs = [t for t in tasks if t["status"] == "handoff"]
    stops = [t for t in tasks if t.get("role") == "orchestrator"]
    if stops:
        lines += ["", "## Your answers at each phase", ""]
        for stop in stops:
            answers = [n for n in stop["notes"] if not n.startswith("reopened:")]
            lines.append(f"- {stop['title']}: "
                         + (answers[-1] if answers and stop["status"] == "done"
                            else "not asked yet"))
    lines += ["", "## Steps that are yours", ""]
    lines += [f"- {t['title']}: {t['notes'][-1] if t['notes'] else ''}" for t in handoffs] \
        or ["- None."]
    skipped = [t for t in tasks if t["status"] == "skipped"]
    lines += ["", "## Skipped or cut", ""]
    replaced = {t["replaces"]: t["id"] for t in tasks if t.get("replaces")}
    lines += [f"- {t['id']}: {t['notes'][-1] if t['notes'] else ''}"
              + (f" (replaced by {replaced[t['id']]})" if t["id"] in replaced else "")
              for t in skipped] or ["- Nothing."]
    lines += token_lines(tokens or [])
    lines += ["", "## Limits to know", "",
              ("- It was tried by bot playthroughs, not by people." if kind == "tech-demo" else
               "- The fun gate was passed by bot playthroughs and a reviewer agent, not by "
               "people. Watch two or three people play before spending money on the game "
               "(find-the-fun, people mode)."),
              ""]
    return "\n".join(lines)


# ---------------------------------------------------------------- command line


def emit(args, ok: bool, summary_text: str, data: dict, warnings: list[str] | None = None,
         next_step: str | None = None) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary_text, "data": data,
                          "warnings": warnings or [], "next": next_step},
                         indent=2, ensure_ascii=False))
    else:
        print(summary_text)
        for line in data.get("problems", []):
            print(f"  problem: {line}")
        for line in warnings or []:
            print(f"  warning: {line}")
        if next_step:
            print(f"  next: {next_step}")
    return 0 if ok else 1


def load_plan(path: Path) -> dict:
    plan = read_json(path, "plan")
    problems, _ = plan_problems(plan)
    if problems:
        raise InputError(f"{path} is not a valid plan: " + "; ".join(problems[:5]))
    return plan


def worker_command(args, plan: dict, plan_path: Path) -> int:
    """order, verify and verdict: the commands around one worker and its judges."""
    task = next((t for t in plan["tasks"] if t["id"] == args.id), None)
    if task is None:
        raise InputError(f"no task {args.id!r} in the plan")
    if args.command == "order":
        guide, why = guide_of(plan, task, args.host, args.tier)
        order = work_order.order(task, guide, why, args.plan)
        return emit(args, True, order.rstrip(), {"guide": guide, "why": why, "order": order})
    root = project_root(plan_path, args.root)
    if args.command == "verify":
        _, found, warnings = task_gate.review_problems(plan, task, root)
        found += code_gate.code_problems(task, root)
        return emit(args, not found, f"{task['id']} is ready for review." if not found else
                    f"{len(found)} problem(s) before review.", {"problems": found}, warnings)
    raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
    verdicts = task_gate.record_verdict(plan, task, args.by, raw)
    save_plan(plan_path, plan)
    left = task_gate.missing_judges(plan, task)
    fix = any(v["verdict"] == "fix" for v in verdicts.values())
    step = ("wait for: " + ", ".join(left)) if left else \
        f"set {task['id']} " + ("todo" if fix else "done")
    return emit(args, True, f"{args.by}: {verdicts[args.by]['verdict']}. Next: {step}.",
                {"verdicts": verdicts, "missing": left}, next_step=step)


def run(args) -> int:
    if args.command == "check-brief":
        brief = read_json(Path(args.brief), "brief")
        found = brief_problems(brief)
        said = f"{len(found)} brief problem(s)." if found else "Brief passes."
        return emit(args, not found, said, {"problems": found},
                    None if found else game_tech.warnings(brief, genres(brief))
                    + game_tech.idea_warnings(brief, Path(args.brief)))
    if args.command == "init":
        brief = read_json(Path(args.brief), "brief")
        found = brief_problems(brief)
        if found:
            return emit(args, False, "The brief has problems; fix them first.",
                        {"problems": found}, next_step="orchestrate.py check-brief")
        out = Path(args.out)
        if out.exists() and not args.force:
            raise InputError(f"{out} exists; a plan in progress is resumed, never replaced "
                             "(use --force only to start over)")
        plan = build_plan(brief, read_json(TEMPLATE, "template"))
        problems, warnings = plan_problems(plan)
        if problems:
            return emit(args, False, "The template produced a broken plan.",
                        {"problems": problems})
        if not args.dry_run:
            save_plan(out, plan)
        where = " (dry run, nothing written)." if args.dry_run else f" written to {out}."
        return emit(args, True, f"Plan with {len(plan['tasks'])} tasks across "
                    f"{len(plan['phases'])} phases{where}",
                    {"tasks": len(plan["tasks"]), "counts": counts(brief),
                     "dry_run": args.dry_run}, warnings + game_tech.warnings(brief, genres(brief)))
    plan_path = Path(args.plan)
    if args.command == "check":
        raw = read_json(plan_path, "plan")
        problems, warnings = plan_problems(raw)
        path = [] if problems else critical_path(raw)
        return emit(args, not problems, (f"Plan passes; its critical path is {len(path)} tasks."
                                         if not problems else
                                         f"{len(problems)} plan problem(s)."),
                    {"problems": problems, "critical_path": path}, warnings)
    plan = load_plan(plan_path)
    if args.command == "models":
        data = role_models(plan, args.host)
        lines = [f"{role}: {v.get('model', v['tier'])} {v['effort']}"
                 for role, v in data["roles"].items()]
        last = data["last_round"]
        return emit(args, True, f"Token budget {data['budget']}: " + "; ".join(lines) +
                    f". Last review round: {last.get('model', last['tier'])} {last['effort']}; "
                    f"{data['max_attempts']} rounds.", data)
    if args.command == "extend":
        brief = read_json(Path(args.brief), "brief")
        found = brief_problems(brief)
        if found:
            return emit(args, False, "The brief has problems; fix them first.",
                        {"problems": found})
        result = extend_plan(plan, brief, read_json(TEMPLATE, "template"))
        if not args.dry_run:
            save_plan(plan_path, plan)
        return emit(args, True, f"Extended to the full game: {len(result['added'])} task(s) "
                    f"added, {len(result['reopened'])} reopened"
                    + (" (dry run, nothing written)." if args.dry_run else "."),
                    dict(result, dry_run=args.dry_run))
    if args.command == "polish":
        brief = read_json(Path(args.brief), "brief")
        found = brief_problems(brief)
        if found:
            return emit(args, False, "The brief has problems; fix them first.",
                        {"problems": found})
        result = polish_plan(plan, brief, read_json(TEMPLATE, "template"), args.effort)
        if not args.dry_run:
            save_plan(plan_path, plan)
        return emit(args, True, f"Polish round of {PASSES[args.effort]} passes: "
                    f"{len(result['added'])} task(s) added, {len(result['reopened'])} reopened"
                    + (" (dry run, nothing written)." if args.dry_run else "."),
                    dict(result, dry_run=args.dry_run))
    if args.command == "next":
        chosen = batch(plan, args.max)
        data = summary(plan)
        if chosen and chosen[0].get("role") == "orchestrator":
            return emit(args, True, f"Phase stop {chosen[0]['id']}: ask the person its cards, "
                        "then set it done with the answers.",
                        {"batch": chosen, "running": data["running"],
                         "blocked_by_failed": data["blocked_by_failed"], "complete": False})
        return emit(args, True, f"{len(chosen)} task(s) ready to start together."
                    if chosen else ("Plan complete." if data["complete"] else
                                    "Nothing new to start: wait for running tasks or replan "
                                    "failed ones."),
                    {"batch": chosen, "running": data["running"],
                     "blocked_by_failed": data["blocked_by_failed"], "complete": data["complete"]},
                    next_step=work_order.dispatch(chosen))
    if args.command == "set":
        target = next((t for t in plan["tasks"] if t["id"] == args.id), {})
        gated = target if target.get("gate") == "delivery" else None
        root = project_root(plan_path, args.root)
        checked = task_gate.enforced(plan) and target.get("role") != "orchestrator"
        moves = (target.get("status"), args.status)
        report, notices = {}, []
        if checked and moves == ("doing", "review"):
            report, found, notices = task_gate.review_problems(plan, target, root)
            if found:
                return emit(args, False, f"{args.id} stays doing: it has not proved its work.",
                            {"problems": found}, notices, next_step="Send the list to the same "
                            "worker, or do it yourself without subagents.")
            args.note = args.note or task_gate.causes(report)
        if checked and moves == ("review", "done"):
            found, notices = task_gate.done_problems(plan, target, root)
            if found:
                return emit(args, False, f"{args.id} stays in review: it is not accepted.",
                            {"problems": found}, notices, next_step="Record the missing "
                            "verdicts; for a failed check, set it todo with the problem as "
                            "--note.")
            args.note = args.note or task_gate.evidence_note(target)
        if checked and moves == ("review", "todo"):
            args.note = "\n".join(n for n in (args.note, task_gate.fixes(target)) if n)
        if moves == ("doing", "review"):
            if code_gate.cause_missing(target, args.note):
                raise InputError(f"task {args.id}: a review sent it back, so 'review' needs --note "
                                 "with the root cause of each fix (gamedev-method, fix the class)")
            found = code_gate.code_problems(target, root)
            if found:
                return emit(args, False, f"{args.id} stays doing: its code fails the size check.",
                            {"problems": found}, next_step="Send the list to the same worker: "
                            "split each file or function by responsibility. A file another task "
                            "owns becomes a fix task (add --feeds " + args.id + ").")
        if gated and args.status == "done":
            verdict = delivery_gate(root)
            if not verdict["ok"]:
                return emit(args, False, f"{args.id} stays {gated['status']}: the delivery gate "
                            "fails, so the game is not finished.",
                            {"problems": verdict["problems"], "gate": verdict},
                            verdict["warnings"], next_step="Turn each problem into a fix task "
                            "(add --feeds " + args.id + "), then set it done again.")
        unwanted = args.status == "skipped" and \
            left_out(root, args.id)
        task = set_status(plan, args.id, args.status, args.note, unwanted)
        data = {"task": task}
        if checked and moves == ("doing", "review"):
            task.pop("verdicts", None)  # a verdict counts for one round
            data["decisions_recorded"] = task_gate.record_decisions(root, report)
            data["requests"] = report.get("requests", [])
            data["requests_given"] = task_gate.assign_requests(plan, task, report, notices)
        save_plan(plan_path, plan)
        if checked and args.status == "doing":
            task_gate.drop_report(root, args.id)
        return emit(args, True, f"{task['id']} is now {task['status']}.", data, notices,
                    next_step="replan" if task["status"] == "failed" else
                    work_order.dispatch([task]) if task["status"] == "doing" else None)
    if args.command in ("order", "verify", "verdict"):
        return worker_command(args, plan, plan_path)
    if args.command == "add":
        task = add_task(plan, args.task, args.replaces, args.feeds)
        save_plan(plan_path, plan)
        return emit(args, True, f"Added {task['id']}.", {"task": task})
    if args.command == "status":
        data = summary(plan)
        if args.progress:
            write_atomic(Path(args.progress), progress_markdown(plan, data))
        return emit(args, True, f"{data['finished']} of {data['total']} tasks finished; "
                    f"phase {data['current_phase'] or 'none left'}.", data)
    # report
    brief = read_json(Path(args.brief), "brief")
    decisions = read_json(Path(args.decisions), "decision log") \
        if args.decisions and Path(args.decisions).exists() else []
    if not isinstance(decisions, list):
        raise InputError("the decision log must be a JSON list")
    data = summary(plan)
    token_log = Path(args.plan).parent / "tokens.jsonl"
    tokens = []
    if token_log.is_file():
        for line in token_log.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                tokens.append(row)
    verdict = delivery_gate(project_root(plan_path, args.root))
    write_atomic(Path(args.out), report_markdown(plan, brief, decisions, tokens)
                 + gate_markdown(verdict))
    unfinished = [t["id"] for t in plan["tasks"] if t["status"] not in FINISHED]
    data["unfinished"] = unfinished
    data["delivery_gate"] = {"ok": verdict["ok"], "problems": verdict["problems"]}
    ok = not unfinished and verdict["ok"]
    if ok:
        text_out = f"Report written to {args.out}."
    elif unfinished:
        text_out = f"Report written, but {len(unfinished)} task(s) are not finished."
    else:
        text_out = ("Report written, but the delivery gate fails: the game may not be "
                    "delivered.")
    return emit(args, ok, text_out, data, verdict["warnings"])


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    main.add_argument("--json", action="store_true", help="print one JSON object")
    sub = main.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("check-brief")
    brief.add_argument("brief")
    init = sub.add_parser("init")
    init.add_argument("--brief", required=True)
    init.add_argument("--out", required=True)
    init.add_argument("--force", action="store_true", help="replace an existing plan")
    init.add_argument("--dry-run", action="store_true", help="build and check, write nothing")
    for name in ("check", "next", "set", "add", "extend", "polish", "models", "order",
                 "verify", "verdict", "status", "report"):
        cmd = sub.add_parser(name)
        cmd.add_argument("plan")
        if name == "next":
            cmd.add_argument("--max", type=int, default=4,
                             help="workers building at once; tasks in review do not count "
                                  "(default 4)")
        elif name == "set":
            cmd.add_argument("id")
            cmd.add_argument("status", choices=STATUSES)
            cmd.add_argument("--note")
            cmd.add_argument("--root", help="project folder for the gates")
        elif name == "add":
            cmd.add_argument("--task", required=True, help="the task as a JSON object")
            cmd.add_argument("--replaces", metavar="ID",
                             help="every task that waits for ID also waits for the new task "
                                  "(a split or simplified version of a failed task)")
            cmd.add_argument("--feeds", metavar="ID", action="append",
                             help="this task also waits for the new task (repeatable)")
        elif name == "extend":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--dry-run", action="store_true", help="extend and check, write "
                             "nothing")
        elif name == "polish":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--effort", choices=EFFORTS, default=ROUND_EFFORT,
                             help="improvement passes of this round (default %(default)s)")
            cmd.add_argument("--dry-run", action="store_true", help="plan and check, write "
                             "nothing")
        elif name == "status":
            cmd.add_argument("--progress", help="also write this progress file")
        elif name == "models":
            cmd.add_argument("--host", choices=sorted(HOST_COLUMNS),
                             help="also name the host's model for each tier")
        elif name in ("order", "verify", "verdict"):
            cmd.add_argument("id")
            if name == "order":
                cmd.add_argument("--host", choices=sorted(HOST_COLUMNS),
                                 help="the agent that runs the worker with the Models table")
                cmd.add_argument("--tier", choices=list(TIER_GUIDE),
                                 help="the tier the worker really runs on, when you chose it")
                continue
            cmd.add_argument("--root", help="project folder for the gates")
            if name == "verdict":
                cmd.add_argument("--by", required=True, choices=task_gate.JUDGES)
                cmd.add_argument("--file", default="-", help="the judge's JSON (default: stdin)")
        elif name == "report":
            cmd.add_argument("--brief", required=True)
            cmd.add_argument("--decisions", default=".forjia/decisions.json")
            cmd.add_argument("--out", required=True)
            cmd.add_argument("--root", help="project folder for the gates")
    for cmd in sub.choices.values():
        cmd.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                         help="print one JSON object")
    return main


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if getattr(args, "max", 1) < 1:
        args.max = 1
    try:
        return run(args)
    except (InputError, AttributeError, LookupError, RecursionError, TypeError) as exc:
        said = exc if isinstance(exc, InputError) else f"bad input: {type(exc).__name__}: {exc}"
        if args.json:
            print(json.dumps({"ok": False, "summary": str(said), "data": {}, "warnings": [],
                              "next": None}, ensure_ascii=False))
        else:
            print(f"error: {said}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
