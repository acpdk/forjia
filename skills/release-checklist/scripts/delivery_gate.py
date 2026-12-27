#!/usr/bin/env python3
"""The delivery gate: a game is not finished, packaged or QA-approved while any of these fails.

1. Feature QA (feature-qa): docs/qa/test-plan.json matches docs/mechanics.json and
   docs/menu-flow.json, every case is proven again by its own bot run
   (qa_cases.py check, rerun here), and docs/qa/coverage.md was written by
   `qa_cases.py check --report` with every case of the plan `pass` (a flow case `n/a` with its
   reason). Goals the agent wrote for itself (its own check script, its own route, a
   `.forjia/qa.json` that says "passed") are not evidence: only the test plan generated from
   the design files counts. The first delivery (`delivery: playable` in .forjia/plan.json, or
   no plan) may leave the limits, combinations and rapid-input cases `later`; a polished one
   (a polish round, or a plan with no `delivery`) needs every case.
2. Music in every state, heard: docs/audio-map.json passes check_audio_map.py plan (a title,
   play and ending state, music on title and play states) and covers every title, main menu,
   pause, game over and results screen of docs/menu-flow.json with music (pause may give a
   reasoned silence instead); the bot logs show each state's cue playing (check_audio_map.py
   play --only music, rerun here); and the sound the bridge measured at the game's real output
   stayed audible for at least 8 s in a row in one bot run, and for at least half of the time
   the bot spent on each music state, measured over at least 3 s of it. Short effects (beeps
   per event), a running AudioContext with nothing playing, and music only during play fail.
   When the person asked, in quoted words, for no music (check_audio_map.py `left_out`), only
   the plan is checked: every state is silent on purpose, and a warning says so.
3. Depth in play: docs/core-loop.json passes fun_review.py loop (a progression, variations and
   choices with ids) and the bot logs prove it (fun_review.py depth, rerun here): every
   progression step reached, every variation seen, every choice taken two ways, the loop
   repeated with two kinds of success. A first screen that looks impressive with nothing
   behind it fails.
4. Completion (game-completion): docs/completion.json covers what the person asked for and the
   bot proved it (check_completion.py play, rerun here): one run from the title through the
   opening, middle and climax to an ending and the screen after it, every ending, the lose
   screen and every piece of the genre met. A good loop with no end fails.
5. The known errors of game history (design-lessons): docs/design-review.json answers every one
   that can happen in this game (lessons.py review, rerun here), and the full bot runs meet the
   play rules that can be measured: first action, first success, quiet stretches, repeated
   successes, time to retry, difficulty spikes (fun_review.py play, rerun here). An error the
   person keeps on purpose is accepted in the review and does not block.
6. The fun gate passed: .forjia/fun-gate.json passes check_fun_gate.py --require-passed.
7. The plan is done: every task of .forjia/plan.json is finished and each judged by its judges,
   except this gate's own task, what comes after it and what is the person's. A brief with no
   plan fails. While a build task runs, only the tasks it waits for count. A skipped task is not
   a finished one: an essential task, the fun gate or a level blocks unless another task replaced
   it or the person asked not to have it, and every other cut is a warning. A verdict that is not
   what the judge answered blocks, and one nobody can prove (an agent program that does not show
   ForjIA the answers of its subagents) is a warning.
8. Credits: a CREDITS file (CREDITS, CREDITS.md or CREDITS.txt) at the project root with text,
   not only a heading; with --build, also a CREDITS file inside the build folder or zip.
9. The code of the whole project passes game-code-quality's check_code_size.py, with or without a
   plan: a game built outside the plan had no other check of its code.

A tech demo or a prototype (the brief's `deliverable`) owes only 4, 7, 8 and 9: every item it
promised to show worked in a bot run, its plan done (which reviews what it shows and sounds
like), the credits and its code. A prototype owes 6 too.

Usage:
  delivery_gate.py [--root DIR] [--runs DIR ...] [--build DIR] [--json]
--runs defaults to ROOT/.forjia/bot-runs. Exit codes: 0 pass, 1 the game may not be delivered,
2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import traceback
import zipfile
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

SKILLS = Path(__file__).resolve().parents[2]
PLAN = "docs/qa/test-plan.json"
MECHANICS = "docs/mechanics.json"
MENUS = "docs/menu-flow.json"
COVERAGE = "docs/qa/coverage.md"
AUDIO_MAP = "docs/audio-map.json"
CORE_LOOP = "docs/core-loop.json"
SIGNATURE = "docs/signature-rule.json"
RULE_OFF = ".forjia/rule-off"
GAME_FILE = "game.yaml"
RUN_PLAN = ".forjia/plan.json"
FUN_GATE = ".forjia/fun-gate.json"
SMALL = ("tech-demo", "prototype")  # as check_completion.py; a prototype owes the fun gate
BRIEF = ".forjia/brief.json"
REVIEW = "docs/design-review.json"
LEVEL_REVIEW = "docs/design-review-levels.json"
FINISHED = ("done", "skipped", "handoff")  # as plan_schedule.py
RUNNING = ("doing", "review")
SCOPE = re.compile(r"^\s*scope\s*:\s*['\"]?(jam|indie|aa|aaa)['\"]?\s*(#.*)?$", re.MULTILINE)
RUNS = ".forjia/bot-runs"
CREDITS_NAMES = ("credits", "credits.md", "credits.txt")
# Pass files an agent may write for itself; the gate never reads them as evidence.
SELF_MADE = (".forjia/qa.json", ".forjia/qa-result.json", "qa.json")
COVERAGE_MARK = "Written by `qa_cases.py check --report`"
PROVEN = ("pass", "n/a")
# Engines whose bot bridge does not measure the audio output yet (docs/debt.md D40): their
# music is proved by the game's own audio events only, with a warning.
UNMEASURED_ENGINES = {"unreal"}
# Menu screens that need music: a map state must cover each one (by its id, its `screens`
# list, or kind title for the title screen). True: a reasoned silence is allowed instead.
SCREEN_MUSIC = {"title": False, "main_menu": False, "game_over": False, "results": False,
                "pause": True}
MIN_HEARD_SHARE = 0.5  # music must sound for half of a state's time on screen; common practice
LEVELS = "docs/levels/progression.json"
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")


class InputError(Exception):
    pass


def sibling(skill: str, name: str):
    """Load a check script from a skill installed next to this one."""
    script = SKILLS / skill / "scripts" / f"{name}.py"
    if not script.is_file():
        raise InputError(f"the delivery gate needs the {skill} skill installed next to "
                         f"release-checklist: {script} is missing")
    spec = importlib.util.spec_from_file_location(f"gate_{name}", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class InFolder:
    """Run a check from the project root: test plans name their routes relative to it."""

    def __init__(self, folder: Path):
        self.folder, self.before = folder, None

    def __enter__(self):
        self.before = Path.cwd()
        os.chdir(self.folder)

    def __exit__(self, *_):
        os.chdir(self.before)


# ------------------------------------------------------------------ feature QA


def coverage_rows(path: Path) -> dict[str, str] | None:
    """Case id -> status from a coverage report, or None when qa_cases.py did not write it."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if COVERAGE_MARK not in text:
        return None
    rows = {}
    for line in text.splitlines():
        match = ROW.match(line.strip())
        if not match or match.group(1) in ("Case", "---") or set(match.group(1)) <= {"-"}:
            continue
        rows[match.group(1)] = match.group(3)
    return rows


def delivery_of(root: Path) -> str:
    """What this delivery owes: playable for a first delivery, polished after a polish round."""
    path = root / RUN_PLAN
    if not path.is_file():
        return "playable"
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return "polished"  # an unreadable plan is checked as the strictest
    return "playable" if isinstance(plan, dict) and plan.get("delivery") == "playable" \
        else "polished"


def qa_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    qa = sibling("feature-qa", "qa_cases")
    problems, warnings = [], []
    for name in SELF_MADE:
        if (root / name).is_file():
            warnings.append(f"{name} is ignored: a pass file the agent wrote is not evidence; "
                            "only feature-qa's test plan and its bot runs count")
    missing = [p for p in (PLAN, MECHANICS, MENUS) if not (root / p).is_file()]
    if missing:
        return [f"{p} is missing: feature-qa builds the test plan from the mechanics sheet and "
                "the menu flow, then proves every case with a bot run" for p in missing], \
            warnings, {}
    with InFolder(root):
        try:
            plan = qa.read_json(Path(PLAN), "Test plan")
            _, diff = qa.build_plan(Path(MECHANICS), Path(MENUS), plan)
        except qa.InputError as exc:
            return [str(exc)], warnings, {}
        problems += [f"{PLAN}: case {c} is missing: the plan is older than the design files; "
                     "rerun qa_cases.py plan" for c in diff["added"]]
        problems += [f"{PLAN}: case {c} has no source in the design files: a case the agent "
                     "made up does not count" for c in diff["removed"]]
        kinds = {c.get("kind") for c in plan.get("cases", []) if isinstance(c, dict)}
        if "mechanic" not in kinds:
            problems.append(f"{PLAN} has no mechanic case: {MECHANICS} lists no mechanic")
        if "screen" not in kinds:
            problems.append(f"{PLAN} has no menu screen case: {MENUS} lists no screen")
        try:
            rows, failing, _ = qa.check_plan(plan, qa.find_runs([str(r) for r in runs]), None,
                                             delivery_of(root))
        except qa.InputError as exc:
            return [*problems, str(exc)], warnings, {}
    problems += [f"feature-qa case {line}" for line in failing]
    fresh = {r["id"]: r["status"] for r in rows}
    report = root / COVERAGE
    if not report.is_file():
        problems.append(f"{COVERAGE} is missing: run qa_cases.py check {PLAN} --runs <runs> "
                        f"--report {COVERAGE}")
    else:
        written = coverage_rows(report)
        if written is None:
            problems.append(f"{COVERAGE} was not written by qa_cases.py check --report")
        else:
            for cid in sorted(set(fresh) - set(written)):
                problems.append(f"{COVERAGE} leaves out case {cid} (an --only run, or older "
                                "than the plan): write it again without --only")
            for cid in sorted(set(written) - set(fresh)):
                problems.append(f"{COVERAGE} lists case {cid}, which is not in the test plan")
            for cid, status in sorted(written.items()):
                if cid in fresh and status not in PROVEN and \
                        not status == fresh[cid] == "later":
                    problems.append(f"{COVERAGE}: case {cid} is {status}")
                elif cid in fresh and status != fresh[cid]:
                    problems.append(f"{COVERAGE} says {cid} is {status}, but its bot runs say "
                                    f"{fresh[cid]}: write the report again")
    passed = sum(s in PROVEN for s in fresh.values())
    later = sorted(cid for cid, status in fresh.items() if status == "later")
    if later:
        warnings.append(f"{len(later)} finer case(s) wait for the polish round")
    return problems, warnings, {"cases": len(fresh), "proven": passed, "later": later}


# ------------------------------------------------------------------ music


def results(runs: list[Path]) -> list[dict]:
    found = []
    for base in runs:
        files = [base] if base.is_file() else sorted(base.rglob("result.json"))
        for file in files:
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                found.append({**data, "_file": str(file)})
    return found


def covers(state: dict, screen: str, kind: str) -> bool:
    shown = state.get("screens") if isinstance(state.get("screens"), list) else []
    return state["state"] == screen or screen in shown or \
        (kind == "title" and state.get("kind") == "title")


def screen_problems(data: dict, root: Path) -> list[str]:
    """Every menu screen that needs music has a map state with music."""
    path = root / MENUS
    if not path.is_file():
        return []
    try:
        flow = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return [f"{MENUS}: cannot read: {exc}"]
    screens = flow.get("screens") if isinstance(flow, dict) else None
    problems = []
    for screen in screens if isinstance(screens, list) else []:
        if not isinstance(screen, dict) or screen.get("kind") not in SCREEN_MUSIC:
            continue
        sid, kind = str(screen.get("id")), screen["kind"]
        found = [s for s in data["states"] if covers(s, sid, kind)]
        if not found:
            problems.append(f"the {kind} screen {sid} has no state in {AUDIO_MAP}: give it its "
                            "music (or name it in a state's 'screens' list)")
        elif not any(s.get("music") for s in found) and \
                not (SCREEN_MUSIC[kind] and any(s.get("silence") for s in found)):
            problems.append(f"the {kind} screen {sid} has no music in {AUDIO_MAP}")
    return problems


def heard_problems(data: dict, measured: list[dict], audio) -> list[str]:
    """Each music state sounded for at least half of the time the bot spent on it."""
    problems = []
    for state in data["states"]:
        if not state.get("music"):
            continue
        names = {state["state"], *(state.get("screens") or [])}
        seen = heard = 0.0
        for run in measured:
            for name, row in (run["audio_out"].get("states") or {}).items():
                if name in names or (state.get("kind") == "title" and name == "title"):
                    seen += float(row.get("seen_s") or 0)
                    heard += float(row.get("audible_s") or 0)
        if seen < audio.START_WITHIN_S:
            problems.append(f"state {state['state']} was on screen for {seen:.1f} s in the "
                            f"measured bot runs: hold the bot on it for at least "
                            f"{audio.START_WITHIN_S:.0f} s (a hold or wait step, in a route with "
                            '"sound": true) so its music is heard')
        elif heard < MIN_HEARD_SHARE * seen:
            problems.append(f"state {state['state']}: the bridge heard sound for {heard:.1f} of "
                            f"{seen:.1f} s on screen: its music {state['music']} does not play")
    return problems


def music_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    audio = sibling("audio-to-engine", "check_audio_map")
    problems, warnings = [], []
    path = root / AUDIO_MAP
    if not path.is_file():
        return [f"{AUDIO_MAP} is missing: the audio direction names the music of every game "
                "state (audio-to-engine)"], warnings, {}
    try:
        data = audio.load_map(path)
    except audio.InputError as exc:
        return [str(exc)], warnings, {}
    without = audio.left_out(root)
    if "music" not in without and not any(s.get("music") for s in data["states"]):
        problems.append(f"{AUDIO_MAP} gives no state a music track: the game has no music")
    try:
        levels = audio.level_ids(root / LEVELS) if (root / LEVELS).is_file() else []
        problems += [f"{AUDIO_MAP}: {p}" for p in audio.later_problems(data, root)]
    except audio.InputError as exc:
        levels, problems = [], [*problems, str(exc)]
    problems += [f"{AUDIO_MAP}: {p}" for p in audio.plan_problems(data, None, levels, without)]
    if "music" in without:
        return problems, ["the game has no music because the person asked for none"], \
            {"left_out": sorted(without)}
    problems += screen_problems(data, root)
    existing = [r for r in runs if r.exists()]
    try:
        logs, fast = audio.read_logs(existing) if existing else ({}, set())
    except audio.InputError as exc:
        logs, problems = {}, [*problems, f"bot logs: {exc}"]
    if not logs:
        problems.append("no bot logs (.jsonl) in the runs: play the whole game with the bot")
    else:
        problems += [f"music cues: {p}" for p in audio.play_problems(data, logs, "music", fast)]
    played = results(existing)
    measured = [r for r in played if isinstance(r.get("audio_out"), dict)
                and r["audio_out"].get("measured") is True]
    longest = max((float(r["audio_out"].get("longest_s") or 0) for r in measured), default=0.0)
    need = audio.MIN_MUSIC_S
    engines = {str(r.get("engine")) for r in played if r.get("engine")}
    if measured and longest < need:
        problems.append(f"the bridge heard sound for at most {longest:.1f} s in a row in any "
                        f"bot run (music needs {need:.0f} s): short effects or a silent "
                        "AudioContext are not a music track")
    elif not measured and engines and engines <= UNMEASURED_ENGINES:
        warnings.append(f"the {', '.join(sorted(engines))} bridge does not measure the sound "
                        "output yet: music is proved by the game's own audio events only")
    elif not measured:
        problems.append("no bot run measured the sound the game really plays: replay the full "
                        "game with `forjia play run` (its bridge measures the audio output of the "
                        'route whose level is "game" and of any route with "sound": true)')
    if measured:
        problems += heard_problems(data, measured, audio)
    return problems, warnings, {"measured_runs": len(measured), "longest_audible_s": longest}


# ------------------------------------------------------------------ depth


def game_scope(root: Path) -> str:
    """The scope in game.yaml (a plain `scope:` line), else indie."""
    path = root / GAME_FILE
    if path.is_file():
        found = SCOPE.search(path.read_text(encoding="utf-8", errors="replace"))
        if found:
            return found.group(1)
    return "indie"


def depth_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    fun = sibling("fun-review", "fun_review")
    path = root / CORE_LOOP
    if not path.is_file():
        return [f"{CORE_LOOP} is missing: fun-review's core-loop card plans the loop, its "
                "progression, variations and choices before any code"], [], {}
    try:
        card = fun.read_json(path, "core-loop card")
        if not isinstance(card, dict):
            raise fun.InputError(f"{CORE_LOOP}: must be a JSON object")
        problems = [f"{CORE_LOOP}: {p}" for p in
                    fun.check_loop(card, game_scope(root), fun.lesson_ids(fun.CATALOGUE))]
    except fun.InputError as exc:
        return [str(exc)], [], {}
    existing = [str(r) for r in runs if r.exists()]
    try:
        logs = fun.read_events(existing) if existing else {}
    except fun.InputError as exc:
        return [*problems, f"bot logs: {exc}"], [], {}
    if not logs:
        return [*problems, "no bot logs: play the whole game with the bot"], [], {}
    found, data = fun.depth_problems(card, logs)
    return problems + found, [], data


def rule_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    """The game's own rule happens in play. A game begun before the file existed has none."""
    path = root / SIGNATURE
    if not path.is_file():
        return [], [f"{SIGNATURE} is missing: nothing shows that the game's own rule is played"], {}
    signature = sibling("signature-rule", "signature")
    levels = root / "docs/levels/progression.json"
    try:
        data = signature.read_json(path, "the signature rule")
        if signature.plain_genre(data):
            return [], [], {}
        logs = signature.read_runs([str(r) for r in runs if r.exists()] or [str(root / RUNS)])
        off = root / RULE_OFF
        found, facts = signature.play(
            data, logs, signature.read_runs([str(off)]) if off.is_dir() else None,
            progression=signature.read_json(levels, "the progression") if levels.is_file()
            else None)
    except signature.InputError as exc:
        return [str(exc)], [], {}
    missing = [] if off.is_dir() else [f"{RULE_OFF} is missing: play the level routes with the "
                                       "rule switched off (signature-rule, step 7)"]
    return found + missing, [], facts


# ------------------------------------------------------------------ known errors


def error_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    lessons = sibling("design-lessons", "lessons")
    if not (root / REVIEW).is_file():
        return [f"{REVIEW} is missing: it answers the known errors of this kind of game "
                "(design-lessons, lessons.py review)"], [], {}
    try:
        catalogue = lessons.valid_lessons(lessons.DEFAULT_CATALOGUE)
        card = lessons.read_json(root / CORE_LOOP, "card") if (root / CORE_LOOP).is_file() else {}
        problems, warnings, data = lessons.review(
            catalogue, lessons.read_json(root / REVIEW, "Design review"), card)
        accepted = set(data["accepted"])
        if (root / LEVEL_REVIEW).is_file():
            levels = lessons.read_json(root / LEVEL_REVIEW, "Level review")
            accepted |= set(lessons.review(catalogue, levels)[2]["accepted"])
    except lessons.InputError as exc:
        return [str(exc)], [], {}
    problems = [f"{REVIEW}: {p}" for p in problems]
    broken, noted = played_errors(runs, accepted)
    return problems + broken, warnings + noted, {"answered": len(data["owed"])}


def played_errors(runs: list[Path], accepted: set[str]) -> tuple[list[str], list[str]]:
    """The play rules the whole-game runs break; an accepted error only warns."""
    fun = sibling("fun-review", "fun_review")
    logs = sorted({str(log) for r in results([r for r in runs if r.exists()])
                   if r.get("level") == "game" for log in Path(r["_file"]).parent.glob("*.jsonl")})
    if not logs:
        return ["no bot run of the whole game (a route whose level is \"game\"): the errors a "
                "bot can measure are not measured"], []
    try:
        _, _, data, _ = fun.play(argparse.Namespace(logs=logs, out=None))
    except fun.InputError as exc:
        return [f"bot logs: {exc}"], []
    kept = {rule["id"] for rule in fun.RULES if accepted & set(rule["lessons"])}
    broken, noted = [], []
    for problem in data["problems"]:
        (noted if problem.split(":")[0] in kept else broken).append(f"in play: {problem}")
    return broken, noted


# ------------------------------------------------------------------ the plan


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


# ------------------------------------------------------------------ the fun gate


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


# ------------------------------------------------------------------ completion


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


# ------------------------------------------------------------------ credits


def credits_file(folder: Path, deep: bool = False) -> Path | None:
    files = folder.rglob("*") if deep else folder.iterdir()
    for path in sorted(files):
        if path.is_file() and path.name.lower() in CREDITS_NAMES:
            return path
    return None


def credit_problems(root: Path, build: Path | None) -> tuple[list[str], list[str], dict]:
    problems = []
    found = credits_file(root)
    if found is None:
        problems.append("no CREDITS file at the project root: list every author, tool, font, "
                        "sound and music track with its licence (CREDITS.md)")
    else:
        lines = [ln.strip() for ln in found.read_text(encoding="utf-8", errors="replace")
                 .splitlines()]
        if not any(ln and not ln.startswith("#") for ln in lines):
            problems.append(f"{found.name} has no credits, only a heading or nothing")
    shipped = None
    if build is not None:
        if build.is_file() and zipfile.is_zipfile(build):
            with zipfile.ZipFile(build) as archive:
                names = [n for n in archive.namelist()
                         if n.rstrip("/").rsplit("/", 1)[-1].lower() in CREDITS_NAMES]
            shipped = f"{build}!{names[0]}" if names else None
        elif build.is_dir():
            shipped = credits_file(build, deep=True)
        else:
            raise InputError(f"build folder or zip not found: {build}")
        if shipped is None:
            problems.append(f"the build {build} has no CREDITS file: copy it into the build "
                            "(itch.io and store zips too)")
    return problems, [], {"file": str(found) if found else None,
                          "in_build": str(shipped) if shipped else None}


# ------------------------------------------------------------------ code


def maintainable_problems(root: Path, build: Path | None) -> tuple[list[str], list[str], dict]:
    code = sibling("game-orchestrator", "code_gate")
    whole_project = {"skills": [code.CODE_SKILL], "owns": []}
    problems = code.code_problems(whole_project, root)
    if build is not None and build.is_relative_to(root) and build != root:  # an engine wrote it
        shipped = f"{build.relative_to(root).as_posix()}/"
        problems = [p for p in problems if not p.startswith(shipped)]
    return problems, [], {}


# ------------------------------------------------------------------ main


def gate(root: Path, runs: list[Path] | None = None, build: Path | None = None) -> dict:
    """Every check; `ok` is true only when all of them pass."""
    if not root.is_dir():
        raise InputError(f"project folder not found: {root}")
    runs = runs or [root / RUNS]
    asked = deliverable(root)
    whole = (("feature_qa", qa_problems), ("music", music_problems), ("depth", depth_problems),
             ("signature_rule", rule_problems), ("known_errors", error_problems))
    found = [(name, check(root, runs)) for name, check in whole] if asked not in SMALL else []
    found += [("fun_gate", fun_problems(root, runs))] if asked != "tech-demo" else []
    found += [("completion", completion_problems(root, runs)), ("plan", plan_problems(root, runs)),
              ("credits", credit_problems(root, build)),
              ("code", maintainable_problems(root, build))]
    checks = {}
    for name, (problems, warnings, data) in found:
        checks[name] = {"ok": not problems, "problems": problems, "warnings": warnings, **data}
    problems = [f"{name}: {p}" for name, c in checks.items() for p in c["problems"]]
    warnings = [f"{name}: {w}" for name, c in checks.items() for w in c["warnings"]]
    return {"ok": not problems, "checks": checks, "problems": problems, "warnings": warnings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project folder (holds docs/ and .forjia/)")
    parser.add_argument("--runs", nargs="*", help=f"bot-run folders (default ROOT/{RUNS})")
    parser.add_argument("--build", help="build folder or zip to be shipped: must hold CREDITS "
                        "too")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        result = gate(root, [Path(r).resolve() for r in args.runs] if args.runs else None,
                      Path(args.build).resolve() if args.build else None)
    except InputError as exc:
        result, code = {"ok": False, "summary": str(exc), "problems": [], "warnings": []}, 2
    else:
        failed = [n for n, c in result["checks"].items() if not c["ok"]]
        result["summary"] = (f"It may be delivered: {', '.join(result['checks'])} passed."
                             if result["ok"] else
                             f"Delivery blocked: {', '.join(failed)} failed.")
        code = 0 if result["ok"] else 1
    next_step = None if code == 0 else (
        "Fix each problem in the game or its design files, rerun the bot and qa_cases.py "
        "check --report, then run this gate again. Never write a pass file yourself.")
    if args.json:
        print(json.dumps({"ok": result["ok"], "summary": result["summary"],
                          "data": {k: v for k, v in result.items()
                                   if k not in ("ok", "summary", "warnings")},
                          "warnings": result["warnings"], "next": next_step},
                         indent=2, ensure_ascii=False))
    else:
        print(result["summary"])
        for line in result["problems"]:
            print(f"  problem: {line}")
        for line in result["warnings"]:
            print(f"  warning: {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
