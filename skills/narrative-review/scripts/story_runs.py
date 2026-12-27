"""How the story reached the player in the bot runs of the game. Not a command."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from cold_text import InputError

PACE_WPM = 180  # dialogue-writing: the upper end of the BBC subtitle guideline
MAX_PACE_WPM = 250  # readers average 200 to 250 (visual-novel); faster is skipping
MAX_BYTES = 50_000_000


def read_events(paths: list[str]) -> dict[str, list[dict]]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            found.append(path)
        else:
            raise InputError(f"not found: {path}")
    if not found:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = defaultdict(list)
    for path in found:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 50 MB")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{number}: not JSON ({exc})") from exc
            t = event.get("t") if isinstance(event, dict) else None
            if isinstance(t, bool) or not isinstance(t, int | float):
                raise InputError(f"{path}:{number}: event needs a numeric t")
            runs[f"{path}:{event.get('run', '?')}"].append(event)
    for events in runs.values():
        events.sort(key=lambda e: e["t"])
    return runs


def play_run(name: str, events: list[dict], args) -> tuple[list[str], dict]:
    problems = []
    last_heard: dict[str, float] = {}
    repeats = 0
    for event in events:
        if event.get("event") != "line" or not event.get("id"):
            continue
        line_id, t = str(event["id"]), float(event["t"])
        if line_id in last_heard and t - last_heard[line_id] < args.repeat_window:
            repeats += 1
            if repeats <= 5:
                problems.append(f"{name}: line {line_id} repeated after "
                                f"{t - last_heard[line_id]:.0f}s (window "
                                f"{args.repeat_window:g}s)")
        last_heard[line_id] = t
    start, end = float(events[0]["t"]), float(events[-1]["t"])
    control, since, longest, without = True, start, 0.0, 0.0
    active: set[str] = set()
    idle_since: float | None = start  # in control with no active objective since this time
    longest_idle = 0.0
    for event in events:
        t, kind = float(event["t"]), event.get("event")
        if kind == "control":
            player = bool(event.get("player"))
            if not control and player:
                without += t - since
                longest = max(longest, t - since)
            if control and not player:
                since = t
            control = player
        elif kind == "objective":
            objective = str(event.get("id"))
            text = str(event.get("text") or "")
            if event.get("state") == "active":
                active.add(objective)
                if not text:
                    problems.append(f"{name}: objective {objective} shown with no text")
                elif len(text) > args.max_objective_chars:
                    problems.append(f"{name}: objective {objective} text has {len(text)} "
                                    f"characters (max {args.max_objective_chars})")
            elif event.get("state") in ("done", "failed", "removed"):
                active.discard(objective)
        idle = control and not active
        if idle and idle_since is None:
            idle_since = t
        elif not idle and idle_since is not None:
            longest_idle = max(longest_idle, t - idle_since)
            idle_since = None
    if not control:
        without += end - since
        longest = max(longest, end - since)
    if idle_since is not None:
        longest_idle = max(longest_idle, end - idle_since)
    duration = max(end - start, 1e-9)
    if longest > args.max_no_control:
        problems.append(f"{name}: {longest:.0f}s without player control (max "
                        f"{args.max_no_control:g}s); split the scene with a playable beat")
    if without / duration > args.max_no_control_share:
        problems.append(f"{name}: {100 * without / duration:.0f}% of the run without control "
                        f"(max {100 * args.max_no_control_share:.0f}%)")
    if longest_idle > args.max_no_objective:
        problems.append(f"{name}: {longest_idle:.0f}s in control with no active objective (max "
                        f"{args.max_no_objective:g}s)")
    lines = sum(1 for e in events if e.get("event") == "line")
    paces = [e["wpm"] for e in events if e.get("event") == "pace"
             and isinstance(e.get("wpm"), (int, float)) and not isinstance(e["wpm"], bool)]
    if paces and max(paces) > MAX_PACE_WPM:
        problems.append(f"{name}: the bot read at {max(paces):g} words per minute; nobody reads "
                        f"over {MAX_PACE_WPM}, so its times are not a player's: play at {PACE_WPM}")
    return problems, {"lines_heard": lines, "reading_wpm": max(paces, default=None),
                      "repeats": repeats,
                      "longest_no_control_s": round(longest, 1),
                      "no_control_share": round(without / duration, 3),
                      "longest_no_objective_s": round(longest_idle, 1)}


def play(args) -> tuple[bool, str, dict, list[str]]:
    runs = read_events(args.logs)
    problems, per_run = [], {}
    for name, events in sorted(runs.items()):
        run_problems, stats = play_run(name, events, args)
        problems += run_problems
        per_run[name] = stats
    if not any(s["lines_heard"] for s in per_run.values()):
        problems.append("no line events in the logs; the harness must log every line it plays "
                        "(playthrough-bot bridge)")
    silent = [name for name, s in per_run.items() if s["lines_heard"] and not s["reading_wpm"]]
    warnings = [f"{name}: no reading pace in the log, so its times without control may be those of "
                f"a bot that skips text: log {{\"event\": \"pace\", \"wpm\": {PACE_WPM}}} and keep "
                "every line on screen that long" for name in silent]
    pace = max((s["reading_wpm"] for s in per_run.values() if s["reading_wpm"]), default=None)
    ok = not problems
    read_at = f"{pace:g} words per minute" if pace and not silent else "an unknown pace"
    summary = (f"{len(runs)} run(s): no repeated lines, control and objectives within limits, "
               f"read at {read_at}"
               if ok else f"{len(problems)} problem(s) in play")
    return ok, summary, {"runs": per_run, "problems": problems}, warnings
