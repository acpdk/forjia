"""The task gate: what a task must prove before review and before done, checked by the plan.

Imported by orchestrate.py; it has no command line. A plan made by `init` has "checks":
"enforced" and passes through here; a plan from before that field keeps the old rules.

- review: the worker's report (.forjia/reports/<id>.json) is complete, every changed file exists
  and is the task's own, every check the plan cannot run has an artifact on disk, and every
  `accept` command the plan can run passes.
- done: each judge the task needs has recorded `accept` for this round, and every `accept`
  command passes, the ones a judge's scores feed included.

Only check scripts of the installed skills and a few read-only `forjia` commands are run, never
through a shell. Python 3.10+, standard library only.
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import judge_proof
from code_gate import CODE_SKILL
from plan_join import holds, parts_of
from plan_schedule import (
    FINISHED,
    InputError,
    bad_owned,
    covers,
    grant,
    kept,
    overlaps,
    unfinished,
)

SKILLS = Path(__file__).resolve().parents[2]
REPORTS = ".forjia/reports"
DECISIONS = ".forjia/decisions.json"
LEDGERS = ("docs/assets.csv", "docs/licences", "art-source/free", "THIRD_PARTY_NOTICES.md",
           "docs/debt.md")
STATE = ".forjia"  # run state: evidence, logs and scores of any task
GUARDED_ROLES = ("designer", "artist", "audio", "ui")
GUARDED_TASKS = ("soul-review",)
JUDGES = ("reviewer", "guardian")
# What sends a task back. Anything else a judge sees is a note, kept for a polish round.
BLOCKERS = {
    "broken": "the game, or a part of it, does not work",
    "unfinishable": "the game cannot be played from its title to its ending",
    "request": "it breaks what the person asked: the brief, the seed or the style bible",
    "visible": "a player would notice it as a fault",
    "accept": "an `accept` line is not true, with its number in `accept`; a line that is true "
              "but could be better is a note",
}
REGRESSION = "regression"  # later rounds only: this round's change broke something that worked
TIMEOUT_S = 300  # a check reads files; one that takes longer is stuck (common practice)
MAX_LINES = 8  # lines of a failed check shown to the worker
# A plan written by an older ForjIA names the script by its path.
COMMAND = re.compile(r"(?:forjia run (?P<named>[\w-]+/\w+\.py)|"
                     r"python <skills>/(?P<skill>[\w-]+)/scripts/(?P<script>\w+\.py)|"
                     r"(?P<forjia>forjia (?:project validate|play check|review visual-verdict)))"
                     r"(?P<args>(?: [^\s:;]+)*?) exits 0(?P<after>.*)", re.DOTALL)
# The words after "exits 0" that leave the command complete. "exits 0 on each file" does not.
COMPLETE = re.compile(r"$|[:;.]|,? and\b| with (?!--)")
INSTALLED_SKILL = re.compile(r"\.[\w-]+/skills/")  # .claude/skills/... from `forjia install`
# A file with its folder ("ui/a.png"), not a URL, a `<placeholder>` or a pattern.
NOTE_PATH = re.compile(r"(?<![\w./:<>*-])(?:[\w-]+/)+[\w.-]*\w\.\w{1,8}(?![\w/*])")
PROSE = re.compile(r"[<>*`'\"]|^(?:on|the|each|every|a)$")
# Checks over what the reviewer or the guardian writes: they can pass only after the review.
JUDGED = ("verdict", "visual-verdict", "screenshots", "cohesion", "check_fun_gate.py", "--judged")


def enforced(plan: dict) -> bool:
    return plan.get("checks") == "enforced"


# ---------------------------------------------------------------- accept commands


def commands(line: str) -> list[list[str]]:
    """The commands of an `accept` line that can run exactly as written."""
    found, rest = [], line
    while match := COMMAND.search(rest):
        rest = match["after"]
        script = match["named"] or (match["script"] and f"{match['skill']}/{match['script']}")
        words = [*([script] if script else match["forjia"].split()), *match["args"].split()]
        if words[-1] == "visual-verdict":  # named without its review file
            continue
        if COMPLETE.match(rest) and not any(PROSE.search(w) for w in words[1:]):
            found.append(words)
    return found


def is_judged(command: list[str]) -> bool:
    return any(Path(word).name in JUDGED for word in command)


def manual(task: dict) -> list[int]:
    """Numbers (from 1) of the `accept` lines the worker proves with an artifact, because the
    plan cannot run all they ask. The code size check has its own gate."""
    return [n for n, line in enumerate(task["accept"], 1)
            if not proves_all(line) and "check_code_size.py" not in line]


def proves_all(line: str) -> bool:
    """The plan runs every command of the line, and the line asks nothing after the last one."""
    ran = commands(line)
    return bool(ran) and len(ran) == line.count("exits 0") and \
        not re.match(r",? and\b", line.rsplit("exits 0", 1)[1])


def left_to_judges(line: str) -> bool:
    """Every command of the line reads what a judge writes, so no worker can make it pass."""
    ran = commands(line)
    return proves_all(line) and all(is_judged(command) for command in ran)


def shown(command: list[str]) -> str:
    return " ".join((["forjia run"] if command[0].endswith(".py") else []) + command)


def run_command(command: list[str], root: Path) -> tuple[str | None, str | None]:
    """(problem, warning) of one check: both None when it passes."""
    if command[0] == "forjia":
        exe = shutil.which("forjia")
        if exe is None:
            return None, f"not run, `forjia` is not on the PATH: {shown(command)}"
        argv = [exe, *command[1:]]
    else:
        skill, name = command[0].split("/")
        script = SKILLS / skill / "scripts" / name
        if not script.is_file():
            return f"{shown(command)}: the script is not installed next to this skill", None
        argv = [sys.executable, str(script), *command[1:]]
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"{shown(command)}: did not finish: {exc}", None
    if done.returncode == 0:
        return None, None
    lines = [ln.strip() for ln in (done.stdout + "\n" + done.stderr).splitlines() if ln.strip()]
    if done.returncode == 3:  # forjia: a tool this computer lacks, not a fault of the work
        return None, f"not run, a tool is missing: {shown(command)}: {' '.join(lines[:1])}"
    return (f"{shown(command)} exits {done.returncode}: " + " | ".join(lines[:MAX_LINES]),
            None)


def accept_problems(task: dict, root: Path, judged: bool) -> tuple[list[str], list[str]]:
    """Problems and warnings of the commands in `accept`; the judged ones only when asked."""
    problems, warnings = [], []
    for line in task["accept"]:
        for command in commands(line):
            if is_judged(command) and not judged:
                continue
            problem, warning = run_command(command, root)
            problems += [problem] if problem else []
            warnings += [warning] if warning else []
    return problems, warnings


# ---------------------------------------------------------------- the worker's report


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


def _objects(report: dict, key: str) -> tuple[list[dict], list[str]]:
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
    rows, found = _objects(report, "evidence")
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
        found += _objects(report, key)[1]
    found += [f"report: the decision '{row.get('question')}' needs its 'reason'"
              for row in _objects(report, "decisions")[0]
              if not (isinstance(row.get("reason"), str) and row["reason"].strip())]
    if CODE_SKILL in task["skills"] and task["attempts"] and not causes(report):
        found.append("report: a review sent this code back, so 'fixed' needs each bug with its "
                     "'cause'")
    return found + changed_problems(task, report, root) + evidence_problems(task, report, root)


def left_to_reviewer(report: dict) -> dict[str, str]:
    """The `accept` lines the worker openly could not prove, each with its reason."""
    return {str(row["accept"]): row["why"].strip() for row in _objects(report, "evidence")[0]
            if row.get("for") == "reviewer"}


def causes(report: dict) -> str:
    rows = _objects(report, "fixed")[0]
    return "; ".join(f"cause: {row['cause']}" for row in rows if row.get("cause"))


def review_problems(plan: dict, task: dict, root: Path) -> tuple[dict, list[str], list[str]]:
    """(report, problems, warnings): why the task cannot go to review."""
    report, found = read_report(root, task["id"])
    if found:
        return report, found, []
    found = report_problems(task, report, root)
    failed, warnings = accept_problems(task, root, judged=False)
    return report, found + failed, warnings + strangers(plan, task, root)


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


def _decision_key(row: dict) -> tuple[str, str]:
    return str(row.get("skill")), str(row.get("question"))


def record_decisions(root: Path, report: dict) -> int:
    """Append the report's decisions to the log with the date and "auto": true. A decision the
    log already holds (same skill and question) is kept as it is."""
    rows = _objects(report, "decisions")[0]
    path = root / DECISIONS
    try:
        log = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else []
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {DECISIONS}: {exc}") from exc
    if not isinstance(log, list):
        raise InputError(f"{DECISIONS} must be a JSON list")
    known = {_decision_key(d) for d in log if isinstance(d, dict)}
    new = [{"date": datetime.date.today().isoformat(), **row, "auto": True} for row in rows
           if _decision_key(row) not in known]
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps([*log, *new], indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        temp.replace(path)
    return len(new)


def names_in(value) -> list[str]:
    """The names of a request's `task`: one, a list, or several in one text ("a, b and c")."""
    parts = value if isinstance(value, list) else [value]
    return list(dict.fromkeys(name.strip() for part in parts if isinstance(part, str)
                              for name in re.split(r"[,;/+&]|\sand\s", part) if name.strip()))


def request_targets(plan: dict, task: dict, row) -> tuple[list[dict], list[str]]:
    """The waiting tasks a request goes to, and why each name reaches nobody. A name is a task, or
    a role (every waiting task of it); with no name, it goes to the owner of the path it names."""
    named, path = (row.get("task"), row.get("path")) if isinstance(row, dict) else (None, None)
    others = [t for t in plan["tasks"] if t is not task and t.get("role") != "orchestrator"]
    targets, lost = [], []
    for name in names_in(named):
        found = [t for t in others if t["id"] == name] or \
            [t for t in others if holds(t, name)]
        role = [] if found else [t for t in others if t["role"] == name.removeprefix("game-")]
        waiting = [t for t in found or role if t["status"] == "todo"]
        targets += [t for t in waiting if t not in targets]
        if not waiting:
            lost.append(_why_lost(found) if found else f"no waiting task has the role {name!r}"
                        if role else f"no task {name!r} in the plan")
    if targets or lost:
        return targets, lost
    if not (isinstance(path, str) and path.strip()):
        return [], ["it names no task and no path"]
    owners = [t for t in others if covers(t["owns"], path)]
    first = [t for t in owners if t["status"] == "todo"][:1]
    return first, [] if first else [_why_lost(owners) if owners else f"no other task owns {path}"]


def _why_lost(found: list[dict]) -> str:
    busy = next((t for t in found if t["status"] not in FINISHED), found[-1])
    return f"{busy['id']} is {busy['status']}"


def _path_of(row) -> str | None:
    path = row.get("path") if isinstance(row, dict) else None
    return path.strip() if isinstance(path, str) and path.strip() else None


def _free(plan: dict, path: str, target: dict, root: Path) -> bool:
    """A real path that no other unfinished task owns: its owner has finished, or it had none."""
    return not bad_owned(path) and not kept(path) and (root / path).exists() and not any(
        overlaps(path, own) for t in plan["tasks"]
        if t is not target and t["status"] not in FINISHED for own in t["owns"])


def _heir(plan: dict, task: dict, path: str | None, root: Path) -> dict | None:
    """Who takes a change to a file whose owner has finished: the waiting task that joins the
    game (`"gate": "code"`, integration), so a finished asset is never left out of it."""
    heir = next((t for t in plan["tasks"] if t is not task and t.get("gate") == "code"
                 and t["status"] == "todo"), None)
    return heir if heir and path and _free(plan, path, heir, root) else None


def assign_requests(plan: dict, task: dict, report: dict, warnings: list[str],
                    root: Path) -> dict[str, int]:
    """Copy each request to the notes of every task that waits for it and return how many each task
    got. The path it names is granted to a task that does not own it, when no unfinished task does.
    A name that reached nobody is added to `warnings`: the orchestrator makes its task."""
    rows = report.get("requests", [])
    given: dict[str, int] = {}
    for row in rows if isinstance(rows, list) else [rows]:
        said = row if isinstance(row, str) else json.dumps(row, ensure_ascii=False)
        targets, lost = request_targets(plan, task, row)
        path = _path_of(row)
        if path and kept(path):  # only its owner, whoever the request names
            targets = [t for t in targets if covers(t["owns"], path)]
            lost = lost if targets else [f"no request may change {path}"]
        if not targets and (heir := _heir(plan, task, path, root)):
            targets, lost = [heir], []
        warnings += [f"request reached no task ({why}): {said}" for why in lost]
        note = f"request from {task['id']}: " + ": ".join(
            str(row[k]) for k in ("path", "change") if row.get(k)) \
            if isinstance(row, dict) and row.get("change") else f"request from {task['id']}: {said}"
        for target in targets:
            if note not in target["notes"]:
                target["notes"].append(note)
            if path and target["owns"] and _free(plan, path, target, root):
                grant(plan, target, path, f"asked for by {task['id']}")
            given[target["id"]] = given.get(target["id"], 0) + 1
    return given


# ---------------------------------------------------------------- the judges


def judges_of(plan: dict, task: dict) -> tuple[str, ...]:
    """Who judges this round. A creative task has a reviewer and a guardian; in a plan with one
    judge per task (`judges: one`) the guardian does both checks, on the stronger model. A later
    round has only the judges that sent the task back: the others have nothing left to judge."""
    guarded = plan.get("soul", True) and any(
        p["role"] in GUARDED_ROLES or p["id"] in GUARDED_TASKS for p in parts_of(task))
    if plan.get("judges") == "one":
        return JUDGES[1:] if guarded else JUDGES[:1]
    judges = JUDGES if guarded else JUDGES[:1]
    back = task.get("sent_back_by") if task.get("attempts") else None
    return tuple(j for j in judges if j in back or (
        j == JUDGES[0] and task.get("left_to_reviewer"))) if back else judges


def open_blockers(task: dict) -> list[str]:
    """What sent the task back last round; empty on a first round."""
    return task.get("blockers", []) if task.get("attempts") else []


def close_round(task: dict) -> None:
    """The task starts over: the next review is a first round again."""
    for key in ("blockers", "sent_back_by"):
        task.pop(key, None)


def send_back(task: dict, note: str | None) -> str:
    """Record what the next round is judged on, and return it as the note for the worker."""
    rows = task.get("verdicts", {})
    task["sent_back_by"] = [] if note else [j for j, v in rows.items() if v["verdict"] == "fix"]
    task["blockers"] = [line for line in (note or "").splitlines() if line.strip()] + [
        f"{judge}: {fix}" for judge, row in rows.items() for fix in row["fixes"]]
    return "\n".join(task["blockers"])


def _fix(row, task: dict) -> str:
    """One entry of `fixes` as a line, or InputError when it is not a blocker."""
    past = open_blockers(task)
    kinds = [*BLOCKERS, *([REGRESSION] if past else [])]
    said = row.get("fix") if isinstance(row, dict) else None
    if not (isinstance(said, str) and said.strip()) or row.get("blocker") not in kinds:
        raise InputError('each entry of \'fixes\' is {"blocker": KIND, "fix": "..."}, with KIND '
                         f"one of {', '.join(kinds)}; what is none of them goes in 'notes' and "
                         "does not send the task back")
    kind, line = row["blocker"], row.get("accept")
    if kind == "accept" and (isinstance(line, bool) or not isinstance(line, int)
                             or not 1 <= line <= len(task["accept"])):
        raise InputError("a fix of kind accept needs 'accept', the number of the line")
    was = row.get("was")
    if past and kind != REGRESSION and (isinstance(was, bool) or not isinstance(was, int)
                                        or not 1 <= was <= len(past)):
        raise InputError("a later round is judged only on the blockers of the last one: give the "
                         f"number of the one still open in 'was' (1 to {len(past)}), use the kind "
                         f"{REGRESSION} for what this round's change broke, or make it a note")
    return f"[{kind}{f' {line}' if kind == 'accept' else ''}] {said.strip()}"


def judge_answer(task: dict, raw: str) -> dict:
    text = raw.strip()
    fence = re.fullmatch(r"```\w*\n(.*)\n```", text, re.DOTALL)  # models often wrap their JSON
    try:
        data = json.loads(fence[1] if fence else text)
    except (ValueError, RecursionError) as exc:
        raise InputError(f"the verdict is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("task") != task["id"]:
        raise InputError(f"the verdict must be a JSON object with 'task' {task['id']!r}")
    return data


def seen_answer(plan: dict, task: dict, judge: str, root: Path, now: str) -> dict | None:
    """The answer the agent program saw the judge give; None where no program sees it."""
    row = judge_proof.answer(root, plan, task["id"], judge)
    host = judge_proof.seen_by(root, now)
    if row is None and host and not judge_proof.unread(root, plan, task["id"], judge):
        raise InputError(f"no `game-{judge}` subagent answered about {task['id']} in this round, "
                         f"and {host} shows ForjIA every answer: start a fresh `game-{judge}` "
                         f"that runs `order PLAN {task['id']} --for {judge}`, and let it "
                         "answer with its JSON. A verdict nobody gave is never recorded")
    return row


def fun_of(task: dict, data: dict, root: Path) -> dict | None:
    """The scores the judge says it gave, which must be the ones in the fun review file."""
    if not judge_proof.owes_fun(task) or data["verdict"] != "accept":
        return None
    said, kept = data.get("fun"), judge_proof.fun_scores(root)
    if not isinstance(said, dict) or not said or said != kept:
        raise InputError("'fun' must hold the score the judge gave to each dimension, the same as "
                         f"in {judge_proof.REVIEW}: the judge writes both, nobody else")
    return said


def record_verdict(plan: dict, task: dict, judge: str, raw: str, root: Path, now: str) -> dict:
    """Store a judge's JSON answer in the task; it counts for this review round only. Its notes go
    to the plan's `polish_list`. The answer the agent program saw wins over the text given."""
    if task["status"] != "review":
        raise InputError(f"task {task['id']} is {task['status']}: a verdict needs a task in "
                         "review")
    judges = judges_of(plan, task)
    if judge not in judges:
        raise InputError(f"task {task['id']} has no {judge} in this round; its judges: "
                         f"{', '.join(judges)}")
    seen = seen_answer(plan, task, judge, root, now)
    data = seen["answer"] if seen else judge_answer(task, raw)
    fixes, evidence, notes = data.get("fixes", []), data.get("evidence"), data.get("notes", [])
    if data.get("verdict") not in ("accept", "fix"):
        raise InputError("'verdict' must be accept or fix")
    if not isinstance(evidence, list) or not evidence:
        raise InputError("'evidence' must list what the judge opened or ran")
    if not isinstance(fixes, list) or bool(fixes) != (data["verdict"] == "fix"):
        raise InputError("'fixes' must list each blocker with `fix`, and be empty with `accept`")
    if not isinstance(notes, list):
        raise InputError("'notes' must be a list: what could be better and blocks nothing")
    fixes = [_fix(row, task) for row in fixes]
    evidence = [str(e) for e in evidence]
    unproved = [n for n in task.get("left_to_reviewer", {}) if not any(
        re.match(rf"accept {n}\b", e.strip(), re.IGNORECASE) for e in evidence)]
    if judge == judges[0] and data["verdict"] == "accept" and unproved:
        raise InputError("the worker left accept " + ", ".join(unproved) + " to you: prove each, "
                         f"with an 'evidence' entry that starts with \"accept {unproved[0]}:\"")
    copied = [t["id"] for t in plan["tasks"] if t is not task and any(
        v["evidence"] == evidence for v in t.get("verdicts", {}).values())]
    if copied:
        raise InputError(f"'evidence' is the same as in {copied[0]}: each verdict lists what the "
                         "judge opened or ran for this task")
    fun = fun_of(task, data, root) if judge == judges[0] else None
    task.setdefault("verdicts", {})[judge] = {
        "verdict": data["verdict"], "evidence": evidence, "fixes": fixes,
        "proof": judge_proof.proof(seen) if seen else None, **({"fun": fun} if fun else {})}
    kept = plan.setdefault("polish_list", [])
    for note in notes:
        row = {"task": task["id"], "note": str(note).strip()}
        if row["note"] and row not in kept:
            kept.append(row)
    return task["verdicts"]


def base_sent_back(plan: dict, tid: str) -> None:
    """Tasks that started early on this one are told it went back, and are judged again."""
    for task in plan["tasks"]:
        if tid in task.get("early", []) and task["status"] in ("doing", "review"):
            task["notes"].append(f"{tid}, which this task built on before it was accepted, went "
                                 "back to its worker: check your work again when it is done")
            task.pop("verdicts", None)


def missing_judges(plan: dict, task: dict) -> list[str]:
    return [j for j in judges_of(plan, task) if j not in task.get("verdicts", {})]


def done_problems(plan: dict, task: dict, root: Path) -> tuple[list[str], list[str]]:
    found = [f"the {judge} has not judged this round: start a fresh one, then record its answer "
             f"with `verdict {task['id']} --by {judge}`" for judge in missing_judges(plan, task)]
    found += [f"the {judge} asked for fixes: set it todo" for judge, row
              in task.get("verdicts", {}).items() if row["verdict"] == "fix"]
    if task.get("early") and (left := unfinished(plan, task["depends"])):
        found.append(f"it started early: it stays in review until {', '.join(left)} finished")
    if found:
        return found, []
    return accept_problems(task, root, judged=True)


def evidence_note(task: dict) -> str:
    return "accepted: " + "; ".join(f"{judge}: {row['evidence'][0]}" for judge, row
                                    in task.get("verdicts", {}).items())
