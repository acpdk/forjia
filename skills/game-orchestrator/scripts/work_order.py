"""The work order: one task written for the worker that will do it, as closed or as open as its
model needs (run_models.guide_of).

Imported by orchestrate.py; it has no command line. The goal, the owned paths, the checks and
the report are the same in every guide; only how the worker gets there changes. Python 3.10+,
standard library only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import cold_gate
import judge_proof
import run_models
import task_accept
import task_gate
import task_report

HOW = {
    "open": [
        "How you work is yours: order, method and tools. Use each skill as a reference: read its "
        "Defaults, Review gate and Gotchas first, and its Workflow only where you need it. The "
        "limits, the checks and the skills' review gates below still all apply."],
    "standard": [
        "Load the skills in order and follow their workflows."],
    "closed": [
        "Do the steps below in order, one at a time. Finish and save one before you start the "
        "next. Do not skip, join or add steps. Where a skill gives a number, use that number."],
}
FIX_ROUND = [
    "A review sent this task back. What passed stays as it is: do only the fixes the notes "
    "list, each from its cause. Load a skill only when a fix needs it, and read the part the fix "
    "is about; do not follow any skill's workflow from the start again."]


SEARCHERS = ("designer", "programmer", "qa")
HOME = f"{task_accept.SKILLS.as_posix()}/game-orchestrator"
ROLES = f"{HOME}/references/roles.md"
CONTRACT = f"{HOME}/references/autonomy-contract.md"
ORCHESTRATE = "forjia run game-orchestrator/orchestrate.py"


def parts(task: dict) -> list[str]:
    """The parts of a joined task: read together, built one after another."""
    rows = task.get("parts", [])
    if not rows:
        return []
    others = [f"`{r}`" for r in dict.fromkeys(p["role"] for p in rows) if r != task["role"]]
    return ["## Parts", "",
            "One task made of parts that belong together. Read them all, then do them in this "
            "order; load a part's skills when you start it, and save it before the next one.", "",
            *[f"{n}. `{p['id']}`: {p['title']}. Skills: "
              + ", ".join(f"`{s}`" for s in p["skills"]) for n, p in enumerate(rows, 1)], "",
            *([f"Some parts belong to another role: read also the sections {', '.join(others)} of "
               f"`{ROLES}`.", ""] if others else [])]


def prompt(command: str) -> str:
    """The whole prompt of a subagent that reads its own order: the text of an order passed through
    the orchestrator is read there, written again and kept in its context to the end of the run."""
    return f"`Run {ORCHESTRATE} {command} and do what it prints.`"


def dispatch(tasks: list[dict], plan_path: str = "PLAN") -> str | None:
    """Who does these tasks, said each time the plan hands them out: a long run forgets the
    skill text, and a model with no reminder builds every task in its own session."""
    workers = [t for t in tasks if t.get("role") != "orchestrator"]
    if not workers:
        return None
    names = ", ".join(f"{t['id']} -> game-{t['role']}" for t in workers)
    texts = [t["id"] for t in workers if run_models.writes_text(t)]
    strong = (f" {', '.join(texts)} writes what characters say: its worker, reader and judges run "
              "on the strong tier or better in every budget, so pass that model when the table "
              "gives a role less.") if texts else ""
    ask = prompt(f"order {plan_path} ID --host <host>")
    return (f"start one subagent per task, all in one message: {names}. Its whole prompt, with its "
            f"task's id: {ask} and the path {CONTRACT}. "
            "Do not run `order` here. Do not do a task in this session unless the host has no "
            "subagent tool." + strong)


def judging(task: dict, judges: list[str] | None, plan_path: str = "PLAN") -> str | None:
    """Who judges a task that just reached review: said here, because it depends on the plan and on
    the round."""
    if not judges:
        return None
    asks = {j: prompt(f"order {plan_path} {task['id']} --for {j}") for j in judges}
    return ("start fresh, never the worker, each with this whole prompt: "
            + ", ".join(f"game-{judge} {ask}" for judge, ask in asks.items())
        + ". Do not run `order` here. Meanwhile call `next` for the free slot.")


def order(task: dict, guide: str, why: str, plan_path: str, search: dict | None = None) -> str:
    lines = [f"# Work order: {task['id']}", "",
             f"For the subagent `game-{task['role']}`, which runs this command itself. If you run "
             "the plan, start that subagent; do not do the work yourself.", "",
             f"Task: {task['title']}", f"Guide: {guide} ({why})",
             "Owned paths: " + (", ".join(f"`{p}`" for p in task["owns"]) or
                                "none: you run alone and may change any file"),
             "Skills: " + (", ".join(f"`{s}`" for s in task["skills"]) or "none"), "",
             f"The game: `{context(task)}`, every page. The skills: `forjia skills read NAME ...`, "
             "several in one call, every page. Several files read in one call cost less than one "
             "call each.", ""]
    lines += parts(task)
    lines += [*(FIX_ROUND if task["attempts"] else []),
              *(HOW[guide] if guide == "closed" or not task["attempts"] else []), ""]
    if search and task["role"] in SEARCHERS:
        lines += ["A search for numbers by bots or simulation (balance, difficulty, timing) gets "
                  f"at most {search['runs']} runs and {search['minutes']} minutes in this task, "
                  "whichever ends first. Then keep the best numbers found and write what is still "
                  "off in `docs/debt.md`. A check of the Accept list is not a search.", ""]
    lines += notes(task)
    if away := task_report.outside(task):
        lines += ["The notes name paths you do not own: " + ", ".join(f"`{p}`" for p in away)
                  + ". Read them as you like. When a note asks you to change or delete one, ask "
                  "for its `grant` as the Report section says; without it `verify` refuses the "
                  "change.", ""]
    if task["role"] in task_gate.GUARDED_ROLES and "mechanics" not in task["id"]:
        lines += ["`docs/design-review.json`, when it exists, says how this game avoids each known "
                  "error; keep the answers that touch this task.", ""]
    lines += checks(task)
    if guide == "closed":
        lines += ["## Steps", "", *[f"{n}. {step}" for n, step
                                    in enumerate(steps(task, plan_path), 1)], ""]
    return real_paths("\n".join([*lines, *report(task, plan_path)]) + "\n", task_accept.SKILLS)


def judge_order(plan: dict, task: dict, judge: str, plan_path: str) -> str:
    """The order of a judge. The guardian of a first round gets the title and no note: a note
    repeats the worker's ideas, and the guardian writes its own first ones before it reads any."""
    tid, own = task["id"], f".forjia/evidence/{task['id']}/{judge}/"
    sole = plan.get("judges") == "one"
    past = task_gate.open_blockers(task)
    lines = [f"# Review order: {tid}", "",
             f"For a fresh subagent `game-{judge}`, never the one that built the task.", "",
             f"Task: {task['title']}", *[f"- part `{p['id']}`: {p['title']}"
                                         for p in task.get("parts", [])],
             f"Your own files go under `{own}`.", ""]
    if sole and judge == "guardian":
        lines += ["You are the only judge of this task: do the guardian's check and the "
                  f"reviewer's. Read the section `reviewer` of `{ROLES}` too. A line that names "
                  "the reviewer or the guardian means you.", ""]
    blind = judge == "guardian" and not task["attempts"]
    cold = cold_gate.judging_first(task, blind) if judge == "reviewer" or sole else []
    lines += [] if blind else cold
    if blind:
        then = "Then what a player understood (below), and only after it" if cold else "Then"
        lines += [f"1. Write `{own}blind.md` first, from the title above and the brief's `pitch`, "
                  "`genre`, `art_style` and `soul.seed`, with nothing else open.",
                  f"2. {then} open `{task_report.REPORTS}/{tid}.json`, the files it lists and the "
                  f"task's notes ({len(task['notes'])} left out of this order) with "
                  f"`{ORCHESTRATE} notes {plan_path} {tid}`; do not open the plan, which "
                  "holds every other task.",
                  "", *cold]
    else:
        lines += [f"Report: `{task_report.REPORTS}/{tid}.json`", "Owned paths: " +
                  (", ".join(f"`{p}`" for p in task["owns"]) or "none: it could change any file"),
                  "", *notes(task)]
    if past:
        lines += [f"## Round {task['attempts'] + 1}: only these blockers", "",
                  "Say of each whether it is closed. Do not judge the rest of the task again: what "
                  "else you see is a note, unless this round's change broke it.", "",
                  *[f"{n}. {line}" for n, line in enumerate(past, 1)], ""]
    if judge == "reviewer" or sole:
        lines += ["What the person decided: `forjia project context --person`. Work that goes "
                  "against one of these decisions is a `fix` of kind `request`, even when the "
                  "worker gives a reason.", ""]
        left = task.get("left_to_reviewer", {})
        lines += checks(task, " [the worker proves it: open its artifact]")
        # the reason is the worker's text, so a judge who still owes a blind list only learns where
        lines += [f"The worker left accept {n} to you: "
                  + (f"its reason is in its report, for after `{own}blind.md`" if blind else why)
                  + f'. Prove it yourself, with an `evidence` entry that starts with "accept {n}:".'
                  for n, why in left.items()]
        lines += [""] if left else []
    lines += answer(past)
    if judge_proof.owes_fun(task) and (judge == "reviewer" or sole):
        lines += ["", "With `accept`, add `fun`: the score you gave each dimension in "
                  f"`{judge_proof.REVIEW}`, as `{{\"<dimension>\": <score>}}`. Only you write "
                  "those scores; an `accept` whose scores are not the file's is refused."]
    return real_paths("\n".join(lines) + "\n", task_accept.SKILLS)


def answer(past: list[str]) -> list[str]:
    """What sends a task back and what does not, the same for every judge."""
    kinds = {**task_gate.BLOCKERS, **({task_gate.REGRESSION: "this round's change broke what "
                                       "worked"} if past else {})}
    return ["## Your answer", "",
            "`fix` only for a blocker, one entry of `fixes` each: "
            '`{"blocker": KIND, "fix": "<one checkable sentence>"'
            + (', "was": N}`, N the number above' if past else "}`") + ". KIND is one of:", "",
            *[f"- `{kind}`: {why}" for kind, why in kinds.items()], "",
            "Everything else that could be better is a sentence in `notes`, with `accept` too: it "
            "is kept for a polish round and sends nothing back."]


def context(task: dict) -> str:
    return f"forjia project context --task {task['id']}"


def notes(task: dict) -> list[str]:
    return ["## Notes, oldest first", "",
            *[f"- {line}" for note in task["notes"] for line in note.splitlines()], ""] \
        if task["notes"] else []


def real_paths(text: str, skills: Path) -> str:
    """Every `<skills>/...` as a path that can be pasted, quoted when it holds a space."""
    def full(match: re.Match) -> str:
        path = f"{skills.as_posix()}/{match[1]}"
        return f'"{path}"' if " " in path else path
    return re.sub(r"<skills>/([\w./-]*[\w-])", full, text)


def checks(task: dict, by_hand: str = " [you prove it: save an artifact]") -> list[str]:
    """Every `accept` line with who proves it, so nobody has to guess."""
    mine = task_accept.manual(task)
    return ["## Accept", "", f"Artifacts go under `.forjia/evidence/{task['id']}/`, bot logs under "
            f"`.forjia/bot-runs/{task['id']}/`.", "",
            *[f"{n}. {line}" + (by_hand if n in mine else
                                " [a judge scores it after your work; leave its scores empty]"
                                if task_accept.left_to_judges(line) else " [the plan runs it]")
              for n, line in enumerate(task["accept"], 1)], ""]


def steps(task: dict, plan_path: str) -> list[str]:
    result = [f"Run `{context(task)}` and read every page. Then read `docs/style-bible.md` and "
              "`docs/platform.json` when they exist."]
    if task["attempts"]:
        result.append("Do every fix the notes list, one by one. For each, write down its cause "
                      "first and load only the skills that fix needs.")
        result.append("Run again the review gate of each skill those fixes touch, and no other.")
    else:
        result += [f"Load the skill `{skill}` with `forjia skills read {skill}`. Do its Workflow "
                   "step by step for this task, then "
                   "its Review gate." for skill in task["skills"]]
    result += [f"Prove accept {n}: do what it says and save the log, capture or report as a file "
               f"under `.forjia/evidence/{task['id']}/`." for n in task_accept.manual(task)]
    result += ["Write the report below.",
               f"Run `{verify(task, plan_path)}`. Fix each problem it prints and run it again "
               "until it exits 0. When the same problem stays after two different fixes, set "
               "`result` to `blocked` and write the problem in `problems`."]
    return result


def verify(task: dict, plan_path: str) -> str:
    return f"forjia run game-orchestrator/orchestrate.py verify {plan_path} " \
           f"{task['id']}"


def report(task: dict, plan_path: str) -> list[str]:
    shape = {"task": task["id"], "result": "ready_for_review", "changed": [], "deleted": [],
             "evidence": [{"accept": n, "artifact": "", "passed": True}
                          for n in task_accept.manual(task)],
             "decisions": [], "requests": [], "problems": []}
    if task["attempts"]:
        shape["fixed"] = [{"bug": "", "cause": "", "defence": "", "test": ""}]
    return ["## Report", "",
            f"Write `{task_report.REPORTS}/{task['id']}.json` in this shape, then run "
            f"`{verify(task, plan_path)}` until it exits 0:", "",
            "```json", json.dumps(shape, indent=1), "```", "",
            "`verify` refuses a path outside yours until the plan holds its `grant`. When your "
            "prompt allows you such a path and `verify` does not, keep the change and end your "
            "answer with the path and the reason, so the run records the grant and verifies "
            "again.", "",
            'Each `requests` row is `{"task": "", "path": "", "change": ""}`: a change another '
            "task has to make. `task` is the id of a task of the plan that has not started "
            "(`orchestrate.py status`), or a list of ids when several must do it; the plan copies "
            "the row to the notes of each. A role reaches every waiting task of that role. Leave "
            "it empty when none fits: the owner of `path` gets it, or the task that joins the game "
            "when that owner has finished.", "",
            "A line of `accept` that only a judge can settle is left open, never marked passed: "
            '`{"accept": N, "for": "reviewer", "why": "<why no worker can prove it>"}`.']
