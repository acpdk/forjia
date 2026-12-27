"""The worker's report: what it changed, its evidence and what it leaves to the reviewer."""

from __future__ import annotations

import datetime
import json
import re
import subprocess
from pathlib import Path

from code_gate import CODE_SKILL
from plan_schedule import bad_owned, covers, kept
from task_accept import MAX_LINES, manual

REPORTS = ".forjia/reports"
LEDGERS = ("docs/assets.csv", "docs/licences", "art-source/free", "THIRD_PARTY_NOTICES.md",
           "docs/debt.md")
STATE = ".forjia"  # run state: evidence, logs and scores of any task
INSTALLED_SKILL = re.compile(r"\.[\w-]+/skills/")  # .claude/skills/... from `forjia install`

# A file with its folder ("ui/a.png"), not a URL, a `<placeholder>` or a pattern.
NOTE_PATH = re.compile(r"(?<![\w./:<>*-])(?:[\w-]+/)+[\w.-]*\w\.\w{1,8}(?![\w/*])")


def enforced(plan: dict) -> bool:
    return plan.get("checks") == "enforced"


def report_path(root: Path, tid: str) -> Path:
    return root / REPORTS / f"{tid}.json"


def unread_report(plan: dict, task: dict, root: Path) -> bool:
    """A finished report written after the task last went to review: work nobody has judged."""
    path = report_path(root, task.get("id", ""))
    if not path.is_file() or read_report(root, task["id"])[0].get("result") != "ready_for_review":
        return False
    judged = [row["at"] for row in plan.get("log", []) if row.get("task") == task["id"]
              and row.get("to") == "review"]
    if not judged:
        return True
    last = datetime.datetime.strptime(judged[-1], "%Y-%m-%dT%H:%M:%SZ")
    utc = datetime.timezone.utc  # noqa: UP017 - skill scripts support Python 3.10
    return path.stat().st_mtime >= last.replace(tzinfo=utc).timestamp() + 1  # `at` has no parts


def set_aside_report(root: Path, tid: str, unread: bool) -> list[str]:
    """A new round starts without the last round's report, so it can never pass again. The file is
    kept: its worker may have finished before anyone said that it started."""
    path = report_path(root, tid)
    if not path.is_file():
        return []
    kept = path.parent / "previous" / path.name
    kept.parent.mkdir(exist_ok=True)
    path.replace(kept)
    old, new = (p.relative_to(root).as_posix() for p in (kept, path))
    return [f"{tid} had a finished report that no judge has read, now in {old}. When it is this "
            f"round's work, start no other worker: move it back to {new} and set {tid} review"] \
        if unread else []


def _inside(root: Path, raw) -> Path | None:
    """raw as a path in the project, or None when it is empty or leaves it."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    path = (root / raw).resolve()
    return path if path.is_relative_to(root.resolve()) else None


def read_report(root: Path, tid: str) -> tuple[dict, list[str]]:
    path = report_path(root, tid)
    name = f"{REPORTS}/{tid}.json"
    if not path.is_file():
        return {}, [f"{name} is missing: the worker writes its report there"]
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as exc:
        return {}, [f"{name} is not valid JSON: {exc}"]
    return (data, []) if isinstance(data, dict) else ({}, [f"{name} must be a JSON object"])


def objects_in(report: dict, key: str) -> tuple[list[dict], list[str]]:
    value = report.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        return [], [f"report: '{key}' must be a list of objects"]
    return value, []


def changed_problems(task: dict, report: dict, root: Path) -> list[str]:
    changed, deleted = report.get("changed"), report.get("deleted", [])
    if not isinstance(changed, list) or not isinstance(deleted, list):
        return ["report: 'changed' (and 'deleted', when files were removed) must be a list of "
                "paths"]
    found = []
    for raw in [*changed, *deleted]:
        path = _inside(root, raw)
        if path is None:
            found.append(f"report: {raw!r} is not a path inside the project")
            continue
        if raw in changed and not path.exists():
            found.append(f"report: {raw} is listed as changed but does not exist; a "
                         "file you removed goes in 'deleted'")
        relative = path.relative_to(root.resolve()).as_posix()
        if task["owns"] and not covers([*task["owns"], *LEDGERS, STATE], relative):
            found.append(f"report: {raw} is not under the task's owned paths; undo it" + (
                "" if kept(relative) else " and ask for it in 'requests', unless the orchestrator "
                f"approves it with `grant PLAN {task['id']} {raw} --note WHY`"))
    return found


def outside(task: dict) -> list[str]:
    """Project paths the notes name that the task does not own: when a note asks to change or
    delete one, its report is refused until the plan grants the path."""
    named = [p.rstrip(".") for note in task["notes"] for p in NOTE_PATH.findall(note)]
    return [] if not task["owns"] else [
        p for p in dict.fromkeys(named)
        if not bad_owned(p) and not covers([*task["owns"], *LEDGERS, STATE], p)]


def evidence_problems(task: dict, report: dict, root: Path) -> list[str]:
    rows, found = objects_in(report, "evidence")
    proved = set()
    for row in rows:
        number = row.get("accept")
        if isinstance(number, bool) or not isinstance(number, int):
            found.append(f"report: evidence 'accept' must be the number of one check; got "
                         f"{number!r}")
            continue
        if row.get("for") == "reviewer":
            if number not in manual(task):
                found.append(f"report: accept {number} is not a line the worker proves, so there "
                             "is nothing to leave to the reviewer")
            elif not (isinstance(row.get("why"), str) and row["why"].strip()):
                found.append(f"report: accept {number} is left to the reviewer: say 'why' no "
                             "worker can prove it")
            else:
                proved.add(number)
        elif row.get("passed") is not True:
            found.append(f"report: evidence for accept {number} did not pass")
        else:
            path = _inside(root, row.get("artifact"))
            if path is None or not path.exists():
                found.append(f"report: evidence for accept {number}: artifact "
                             f"{row.get('artifact')!r} is not a file or folder of the project")
            else:
                proved.add(number)
    failed = {row["accept"] for row in rows if isinstance(row.get("accept"), int)} - proved
    return found + [f"report: no evidence for accept {n}: {task['accept'][n - 1]}"
                    for n in manual(task) if n not in proved and n not in failed]


def report_problems(task: dict, report: dict, root: Path) -> list[str]:
    found = []
    if report.get("task") != task["id"]:
        found.append(f"report: 'task' must be {task['id']!r}; got {report.get('task')!r}")
    if report.get("result") != "ready_for_review":
        return [*found, "report: 'result' is not ready_for_review; for a blocked task replan it "
                "(add --replaces), do not review it"]
    for key in ("decisions", "fixed"):
        found += objects_in(report, key)[1]
    found += [f"report: the decision '{row.get('question')}' needs its 'reason'"
              for row in objects_in(report, "decisions")[0]
              if not (isinstance(row.get("reason"), str) and row["reason"].strip())]
    if CODE_SKILL in task["skills"] and task["attempts"] and not causes(report):
        found.append("report: a review sent this code back, so 'fixed' needs each bug with its "
                     "'cause'")
    return found + changed_problems(task, report, root) + evidence_problems(task, report, root)


def left_to_reviewer(report: dict) -> dict[str, str]:
    """The `accept` lines the worker openly could not prove, each with its reason."""
    return {str(row["accept"]): row["why"].strip() for row in objects_in(report, "evidence")[0]
            if row.get("for") == "reviewer"}


def causes(report: dict) -> str:
    rows = objects_in(report, "fixed")[0]
    return "; ".join(f"cause: {row['cause']}" for row in rows if row.get("cause"))


def strangers(plan: dict, task: dict, root: Path) -> list[str]:
    """Files Git sees as changed that no running task owns. Only a warning: the person may have
    changed them. What another task in `doing` or `review` owns is that worker's own file."""
    if not task["owns"] or not (root / ".git").exists():
        return []
    done = subprocess.run(["git", "status", "--porcelain", "-z", "--no-renames",
                           "--untracked-files=all"], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", check=False)
    paths = [row[3:] for row in done.stdout.split("\0") if len(row) > 3]
    running = [path for t in plan["tasks"] if t["status"] in ("doing", "review")
               for path in t["owns"]]
    left = [p for p in paths if not covers([*task["owns"], *running, *LEDGERS, STATE], p)
            and not INSTALLED_SKILL.match(p)]
    return [f"changed outside this task's paths, so another task or person must own them: "
            f"{', '.join(left[:MAX_LINES])}"] if left else []
