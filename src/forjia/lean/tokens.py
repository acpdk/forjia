"""`forjia tokens`: record what each task spent and compare it with the run's token budget.

Entries go to `.forjia/tokens.jsonl`, one JSON object per line. `report` adds what Claude Code
spent by itself (transcripts.py). For another host the orchestrator adds a row after each worker or
judge returns, with the usage the host reported (`codex exec --json`, `gemini -p --output-format
json`) or, when it reports nothing, an estimate from the size of what was sent and received
(`--estimate-from`).

The weighted count is input + output + cache writes + a tenth of cache reads, because a cache
read costs a tenth of an input token on Anthropic's price list
(https://platform.claude.com/docs/en/build-with-claude/prompt-caching, checked 2026-12-19);
other vendors discount cached input similarly or more. Each task has an allowance by budget;
a phase's allowance is its task count times that. The allowances are starting points (common
practice), to be tuned with `--allowance` from a project's own runs.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.lean import transcripts
from forjia.lean.estimate import CHARS_PER_TOKEN
from forjia.locations import STATE_DIR_NAME, find_project

LOG_FILE = "tokens.jsonl"
CACHE_READ_WEIGHT = 0.1
WARN_SHARE = 0.8
MOST = 10  # tasks listed by what they spent
TASK_ALLOWANCE = {"max": 800_000, "balanced": 400_000, "min": 200_000}
FIELDS = ("input", "output", "cache_read", "cache_write")


def state_dir() -> Path:
    return (find_project() or Path.cwd()) / STATE_DIR_NAME


def weighted(entry: dict) -> float:
    return (entry.get("input", 0) + entry.get("output", 0) + entry.get("cache_write", 0)
            + CACHE_READ_WEIGHT * entry.get("cache_read", 0))


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except ValueError as exc:
        raise BadInput(f"{path} is not valid JSON: {exc}") from exc


def entries(folder: Path) -> list[dict]:
    path = folder / LOG_FILE
    if not path.is_file():
        return []
    found = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            found.append(json.loads(line))
        except ValueError as exc:
            raise BadInput(f"{LOG_FILE} line {number} is not JSON: {exc}") from exc
    return found


def _refresh(folder: Path, tasks: list[dict], dry_run: bool) -> list[dict]:
    """The rows of the log with those of Claude Code read again. A session whose transcript is
    gone keeps its last rows. A row added by hand for a task and role that a transcript holds is
    marked `covered`: it stays in the log and is not counted twice."""
    before = entries(folder)
    found = transcripts.collect(folder.parent, tasks)
    if not found:
        return before
    sessions = {row["session"] for row in found}
    known = {(row["task"], row["role"]) for row in found}
    rows = []
    for row in before:
        if row.get("source") == transcripts.SOURCE:
            rows += [row] if row.get("session") not in sessions else []
        else:
            covered = (row.get("task"), row.get("role")) in known
            rows.append({**row, "covered": True} if covered else row)
    rows += found
    if rows != before and not dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        fresh = folder / f"{LOG_FILE}.new"
        fresh.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        fresh.replace(folder / LOG_FILE)
    return rows


def add(task: str, counts: dict[str, int], role: str | None = None, phase: str | None = None,
        model: str | None = None, estimate_from: list[str] | None = None,
        dry_run: bool = False) -> Envelope:
    if not task:
        raise BadInput("--task is required: the plan task id the tokens were spent on.")
    if any(v < 0 for v in counts.values()):
        raise BadInput("Token counts cannot be negative.")
    estimated = False
    if estimate_from:
        missing = [p for p in estimate_from if not Path(p).is_file()]
        if missing:
            raise BadInput(f"File not found: {', '.join(missing)}.")
        chars = sum(Path(p).stat().st_size for p in estimate_from)
        counts = {**counts, "input": counts.get("input", 0) + chars // CHARS_PER_TOKEN}
        estimated = True
    if not any(counts.values()):
        raise BadInput("Give at least one count (--input, --output, --cache-read, "
                       "--cache-write) or --estimate-from FILE.")
    folder = state_dir()
    plan = _read_json(folder / "plan.json")
    phase = phase or next((t.get("phase") for t in plan.get("tasks", [])
                           if t.get("id") == task), None)
    entry = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "task": task,
             "phase": phase, "role": role, "model": model,
             **{k: int(counts.get(k, 0)) for k in FIELDS}, "estimated": estimated}
    if not dry_run:
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / LOG_FILE).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
    return ok(f"Recorded {weighted(entry):,.0f} weighted tokens for {task}.",
              {"entry": entry, "log": str(folder / LOG_FILE), "dry_run": dry_run},
              next="forjia tokens report")


def _budget(folder: Path, chosen: str | None) -> str:
    if chosen:
        return chosen
    brief = _read_json(folder / "brief.json")
    plan = _read_json(folder / "plan.json")
    value = brief.get("budget") or plan.get("budget") or "balanced"
    if value not in TASK_ALLOWANCE:
        raise BadInput(f"Unknown budget '{value}'; use one of {list(TASK_ALLOWANCE)}.")
    return value


def _state(spent: float, allowance: float) -> str:
    if allowance <= 0:
        return "ok"
    share = spent / allowance
    return "over" if share >= 1 else "warn" if share >= WARN_SHARE else "ok"


def report(budget: str | None = None, allowance: int | None = None,
           full: bool = False, dry_run: bool = False) -> Envelope:
    folder = state_dir()
    budget = _budget(folder, budget)
    per_task = allowance or TASK_ALLOWANCE[budget]
    plan = _read_json(folder / "plan.json")
    log = _refresh(folder, plan.get("tasks", []), dry_run)
    rows = [row for row in log if not row.get("covered")]
    tasks_in_phase: dict[str, int] = {}
    sizes: dict[str, int] = {}
    for task in plan.get("tasks", []):
        if task.get("status") != "skipped":
            # a joined task does the work of its parts, so it gets their allowances
            size = len(task.get("parts") or [task])
            sizes[task.get("id")] = size
            tasks_in_phase[task.get("phase")] = tasks_in_phase.get(task.get("phase"), 0) + size
    by_task: dict[str, float] = {}
    by_phase: dict[str, float] = {}
    by_role: dict[str, float] = {}
    for row in rows:
        cost = weighted(row)
        by_task[row["task"]] = by_task.get(row["task"], 0) + cost
        by_phase[row.get("phase") or "unknown"] = by_phase.get(row.get("phase") or "unknown",
                                                               0) + cost
        by_role[row.get("role") or "unknown"] = by_role.get(row.get("role") or "unknown",
                                                            0) + cost
    phases = []
    for name, spent in by_phase.items():
        limit = tasks_in_phase.get(name, 0) * per_task
        phases.append({"phase": name, "spent": round(spent), "allowance": limit,
                       "state": _state(spent, limit)})
    over_tasks = [{"task": t, "spent": round(s), "allowance": per_task * sizes.get(t, 1)}
                  for t, s in sorted(by_task.items(), key=lambda kv: -kv[1])
                  if s >= per_task * sizes.get(t, 1)]
    total = round(sum(by_task.values()))
    run_limit = sum(tasks_in_phase.values()) * per_task
    data = {"budget": budget, "task_allowance": per_task, "total": total,
            "run_allowance": run_limit, "run_state": _state(total, run_limit),
            "phases": phases, "over_tasks": over_tasks,
            "most": [{"task": t, "spent": round(s)} for t, s in
                     sorted(by_task.items(), key=lambda kv: -kv[1])[:MOST]],
            "by_role": {k: round(v) for k, v in sorted(by_role.items(), key=lambda kv: -kv[1])},
            "estimated_entries": sum(bool(r.get("estimated")) for r in rows),
            "entries": len(rows),
            "read_from_claude_code": sum(r.get("source") == transcripts.SOURCE for r in rows)}
    if full:
        data["log"] = log
    over = [p["phase"] for p in phases if p["state"] == "over"]
    warn = [p["phase"] for p in phases if p["state"] == "warn"]
    if over:
        data["advice"] = ("Over the allowance: finish the phase on digests and the map, send "
                          "no full logs or full-size captures, and apply the over-budget rule "
                          "of the run rules.")
        return failed(f"Phases over the {budget} allowance: {', '.join(over)} "
                      f"({total:,} weighted tokens so far).", data)
    if warn:
        data["advice"] = "Near the allowance: prefer digests, the map and cached checks."
    return ok(f"{total:,} weighted tokens spent on the {budget} budget"
              + (f"; near the allowance in {', '.join(warn)}." if warn else "; within allowance."),
              data)
