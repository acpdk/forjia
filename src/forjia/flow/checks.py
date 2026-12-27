"""The check of each stage, over the files the stage produces."""

from __future__ import annotations

import json
import subprocess
import sys

from forjia.flow.context import BRIEF, PLAN, Context, past_design, read_json
from forjia.locations import GAME_FILE, STATE_DIR_NAME

FUN_GATE = f"{STATE_DIR_NAME}/fun-gate.json"
RUNS = f"{STATE_DIR_NAME}/bot-runs"
CORE_LOOP = "docs/core-loop.json"
LEVELS = "docs/levels/progression.json"
REPORT = "docs/one-shot-report.md"
COMPLETION = "docs/completion.json"
CODE_BASELINE = f"{STATE_DIR_NAME}/code-size-baseline.json"  # as code_gate.py
PLATFORM_CHECK = ["plan", "docs/platform.json", "--brief", BRIEF, "--json"]
SMALL = ("tech-demo", "prototype")  # owe what they show, not a whole game (game-completion)
TRIAL_LEVELS = {"one-level": 1, "few-levels": 3}  # as plan_brief.py: the levels a trial builds
CHECK_TIMEOUT_S = 180
MAX_PROBLEMS = 8  # problems shown per stage; the check's own command prints them all


def run_script(ctx: Context, skill: str, name: str, args: list[str]) -> list[str]:
    """Problems from a skill's check script (exit 0: none). What it lists in `later`, the rules
    newer than this game's design, goes to the stage's warnings."""
    script = ctx.skill_script(skill, name)
    if script is None:
        return [f"the {skill} skill is not installed ({name} missing): run `forjia doctor`"]
    try:
        done = subprocess.run([sys.executable, str(script), *args], cwd=ctx.root,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=CHECK_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return [f"{skill}/{name} did not finish: {exc}"]
    data = problems_object(done.stdout)
    data = data.get("data") if isinstance(data, dict) else None
    if isinstance(data, dict) and isinstance(data.get("later"), list):
        ctx.warnings += [str(p) for p in data["later"]]
    if done.returncode == 0:
        return []
    return _problems_from(done.stdout, done.stderr) or [
        f"{skill}/{name} failed with exit code {done.returncode}"]


def _problems_from(stdout: str, stderr: str) -> list[str]:
    try:
        data = json.loads(stdout)
    except ValueError:
        data = None
    if isinstance(data, dict):
        inner = data.get("data") if isinstance(data.get("data"), dict) else {}
        problems = inner.get("problems") or data.get("problems") or []
        found = [str(p) for p in problems if p] if isinstance(problems, list) else []
        return found or [str(data.get("summary") or "the check failed")]
    lines = [ln.strip() for ln in (stdout + "\n" + stderr).splitlines() if ln.strip()]
    return lines[-MAX_PROBLEMS:]


def needs(ctx: Context, *paths: str) -> list[str]:
    return [f"{p} is missing" for p in paths if not ctx.has(p)]


def check_kickoff(ctx: Context) -> list[str]:
    if not ctx.has(GAME_FILE):
        return [f"no {GAME_FILE}: the kickoff has not run in this folder"]
    from forjia.envelope import ForjiaError
    from forjia.project.game_file import project_validate

    try:
        envelope = project_validate(str(ctx.root / GAME_FILE))
    except ForjiaError as exc:
        return [f"{GAME_FILE}: {exc.summary}"]
    problems = [f"{GAME_FILE}: {p}" for p in envelope.data.get("problems", [])]
    if ctx.mode in ("oneshot", "phased"):
        problems += needs(ctx, BRIEF) or run_script(
            ctx, "game-orchestrator", "orchestrate.py", ["check-brief", BRIEF, "--json"])
    return problems


def check_plan(ctx: Context) -> list[str]:
    return needs(ctx, PLAN) or run_script(ctx, "game-orchestrator", "orchestrate.py",
                                          ["check", PLAN, "--json"])


def check_design(ctx: Context) -> list[str]:
    problems = needs(ctx, COMPLETION) or run_script(
        ctx, "game-completion", "check_completion.py", ["plan", "--json"])
    if ctx.deliverable != "tech-demo":
        problems += needs(ctx, CORE_LOOP) or run_script(
            ctx, "fun-review", "fun_review.py",
            ["loop", CORE_LOOP, "--scope", ctx.scope, "--json"])
    if ctx.deliverable not in SMALL:
        problems += _whole_game_design(ctx)
    if ctx.deliverable != "tech-demo":
        problems += _signature_rule(ctx)
    if ctx.has(BRIEF):
        problems += needs(ctx, "docs/platform.json") or run_script(
            ctx, "platform-profile", "check_platform.py", [*PLATFORM_CHECK, *_built(ctx)])
    return problems


def _signature_rule(ctx: Context) -> list[str]:
    """The rule of the idea is played. Asked of a game whose idea was searched with habits: one
    begun before the rule file existed keeps its plan."""
    path, ideas = "docs/signature-rule.json", read_json(ctx.root / ".forjia/soul/ideas.json")
    if not ctx.has(path) and not (isinstance(ideas, dict) and "habits" in ideas):
        return []
    brief = ["--brief", BRIEF] if ctx.has(BRIEF) else []
    return needs(ctx, path) or run_script(
        ctx, "signature-rule", "signature.py",
        ["card", path, "--judged", "--scope", ctx.scope, *brief, "--json"])


def _built(ctx: Context) -> list[str]:
    return ["--built"] if past_design(ctx.root) else []


def _whole_game_design(ctx: Context) -> list[str]:
    problems = needs(ctx, "docs/style-bible.md") or run_script(
        ctx, "game-soul", "check_soul.py", ["--json", "bible", "docs/style-bible.md"])
    for path, key in (("docs/mechanics.json", "mechanics"), ("docs/menu-flow.json", "screens")):
        data = read_json(ctx.root / path)
        if not ctx.has(path):
            problems.append(f"{path} is missing")
        elif not (isinstance(data, dict) and isinstance(data.get(key), list) and data[key]):
            problems.append(f"{path} has no '{key}' list: feature-qa builds its test cases "
                            "from it")
    problems += needs(ctx, "docs/audio-map.json") or run_script(
        ctx, "audio-to-engine", "check_audio_map.py", ["plan", "docs/audio-map.json", "--json",
                                                        *_built(ctx)])
    return problems


def check_fun(ctx: Context) -> list[str]:
    return needs(ctx, FUN_GATE) or run_script(
        ctx, "find-the-fun", "check_fun_gate.py", [FUN_GATE, "--require-passed", "--json"])


def check_played(ctx: Context) -> list[str]:
    missing = needs(ctx, LEVELS)
    if not ctx.has(RUNS):
        missing.append(f"no bot runs in {RUNS}: play the game with `forjia play run`")
    if missing:
        return missing
    from forjia.envelope import ForjiaError
    from forjia.play.check import check

    try:
        envelope = check([str(ctx.root / RUNS)], str(ctx.root / LEVELS),
                         TRIAL_LEVELS.get(ctx.reach), True)
    except ForjiaError as exc:
        return [exc.summary]
    unplayed = [] if envelope.ok else [str(p) for p in envelope.data.get("problems", [])] or [
        envelope.summary]
    return unplayed + _code(ctx)


def _code(ctx: Context) -> list[str]:
    """The code can still be changed, asked before the feature QA: splitting a file after it
    means playing every case again."""
    return run_script(ctx, "game-code-quality", "check_code_size.py",
                      [".", "--baseline", CODE_BASELINE, "--json"])


def check_depth(ctx: Context) -> list[str]:
    missing = needs(ctx, CORE_LOOP, RUNS)
    return missing or run_script(ctx, "fun-review", "fun_review.py",
                                 ["depth", CORE_LOOP, RUNS, "--json"])


def check_ending(ctx: Context) -> list[str]:
    missing = needs(ctx, COMPLETION, RUNS)
    return missing or run_script(ctx, "game-completion", "check_completion.py",
                                 ["play", "--json"])


def check_delivery(ctx: Context) -> list[str]:
    problems = run_script(ctx, "release-checklist", "delivery_gate.py",
                          ["--root", ".", "--json"])
    if ctx.has(BRIEF) and ctx.has(PLATFORM_CHECK[1]):  # design may have let newer rules pass
        problems += run_script(ctx, "platform-profile", "check_platform.py", PLATFORM_CHECK)
    return problems


def check_finished(ctx: Context) -> list[str]:
    if not ctx.has(PLAN):
        return [f"{PLAN} is missing"]
    data = _status(ctx)
    if data is None:
        problems = [f"orchestrate.py status cannot read {PLAN}"]
    elif not data.get("complete"):
        problems = [f"{data.get('finished')} of {data.get('total')} plan tasks finished; "
                    f"failed: {', '.join(data.get('failed') or []) or 'none'}"]
    else:
        problems = []
    return problems + needs(ctx, REPORT)


def _status(ctx: Context) -> dict | None:
    script = ctx.skill_script("game-orchestrator", "orchestrate.py")
    if script is None:
        return None
    done = subprocess.run([sys.executable, str(script), "status", PLAN, "--json"], cwd=ctx.root,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=CHECK_TIMEOUT_S, check=False)
    data = problems_object(done.stdout)
    return data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) \
        else None


def problems_object(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None
