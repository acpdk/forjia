"""`forjia play check`: a build is finishable only if the bot finished every level, from its
start, through the controls, without cheats and without engine errors.

Reads the result.json of bot runs (files or folders searched recursively) and the level
progression (`docs/levels/progression.json`, the levels in play order). For each level it
needs a passing run of a policy that proves completion (`scripted` or `explore`; random and
single-action runs measure fun, not completion), and only the newest run of each policy counts,
so a pass from before the level broke does not. When a progression entry names its `start`,
the run must have started there, so a test scene that begins at the boss does not count.
`--full-game` also asks for a passing run of the route whose level is `game` (title to ending).
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput, Envelope, checked
from forjia.play.route import GAME_LEVEL

PROVING = ("scripted", "explore")
CASE_PREFIX = "qa."  # feature-qa test cases: proven by qa_cases.py check, not levels


def results(paths: list[str]) -> list[dict]:
    found = []
    for raw in paths:
        path = Path(raw)
        files = [path] if path.is_file() else sorted(path.rglob("result.json")) \
            if path.is_dir() else None
        if files is None:
            raise BadInput(f"Not found: {raw}.")
        for file in files:
            try:
                value = json.loads(file.read_text(encoding="utf-8"))
                when = file.stat().st_mtime_ns
            except ValueError as exc:
                raise BadInput(f"{file} is not valid JSON: {exc}") from exc
            except OSError as exc:
                raise BadInput(f"{file} cannot be read: {exc}") from exc
            if isinstance(value, dict) and "level" in value and "outcome" in value:
                found.append({**value, "_file": str(file), "_when": when})
    return found


def progression(path: str | None) -> list[dict]:
    if not path:
        return []
    file = Path(path)
    if not file.is_file():
        raise BadInput(f"Progression not found: {file}.")
    try:
        levels = json.loads(file.read_text(encoding="utf-8-sig")).get("levels")
    except (OSError, ValueError, AttributeError) as exc:
        raise BadInput(f"{file.name} is not a level progression.") from exc
    if not isinstance(levels, list) or not all(isinstance(lv, dict) and "id" in lv
                                               for lv in levels):
        raise BadInput(f"{file.name} needs a 'levels' list of objects with an 'id'.")
    return levels


def verdict(level: str, runs: list[dict], start: str | None) -> dict:
    proving = sorted((r for r in runs if r.get("policy") in PROVING),
                     key=lambda r: r.get("_when", 0))
    # The game changes between runs: only the newest run of each policy speaks for today's build.
    newest = {r["policy"]: r for r in proving if start is None or r.get("start") == start}
    passing = [r for r in newest.values() if r.get("passed") and r.get("outcome") == "win"
               and not r.get("cheats") and not r.get("log_errors")]
    row = {"level": level, "runs": len(runs), "passed": bool(passing)}
    if passing:
        best = min(passing, key=lambda r: r.get("seconds") or 0)
        row.update(seconds=best.get("seconds"), result=best["_file"], policy=best["policy"])
        return row
    if not proving:
        row["reason"] = "no scripted or explore run" if runs else "never run"
        return row
    last = max(newest.values(), key=lambda r: r.get("_when", 0)) if newest else proving[-1]
    if start is not None and all(r.get("start") != start for r in proving):
        row["reason"] = f"no run started at the level's start ({start})"
    elif last.get("cheats"):
        row["reason"] = "the game reported debug.cheats during the run"
    elif last.get("log_errors"):
        row["reason"] = f"engine errors: {last['log_errors'][0]}"
    else:
        step = last.get("failed_step")
        where = f" at step {step.get('index')} ({step.get('op')})" \
            if isinstance(step, dict) else ""
        row["reason"] = f"{last.get('outcome')}{where}: {last.get('reason')}"
    row["result"] = last["_file"]
    return row


def levels_now(root: Path, runs: str, levels_file: str) -> list[dict]:
    """What the bot proves of each level of a game today, in play order, for a program that shows
    it. `state` is `passed`, `failed`, or `unplayed` when no scripted or explore run did it."""
    folder = root / runs
    found = results([str(folder)]) if folder.is_dir() else []
    levels = []
    for level in progression(str(root / levels_file)):
        row = verdict(level["id"], [r for r in found if r["level"] == level["id"]],
                      level.get("start"))
        played = "result" in row
        levels.append({
            "id": level["id"], "state": "passed" if row["passed"] else
            "failed" if played else "unplayed", "reason": row.get("reason", ""),
            "seconds": row.get("seconds"),
            "result": Path(row["result"]).relative_to(root).as_posix() if played else None})
    return levels


def check(paths: list[str], levels_file: str | None = None, first: int | None = None,
          full_game: bool = False) -> Envelope:
    runs = results(paths)
    levels = progression(levels_file)
    if first is not None:
        levels = levels[:first]
    names = [lv["id"] for lv in levels] or sorted(
        {r["level"] for r in runs if not str(r["level"]).startswith(CASE_PREFIX)} - {GAME_LEVEL})
    if not names:
        raise BadInput("No levels: pass --levels docs/levels/progression.json or results.")
    starts = {lv["id"]: lv.get("start") for lv in levels}
    rows = [verdict(n, [r for r in runs if r["level"] == n], starts.get(n)) for n in names]
    if full_game:
        rows.append(verdict(GAME_LEVEL, [r for r in runs if r["level"] == GAME_LEVEL], None))
    warnings = [f"{n}: the progression gives no 'start', so the check cannot prove the run "
                "began at the beginning" for n in names if levels and not starts.get(n)]
    problems = [f"{r['level']}: {r['reason']}" for r in rows if not r["passed"]]
    done = sum(r["passed"] for r in rows)
    return checked(problems, f"The bot finished all {len(rows)} levels without cheats or errors.",
                   f"{len(rows) - done} of {len(rows)} levels are not proven finishable.",
                   {"levels": rows, "finished": done, "total": len(rows)}, warnings,
                   next=None if not problems else
                   "Open each failing result's _failure capture and events.jsonl; fix the level "
                   "or the route, then forjia play run again.")
