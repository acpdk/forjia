"""The run was finished as planned: its tasks, the fun gate and the promised content."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from delivery_files import RUN_PLAN, SKILLS, InputError, sibling

FUN_GATE = ".forjia/fun-gate.json"
BRIEF = ".forjia/brief.json"
FINISHED = ("done", "skipped", "handoff")  # as plan_schedule.py
RUNNING = ("doing", "review")


def ancestors(tasks: dict[str, dict], ids: list[str]) -> set[str]:
    found, left = set(), list(ids)
    while left:
        for tid in tasks.get(left.pop(), {}).get("depends") or []:
            if tid not in found:
                found.add(tid)
                left.append(tid)
    return found


def owed_tasks(tasks: dict[str, dict]) -> list[dict]:
    """The tasks that must be finished now. A running build waits only for what comes before it;
    otherwise all but the gate's own task, what follows it and what the person does."""
    building = [i for i, t in tasks.items() if t.get("status") in RUNNING
                and any(str(p).startswith("build/") for p in t.get("owns") or [])]
    if building:
        before = ancestors(tasks, building)
        return [t for i, t in tasks.items() if i in before]
    gates = {i for i, t in tasks.items() if t.get("gate") == "delivery"}
    return [t for i, t in tasks.items() if not t.get("human") and i not in gates
            and not gates & ancestors(tasks, [i])]


def plan_problems(root: Path, _runs: list[Path]) -> tuple[list[str], list[str], dict]:
    path = root / RUN_PLAN
    if not path.is_file():
        return ([f"{RUN_PLAN} is missing and {BRIEF} asks for a run: the game was built without "
                 "its plan (game-orchestrator)"] if (root / BRIEF).is_file() else []), [], {}
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
        tasks = {t["id"]: t for t in plan["tasks"]}
        owed = owed_tasks(tasks)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [f"{RUN_PLAN}: cannot read: {exc!r}"], [], {}
    undone = [t["id"] for t in owed if t.get("status") not in FINISHED]
    problems = [f"{len(undone)} of {len(owed)} tasks are not done: {', '.join(undone[:12])}"
                f"{'...' if len(undone) > 12 else ''}"] if undone else []
    needed, spared = sibling("game-orchestrator", "plan_cuts").cuts(
        list(tasks.values()), sibling("audio-to-engine", "check_audio_map").left_out(root))
    owed_ids = {t["id"] for t in owed}
    problems += [f"{t['id']} was skipped and the game is not finished without it: do it, or add "
                 "a smaller version that replaces it" for t in needed if t["id"] in owed_ids]
    warnings = [f"skipped, so nobody made or checked it: {t['id']} "
                f"({(t.get('notes') or ['no reason given'])[-1]})"
                for t in spared if t["id"] in owed_ids]
    if plan.get("checks") != "enforced":
        return problems, [*warnings, "the plan is older than the task checks: nothing proves "
                          "its tasks"], {}
    unjudged = [t["id"] for t in owed if t.get("status") == "done"
                and t.get("role") != "orchestrator" and not judged(t)]
    if unjudged:
        problems.append(f"marked done with no verdict that accepts them: {', '.join(unjudged)}")
    forged, unproven = sibling("game-orchestrator", "judge_proof").problems(
        root, plan, list(tasks.values()))
    return problems + forged, warnings + unproven, {
        "tasks": len(owed), "skipped": [t["id"] for t in owed if t.get("status") == "skipped"]}


def judged(task: dict) -> bool:
    verdicts = task.get("verdicts")
    return isinstance(verdicts, dict) and bool(verdicts) and all(
        isinstance(v, dict) and v.get("verdict") == "accept" for v in verdicts.values())


def fun_problems(root: Path, _runs: list[Path]) -> tuple[list[str], list[str], dict]:
    """The fun gate passed, by the same check as the `fun` stage of `forjia flow`."""
    if not (root / FUN_GATE).is_file():
        return [f"{FUN_GATE} is missing: nobody judged whether the core loop is fun "
                "(find-the-fun)"], [], {}
    script = SKILLS / "find-the-fun" / "scripts" / "check_fun_gate.py"
    if not script.is_file():
        raise InputError(f"the delivery gate needs the find-the-fun skill installed: {script} is "
                         "missing")
    done = subprocess.run([sys.executable, str(script), str(root / FUN_GATE), "--require-passed",
                           "--json"], capture_output=True, text=True, encoding="utf-8")
    try:
        out = json.loads(done.stdout)
    except ValueError:
        return [f"check_fun_gate.py broke on {FUN_GATE}: {done.stderr.strip()[-200:]}"], [], {}
    if done.returncode == 0:
        return [], [], {}
    return [f"{FUN_GATE}: {p}" for p in (out.get("data") or {}).get("problems")
            or [out.get("summary")]], [], {}


def completion_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    completion = sibling("game-completion", "check_completion")
    try:
        return completion.play_problems(root, runs), [], completion.asked(root)
    except completion.InputError as exc:
        return [str(exc)], [], {}


def deliverable(root: Path) -> str:
    completion = sibling("game-completion", "check_completion")
    try:
        return completion.asked(root)["deliverable"]
    except completion.InputError:
        return "full-game"  # an unreadable request is checked as the strictest
