"""The decisions a worker records and the requests it makes of other tasks."""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from plan_join import holds
from plan_schedule import FINISHED, InputError, bad_owned, covers, grant, kept, overlaps
from task_report import objects_in

DECISIONS = ".forjia/decisions.json"


def _decision_key(row: dict) -> tuple[str, str]:
    return str(row.get("skill")), str(row.get("question"))


def record_decisions(root: Path, report: dict) -> int:
    """Append the report's decisions to the log with the date and "auto": true. A decision the
    log already holds (same skill and question) is kept as it is."""
    rows = objects_in(report, "decisions")[0]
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
