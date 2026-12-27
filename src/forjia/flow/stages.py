"""The stages every ForjIA game passes, in order, each proven by checks over the game's files.

Nothing here reads a "done" flag that a model could write. Every call recomputes each stage from
the files the stage produces (game.yaml, the brief, the plan, the design files, the fun gate, the
bot runs) with the same check scripts the skills name, and the first stage that fails is the
current one. A model that skips a step finds it is still the current stage.

A game that is already being built (`past_design`) is held to the design rules it passed: a rule
that ForjIA added later is a warning, never a lock on the code, until the delivery stage.

Stages, in order (mode: which collaboration modes include it):

| Stage | Modes | Proven by |
|---|---|---|
| kickoff | all | game.yaml valid; one shot and phased: .forjia/brief.json passes check-brief |
| plan | oneshot, phased | .forjia/plan.json passes orchestrate.py check |
| design | all | completion contract, style bible, core-loop card, mechanics, menus, audio, device |
| fun | all | find-the-fun gate passed and confirmed |
| played | all | the bot finished every level and the whole game; check_code_size.py passes |
| depth | all | fun_review.py depth: progression, variations and choices met in play |
| ending | all | check_completion.py play: the bot reached the ending the person's request owes |
| delivery | all | release-checklist's delivery gate |
| finished | oneshot, phased | every plan task finished and docs/one-shot-report.md written |

What the person asked for (the brief's `deliverable`) decides which stages apply: a full game and
a demo pass all of them; a tech demo skips fun, played and depth; a prototype skips played and
depth. Both still prove what they promised to show (the ending stage).
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from forjia import yamlio
from forjia.flow import guard
from forjia.locations import GAME_FILE, STATE_DIR_NAME, forjia_home, skills_dir

MARKER = f"{STATE_DIR_NAME}/flow.json"
BRIEF = f"{STATE_DIR_NAME}/brief.json"
PLAN = f"{STATE_DIR_NAME}/plan.json"
FUN_GATE = f"{STATE_DIR_NAME}/fun-gate.json"
RUNS = f"{STATE_DIR_NAME}/bot-runs"
CORE_LOOP = "docs/core-loop.json"
LEVELS = "docs/levels/progression.json"
REPORT = "docs/one-shot-report.md"
COMPLETION = "docs/completion.json"
CODE_BASELINE = f"{STATE_DIR_NAME}/code-size-baseline.json"  # as code_gate.py
PLATFORM_CHECK = ["plan", "docs/platform.json", "--brief", BRIEF, "--json"]
MODES = ("oneshot", "phased", "guided")
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
SMALL = ("tech-demo", "prototype")  # owe what they show, not a whole game (game-completion)
FINISHED = ("done", "skipped", "handoff")  # as plan_schedule.py
# Files under src/ that the three.js template writes before any design (engines/threejs/template)
TEMPLATE_CODE = ("src/main.js", "src/forjia/")
TRIAL_LEVELS = {"one-level": 1, "few-levels": 3}  # as orchestrate.py: the levels a trial builds
DEFAULT_MODE = "oneshot"  # game-orchestrator: the mode when the brief names none
CHECK_TIMEOUT_S = 180
MAX_PROBLEMS = 8  # problems shown per stage; the check's own command prints them all


@dataclass
class Context:
    root: Path
    game: dict
    mode: str
    scope: str
    skills: Path | None
    tracked: bool  # game.yaml or .forjia/flow.json is here: the flow applies
    deliverable: str = "full-game"  # what the person asked for; missing means a full game
    reach: str = "full"
    warnings: list[str] = field(default_factory=list)  # what the stage being checked let pass

    def has(self, relative: str) -> bool:
        return (self.root / relative).exists()

    def skill_script(self, skill: str, name: str) -> Path | None:
        if self.skills is None:
            return None
        path = self.skills / skill / "scripts" / name
        return path if path.is_file() else None


@dataclass(frozen=True)
class Stage:
    id: str
    title: str
    skill: str
    do: str
    modes: tuple[str, ...]
    check: Callable[[Context], list[str]]
    person: bool = False  # stopping to ask the person is right while this stage is current
    deliverables: tuple[str, ...] = DELIVERABLES


# ------------------------------------------------------------------ project and context


def find_root(start: Path | None = None) -> Path | None:
    """The nearest folder with game.yaml or a ForjIA flow marker, never the home folder."""
    home = Path.home().resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if candidate == home or candidate == forjia_home().resolve().parent:
            break
        if (candidate / GAME_FILE).is_file() or (candidate / MARKER).is_file():
            return candidate
    return None


def read_marker(root: Path) -> dict:
    path = root / MARKER
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_context(root: Path) -> Context:
    game: dict = {}
    path = root / GAME_FILE
    if path.is_file():
        try:
            loaded = yamlio.load(path)
            game = loaded if isinstance(loaded, dict) else {}
        except Exception:  # an unreadable game.yaml is the kickoff stage's problem
            game = {}
    collab = game.get("collaboration") if isinstance(game.get("collaboration"), dict) else {}
    brief, plan = _object(root / BRIEF), _object(root / PLAN)
    mode = next((m for m in (collab.get("mode"), brief.get("mode")) if m in MODES), DEFAULT_MODE)
    info = game.get("game") if isinstance(game.get("game"), dict) else {}
    scope = info.get("scope") if info.get("scope") in ("jam", "indie", "aa", "aaa") else "indie"
    deliverable = next((d for d in (brief.get("deliverable"), info.get("deliverable"))
                        if d in DELIVERABLES), "full-game")
    reach = str(plan.get("reach") or brief.get("reach") or "full")
    marker = read_marker(root)
    tracked = (path.is_file() or bool(marker)) and marker.get("enforce") is not False
    return Context(root, game, mode, scope, skills_dir(), tracked, deliverable, reach)


def setup_owns(root: Path, rel: str) -> bool:
    """Whether a running setup task owns this file, such as the page and the build settings that
    `setup-project` makes while the design is still being written."""
    tasks = _object(root / PLAN).get("tasks")
    owned = [str(path) for t in (tasks if isinstance(tasks, list) else []) if isinstance(t, dict)
             and t.get("phase") == "setup" and t.get("status") == "doing"
             for path in t.get("owns") or []]
    return any(rel == path or (path.endswith("/") and rel.startswith(path)) for path in owned)


def past_design(root: Path) -> bool:
    """The game is already being built: its design tasks are finished, a later task has started
    (a design task may be open again), or src/ holds code that the template did not write."""
    tasks = _object(root / PLAN).get("tasks")
    tasks = [t for t in tasks if isinstance(t, dict)] if isinstance(tasks, list) else []
    design = [t.get("status") for t in tasks if t.get("phase") == "design"]
    if design and all(status in FINISHED for status in design):
        return True
    if any(t.get("phase") not in ("setup", "design") and t.get("status") not in ("todo", None)
           for t in tasks):
        return True
    code = (p.relative_to(root).as_posix() for p in (root / "src").rglob("*") if p.is_file())
    return any(guard.is_game_code(rel) and not rel.startswith(TEMPLATE_CODE) for rel in code)


def _object(path: Path) -> dict:
    data = _json(path)
    return data if isinstance(data, dict) else {}


def _json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ running a check script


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
    data = _problems_json(done.stdout)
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


# ------------------------------------------------------------------ the checks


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
    path, ideas = "docs/signature-rule.json", _json(ctx.root / ".forjia/soul/ideas.json")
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
        data = _json(ctx.root / path)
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
    data = _problems_json(done.stdout)
    return data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) \
        else None


def _problems_json(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None


ALL = ("oneshot", "phased", "guided")
RUN = ("oneshot", "phased")
WHOLE = ("full-game", "demo")

STAGES: tuple[Stage, ...] = (
    Stage("kickoff", "Kickoff: the person's answers, game.yaml and the brief", "gamedev-start",
          "Load the skill gamedev-start and follow its workflow: read the person's opening "
          "message, ask the kickoff questions it lists in one round, then write game.yaml and "
          f"(one shot or by phases) {BRIEF}. Write no game code before this stage passes.",
          ALL, check_kickoff, person=True),
    Stage("plan", "The task plan", "game-orchestrator",
          "Load the skill game-orchestrator and run its step 2: "
          f"`python <skills>/game-orchestrator/scripts/orchestrate.py init --brief {BRIEF} "
          f"--out {PLAN}`. Then work only on the tasks `orchestrate.py next` returns.",
          RUN, check_plan),
    Stage("design", "Design before code: what the request owes, soul, core loop with its depth "
          "plan, mechanics, menus, audio, platform", "game-orchestrator",
          "Do the design tasks of the plan (or, step by step, the skills game-completion (what "
          "this full game, demo, tech demo or prototype owes, and how it ends), game-soul, "
          "fun-review "
          "(core-loop card with progression, variation and choice ids), mechanics-design, "
          "menu-system, audio-to-engine and platform-profile; a tech demo or a prototype needs "
          "only the files listed below). Each file must pass its own "
          "check, docs/signature-rule.json included (signature-rule: what the player decides "
          "because of the game's one new rule). Game code is refused until this stage passes.",
          ALL, check_design),
    Stage("fun", "The fun gate: a greybox the bot plays, judged before content",
          "find-the-fun",
          "Build the greybox of the core loop, play it with the bot and run find-the-fun's "
          f"gate until {FUN_GATE} says passed and confirmed by a fresh reviewer.",
          ALL, check_fun, deliverables=(*WHOLE, "prototype")),
    Stage("played", "Every level finished by the bot, and the whole game", "playthrough-bot",
          f"Write the levels in {LEVELS}, build them, and play each one and the whole game with "
          "`forjia play run` until `forjia play check .forjia/bot-runs --levels "
          f"{LEVELS} --full-game` passes. Split the code that game-code-quality refuses "
          "now: later every case must be played again.", ALL, check_played, deliverables=WHOLE),
    Stage("depth", "Depth in play: progression, variations and choices met by the bot",
          "fun-review",
          "Make the game log a `progress` event at each progression step, a `context` event "
          "when each variation first appears and a `choice` event for each choice of "
          f"{CORE_LOOP}; build what is missing and replay until `fun_review.py depth` passes. "
          "An impressive first screen with nothing behind it is a demo, not a game.",
          ALL, check_depth, deliverables=WHOLE),
    Stage("ending", "The ending reached in play: the game is what the person asked for",
          "game-completion",
          f"Build what {COMPLETION} promises and log it (`ending` when an ending starts, `piece` "
          "when a genre piece happens, `shown` for each item of a tech demo or prototype), then "
          "play the route whose level is 'game' from the title through the climax to the ending "
          "and on to the screen after it, until `check_completion.py play` passes. A good loop "
          "that never ends is not a full game.", ALL, check_ending),
    Stage("delivery", "Delivery gate: feature QA, music heard, depth, credits",
          "release-checklist",
          "Run feature-qa (`qa_cases.py plan`, one bot run per case, `qa_cases.py check "
          "--report docs/qa/coverage.md`), give every screen its music, write CREDITS.md, then "
          "`python <skills>/release-checklist/scripts/delivery_gate.py --root .`. Never write "
          "a pass file yourself.", ALL, check_delivery),
    Stage("finished", "Every plan task finished and the report written", "game-orchestrator",
          "Finish every task `orchestrate.py next` returns, then run game-orchestrator's step 9 "
          f"(`orchestrate.py report ... --out {REPORT}`).", RUN, check_finished),
)

BEFORE_TASKS = ("kickoff", "plan")  # the orchestrator does these itself
DISPATCH = (f"How: through the tasks of {PLAN}, not in this session. `orchestrate.py next` gives "
            "the tasks; start one `game-<role>` subagent for each, all in one message "
            "(game-orchestrator, step 4). A task's worker ignores this line and does its order.")
CODE_UNLOCKED_AFTER = "design"  # game code may be written once this stage passes


def stages_for(mode: str, deliverable: str = "full-game") -> list[Stage]:
    return [s for s in STAGES if mode in s.modes and deliverable in s.deliverables]


def evaluate(ctx: Context, every: bool = False) -> dict:
    """Each stage's state, in order; the first failing stage is `current`.

    Later stages are `pending` (not checked) unless every=True.
    """
    rows, current = [], None
    for stage in stages_for(ctx.mode, ctx.deliverable):
        if current is not None and not every:
            rows.append({"id": stage.id, "title": stage.title, "state": "pending"})
            continue
        ctx.warnings = []
        problems = stage.check(ctx)
        state = "passed" if not problems else ("current" if current is None else "failing")
        if problems and current is None:
            current = stage
        rows.append({"id": stage.id, "title": stage.title, "state": state,
                     "problems": problems[:MAX_PROBLEMS],
                     "more_problems": max(len(problems) - MAX_PROBLEMS, 0),
                     "warnings": ctx.warnings})
    return {"root": str(ctx.root), "mode": ctx.mode, "scope": ctx.scope,
            "deliverable": ctx.deliverable,
            "complete": current is None, "current": _current(current, rows, ctx.mode),
            "code_unlocked": code_unlocked(rows), "stages": rows,
            "later": [w for row in rows for w in row.get("warnings", [])]}


def _current(stage: Stage | None, rows: list[dict], mode: str) -> dict | None:
    if stage is None:
        return None
    row = next(r for r in rows if r["id"] == stage.id)
    return {"id": stage.id, "title": stage.title, "skill": stage.skill, "do": stage.do,
            "person": stage.person, "problems": row["problems"],
            "dispatch": DISPATCH if mode in RUN and stage.id not in BEFORE_TASKS else None}


def code_unlocked(rows: list[dict]) -> bool:
    for row in rows:
        if row["state"] != "passed":
            return False
        if row["id"] == CODE_UNLOCKED_AFTER:
            return True
    return False


def phase_stop(ctx: Context) -> bool:
    """A phased run whose next plan task is a phase stop: asking the person is the step."""
    if ctx.mode != "phased" or not ctx.has(PLAN):
        return False
    script = ctx.skill_script("game-orchestrator", "orchestrate.py")
    if script is None:
        return False
    done = subprocess.run([sys.executable, str(script), "next", PLAN, "--max", "1", "--json"],
                          cwd=ctx.root, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=CHECK_TIMEOUT_S, check=False)
    data = _problems_json(done.stdout)
    tasks = (data.get("data") or {}).get("batch") if isinstance(data, dict) else None
    return bool(tasks) and isinstance(tasks[0], dict) and tasks[0].get("role") == "orchestrator"


def brief_text(result: dict, limit: int = MAX_PROBLEMS, one_step: bool = False) -> str:
    """The current stage as a short instruction any model can follow. one_step: the closed form
    for an agent that is stuck, whatever its model: only the first problem, to fix alone."""
    current = result.get("current")
    if current is None:
        return "ForjIA flow: every stage passed. The game may be delivered."
    lines = [f"ForjIA flow, stage {current['id']} ({current['title']}) is not done.",
             f"Do now: {current['do']}"]
    if current.get("dispatch"):
        lines.append(current["dispatch"])
    if one_step and current["problems"]:
        lines += ["Nothing changed since the last check, so take one small step. Fix only this, "
                  "then run `forjia flow next`:", f"- {current['problems'][0]}"]
    elif current["problems"]:
        lines.append("Still failing:")
        lines += [f"- {p}" for p in current["problems"][:limit]]
    later = result.get("later", [])
    if later and not one_step:
        lines.append("Rules newer than this game's design. They lock nothing now, and the delivery "
                     "asks for them:")
        lines += [f"- {p}" for p in later[:limit]]
    lines.append("Run `forjia flow next` after each step to see what is left. The stages "
                 "are checked from the files, so skipping one does not move past it.")
    return "\n".join(lines)


def project_name(ctx: Context) -> str:
    info = ctx.game.get("game") if isinstance(ctx.game.get("game"), dict) else {}
    return str(info.get("name") or ctx.root.name)
