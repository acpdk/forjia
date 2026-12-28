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

import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass

from forjia.flow.checks import (
    CHECK_TIMEOUT_S,
    COMPLETION,
    CORE_LOOP,
    FUN_GATE,
    LEVELS,
    MAX_PROBLEMS,
    REPORT,
    check_delivery,
    check_depth,
    check_design,
    check_ending,
    check_finished,
    check_fun,
    check_kickoff,
    check_plan,
    check_played,
    problems_object,
)
from forjia.flow.context import BRIEF, DELIVERABLES, PLAN, Context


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
          f"`forjia run game-orchestrator/orchestrate.py init --brief {BRIEF} "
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
          "`forjia run release-checklist/delivery_gate.py --root .`. Never write "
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
    data = problems_object(done.stdout)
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
