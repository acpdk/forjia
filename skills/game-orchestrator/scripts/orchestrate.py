#!/usr/bin/env python3
"""Plan and track a game run: brief in, finished game out, no stops in between (one shot) or a
few key questions at the end of each phase (phased).

Subcommands (each prints one JSON object with --json):
  check-brief BRIEF            check .forjia/brief.json (format: references/brief-format.md)
  init --brief B --out PLAN    expand assets/plan-template.json for the brief into a plan
  check PLAN                   ids, roles, phases, dependencies, ownership and statuses
  next PLAN [--max N]          ready tasks to start now: owned paths never overlap, at most N
                               workers building at once, longest remaining chain first
  set PLAN ID STATUS [--note] [--root DIR] [--early]
                               move a task: todo, doing, review, done, failed, skipped, handoff;
                               an essential task (music, sound, art, integration...) is skipped
                               only after a smaller version replaces it (add --replaces); a task
                               with "gate": "delivery" (final-review) reaches done only when
                               release-checklist's delivery_gate.py passes on the project; a
                               task that writes code reaches review only when its files pass
                               game-code-quality's size check (code_gate.py); review and done
                               also need the proof task_gate.py asks for; `doing --early`
                               starts a task whose dependencies are all in review, and keeps its
                               `done` closed until they are accepted
  add PLAN --task JSON         add a task the run discovered (a split, a fix, an extra pass)
  extend PLAN --brief B        grow a trial (one level or a few) into the full game: add the
                               missing levels and passes, reopen what must replay; nothing
                               finished is rebuilt
  polish PLAN --brief B [--effort E]
                               a polish round on a delivered game: add improvement passes and
                               the full QA, reopen the reviews and builds; repeatable
  models PLAN [--host H]       model tier and effort of each role for the run's token budget
                               (Models table of references/roles.md), with the host's models
  order PLAN ID [--host H | --tier T] [--for JUDGE]
                               the task written for its worker: open, standard or closed steps
                               by the tier it runs on (run_models.py); unknown tier: standard;
                               or for its reviewer, its guardian or its cold reader (--for)
  grant PLAN ID PATH --note WHY
                               let an unfinished task change a path outside its own, on the record
  verify PLAN ID [--root DIR]  what still keeps the task out of review (task_gate.py)
  verdict PLAN ID --by JUDGE [--file F]
                               record a judge's JSON answer (stdin by default); every judge the
                               task needs must accept before `set ID done`. With --by reader, what
                               somebody who saw only the text understood (cold_gate.py); a task
                               that writes what characters say needs it before `set ID review`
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

import json
import sys
from pathlib import Path

import code_gate
import cold_gate
import decision_log
import game_tech
import task_gate
import task_report
import task_requests
import work_order
from plan_args import parser
from plan_brief import CONTENT, brief_problems, deliverable_of, genres, new_brief_problems
from plan_build import PASSES, build_plan, counts
from plan_check import load_plan, plan_problems
from plan_files import TEMPLATE, now, project_root, read_json, save_plan, write_atomic
from plan_rounds import extend_plan, polish_plan
from plan_schedule import (
    FINISHED,
    InputError,
    batch,
    critical_path,
    early,
    grant,
    sibling_script,
)
from plan_steps import add_task, left_out, no_task, set_status, summary
from run_models import guide_of, role_models
from run_report import gate_markdown, progress_markdown, report_markdown, tally

# Windows consoles default to a legacy code page; plans and notes may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")


def delivery_gate(root: Path) -> dict:
    """release-checklist's delivery gate: feature-qa coverage all green, music the bot heard,
    and CREDITS. No pass file an agent wrote counts."""
    module = sibling_script("release-checklist", "delivery_gate")
    try:
        return module.gate(root)
    except module.InputError as exc:
        return {"ok": False, "problems": [str(exc)], "warnings": [], "checks": {}}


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


def worker_command(args, plan: dict, plan_path: Path) -> int:
    """order, notes, grant, verify and verdict: the commands around one worker and its judges."""
    task = next((t for t in plan["tasks"] if t["id"] == args.id), None)
    if task is None:
        raise no_task(plan, args.id)
    if args.command == "notes":
        return emit(args, True, "\n".join(work_order.notes(task)).rstrip() or
                    f"{task['id']} has no notes.", {"notes": task["notes"]})
    root = project_root(plan_path, args.root) if args.command != "grant" else None
    if args.command == "order" and args.judge == cold_gate.READER:
        page = cold_gate.order(task, root)
        return emit(args, True, page.rstrip(), {"order": page})
    if args.command == "order" and args.judge:
        order = work_order.judge_order(plan, task, args.judge, args.plan)
        return emit(args, True, order.rstrip(), {"order": order})
    if args.command == "grant":
        new = grant(plan, task, args.path, args.note)
        if new:
            plan.setdefault("log", []).append({
                "at": now(), "task": task["id"], "from": task["status"], "to": task["status"],
                "note": task["notes"][-1]})
            save_plan(plan_path, plan)
        return emit(args, True, f"{task['id']} may change {args.path}." if new else
                    f"{task['id']} already owned {args.path}.", {"task": task})
    if args.command == "order":
        guide, why = guide_of(plan, task, args.host, args.tier)
        order = work_order.order(task, guide, why, args.plan, plan.get("search_budget"))
        return emit(args, True, order.rstrip(), {"guide": guide, "why": why, "order": order})
    if args.command == "verify":
        _, found, warnings = task_gate.review_problems(plan, task, root)
        found += code_gate.code_problems(task, root) + cold_gate.left_open(task, root)
        return emit(args, not found, f"{task['id']} is ready for review." if not found else
                    f"{len(found)} problem(s) before review.", {"problems": found}, warnings)
    raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
    if args.by == cold_gate.READER:
        found, step = cold_gate.record(task, root, raw, args.plan)
        return emit(args, not found, "The reader followed every line." if not found else
                    f"{len(found)} line(s) a player would not follow.", {"problems": found},
                    next_step=step)
    verdicts = task_gate.record_verdict(plan, task, args.by, raw, root, now())
    save_plan(plan_path, plan)
    left = task_gate.missing_judges(plan, task)
    unproven = [] if verdicts[args.by]["proof"] else [
        "recorded with no proof: this program does not show ForjIA who gave the answer, and the "
        "delivery gate and the report will say so"]
    fix = any(v["verdict"] == "fix" for v in verdicts.values())
    step = ("wait for: " + ", ".join(left)) if left else \
        f"set {task['id']} " + ("todo" if fix else "done")
    return emit(args, True, f"{args.by}: {verdicts[args.by]['verdict']}. Next: {step}.",
                {"verdicts": verdicts, "missing": left}, unproven, next_step=step)


def check_brief(args) -> int:
    brief = read_json(Path(args.brief), "brief")
    found = new_brief_problems(brief)
    said = f"{len(found)} brief problem(s)." if found else "Brief passes."
    return emit(args, not found, said, {"problems": found},
                None if found else game_tech.warnings(brief, genres(brief))
                + game_tech.idea_warnings(brief, Path(args.brief)))


def init_command(args) -> int:
    brief = read_json(Path(args.brief), "brief")
    found = new_brief_problems(brief)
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


def check_plan(args, plan_path: Path) -> int:
    raw = read_json(plan_path, "plan")
    problems, warnings = plan_problems(raw)
    path = [] if problems else critical_path(raw)
    return emit(args, not problems, (f"Plan passes; its critical path is {len(path)} tasks."
                                     if not problems else
                                     f"{len(problems)} plan problem(s)."),
                {"problems": problems, "critical_path": path}, warnings)


def models_command(args, plan: dict, plan_path: Path) -> int:
    data = role_models(plan, args.host)
    lines = [f"{role}: {v.get('model', v['tier'])} {v['effort']}"
             for role, v in data["roles"].items()]
    last = data["last_round"]
    return emit(args, True, f"Token budget {data['budget']}: " + "; ".join(lines) +
                f". Last review round: {last.get('model', last['tier'])} {last['effort']}; "
                f"{data['max_attempts']} rounds.", data)


def extend_command(args, plan: dict, plan_path: Path) -> int:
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


def polish_command(args, plan: dict, plan_path: Path) -> int:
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


def next_tasks(args, plan: dict, plan_path: Path) -> int:
    chosen = batch(plan, args.max, args.together)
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
                {"batch": chosen, "running": data["running"], "early": early(plan),
                 "blocked_by_failed": data["blocked_by_failed"], "complete": data["complete"]},
                next_step=work_order.dispatch(chosen, args.plan))


def proved(args, plan: dict, target: dict, root: Path) -> tuple[dict, list[str], int | None]:
    """The worker's report, its notices and, when its work is not proved, the refusal."""
    report, found, notices = task_gate.review_problems(plan, target, root)
    if found:
        return report, notices, emit(
            args, False, f"{args.id} stays doing: it has not proved its work.",
            {"problems": found}, notices, next_step="Send the list to the same worker, or do it "
            "yourself without subagents.")
    found, step = cold_gate.problems(target, root, args.plan)
    if found:
        return report, notices, emit(
            args, False, f"{args.id} stays doing: no reader who saw only its text has understood "
            "all of it.", {"problems": found}, notices, next_step=step)
    args.note = args.note or task_report.causes(report)
    return report, notices, None


def code_refusal(args, target: dict, root: Path) -> int | None:
    if code_gate.cause_missing(target, args.note):
        raise InputError(f"task {args.id}: a review sent it back, so 'review' needs --note "
                         "with the root cause of each fix (gamedev-method, fix the class)")
    found = code_gate.code_problems(target, root)
    if not found:
        return None
    return emit(args, False, f"{args.id} stays doing: its code fails the size check.",
                {"problems": found}, next_step="Send the list to the same worker: split each file "
                "or function by responsibility. A file another task owns becomes a fix task "
                "(add --feeds " + args.id + ").")


def accepted(args, plan: dict, target: dict, root: Path) -> tuple[list[str], int | None]:
    """The notices and, when a judge or a check does not accept the task, the refusal."""
    found, notices = task_gate.done_problems(plan, target, root)
    if found:
        return notices, emit(
            args, False, f"{args.id} stays in review: it is not accepted.", {"problems": found},
            notices, next_step="Record the missing verdicts; for a failed check, set it todo with "
            "the problem as --note.")
    args.note = args.note or task_gate.evidence_note(target)
    return notices, None


def delivery_refusal(args, target: dict, root: Path) -> int | None:
    verdict = delivery_gate(root)
    if verdict["ok"]:
        return None
    return emit(args, False, f"{args.id} stays {target['status']}: the delivery gate fails, so "
                "the game is not finished.", {"problems": verdict["problems"], "gate": verdict},
                verdict["warnings"], next_step="Turn each problem into a fix task (add --feeds "
                + args.id + "), then set it done again.")


def set_task(args, plan: dict, plan_path: Path) -> int:
    target = next((t for t in plan["tasks"] if t["id"] == args.id), {})
    root = project_root(plan_path, args.root)
    checked = task_report.enforced(plan) and target.get("role") != "orchestrator"
    moves = (target.get("status"), args.status)
    report, notices, refusal = {}, [], None
    if checked and moves == ("doing", "review"):
        report, notices, refusal = proved(args, plan, target, root)
    if checked and moves == ("review", "done"):
        notices, refusal = accepted(args, plan, target, root)
    if checked and moves == ("review", "todo"):
        args.note = task_gate.send_back(target, args.note)
    if refusal is None and moves == ("doing", "review"):
        refusal = code_refusal(args, target, root)
    if refusal is None and args.status == "done" and target.get("gate") == "delivery":
        refusal = delivery_refusal(args, target, root)
    if refusal is not None:
        return refusal
    unwanted = args.status == "skipped" and left_out(root, target)
    if args.early and args.status != "doing":
        raise InputError("--early goes with 'doing': it starts a task")
    unread = checked and task_report.unread_report(plan, target, root)
    task = set_status(plan, args.id, args.status, args.note, unwanted, args.early)
    data = {"task": task}
    if checked and moves == ("doing", "review"):
        open_review(plan, task, report, notices, root, data)
    save_plan(plan_path, plan)
    if checked and args.status == "doing":
        notices += started(args, task, root, unread)
    return emit(args, True, f"{task['id']} is now {task['status']}.", data, notices,
                next_step="replan" if task["status"] == "failed" else
                work_order.dispatch([task], args.plan) if task["status"] == "doing" else
                work_order.judging(task, data.get("judges"), args.plan))


def open_review(plan: dict, task: dict, report: dict, notices: list[str], root: Path,
                data: dict) -> None:
    """Hand what the worker reported to the plan and to the judges; `data` tells the caller."""
    task.pop("verdicts", None)  # a verdict counts for one round
    data["decisions_recorded"] = decision_log.record(root, task, report)
    data["requests"] = report.get("requests", [])
    data["requests_given"] = task_requests.assign_requests(plan, task, report, notices, root)
    task["left_to_reviewer"] = task_report.left_to_reviewer(report)
    data["judges"] = list(task_gate.judges_of(plan, task))


def started(args, task: dict, root: Path, unread: bool) -> list[str]:
    notices = task_report.set_aside_report(root, args.id, unread)
    if away := task_report.outside(task):
        notices.append(f"the notes of {args.id} name paths it does not own: "
                       f"{', '.join(away)}. When a note asks to change or delete one, "
                       f"`grant PLAN {args.id} PATH --note WHY` before you give the order")
    return notices


def add_command(args, plan: dict, plan_path: Path) -> int:
    task = add_task(plan, args.task, args.replaces, args.feeds)
    save_plan(plan_path, plan)
    return emit(args, True, f"Added {task['id']}.", {"task": task})


def status_command(args, plan: dict, plan_path: Path) -> int:
    data = summary(plan)
    if args.progress:
        write_atomic(Path(args.progress), progress_markdown(plan, data, now()))
    return emit(args, True, f"{tally(data)}; "
                f"phase {data['current_phase'] or 'none left'}.", data)


def report_command(args, plan: dict, plan_path: Path) -> int:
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
    write_atomic(Path(args.out), report_markdown(
        plan, brief, decisions, data, deliverable_of(brief), CONTENT, tokens)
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


WITH_PLAN = {
    "models": models_command,
    "extend": extend_command,
    "polish": polish_command,
    "next": next_tasks,
    "set": set_task,
    "add": add_command,
    "status": status_command,
    "report": report_command,
    **dict.fromkeys(("order", "notes", "grant", "verify", "verdict"), worker_command),
}


def run(args) -> int:
    if args.command == "check-brief":
        return check_brief(args)
    if args.command == "init":
        return init_command(args)
    plan_path = Path(args.plan)
    if args.command == "check":
        return check_plan(args, plan_path)
    return WITH_PLAN[args.command](args, load_plan(plan_path), plan_path)


def main(argv: list[str] | None = None) -> int:
    args = parser(__doc__.splitlines()[0]).parse_args(argv)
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
