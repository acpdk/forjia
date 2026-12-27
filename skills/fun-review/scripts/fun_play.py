"""Bot logs measured against the play rules, and the review file they start."""

from __future__ import annotations

import hashlib
import itertools
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from fun_files import MAX_BYTES, InputError, number
from fun_rules import DIMENSIONS, RULES, caps_for

# Measures every round must have, and the bot log event each one needs.
REQUIRED_MEASURES = {"seconds_to_first_action": "action", "seconds_to_first_success": "success",
                     "longest_quiet_seconds": "run_start and run_end"}
SPIKE_FACTOR = 3.0
SPIKE_MIN_FAILS = 5
MEANINGFUL = ("success", "fail", "choice")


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
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        for line_no, line in enumerate(content.splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{line_no}: not JSON ({exc})") from exc
            if not isinstance(event, dict) or not number(event.get("t")):
                raise InputError(f"{path}:{line_no}: event needs a numeric t")
            runs[f"{path}:{event.get('run', '?')}"].append(event)
    for events in runs.values():
        events.sort(key=lambda e: e["t"])
    return runs


def run_measures(events: list[dict]) -> dict:
    start = next((e["t"] for e in events if e.get("event") == "run_start"), events[0]["t"])
    end = next((e["t"] for e in reversed(events) if e.get("event") == "run_end"),
               events[-1]["t"])
    kinds = [e.get("event") for e in events]
    first_action = next((e["t"] - start for e in events if e.get("event") == "action"), None)
    first_success = next((e["t"] - start for e in events if e.get("event") == "success"), None)
    marks = [start] + [e["t"] for e in events if e.get("event") in MEANINGFUL] + [end]
    quiet = max((b - a for a, b in itertools.pairwise(marks)), default=0.0)
    streak = best = 0
    last = None
    for e in events:
        if e.get("event") != "success":
            continue
        key = (e.get("what"), e.get("room"))
        streak = streak + 1 if key == last else 1
        last = key
        best = max(best, streak)
    retries = []
    for i, e in enumerate(events):
        if e.get("event") != "fail":
            continue
        nxt = next((n["t"] for n in events[i + 1:] if n.get("event") == "action"), None)
        if nxt is not None:
            retries.append(nxt - e["t"])
    return {"seconds_to_first_action": first_action, "seconds_to_first_success": first_success,
            "longest_quiet_seconds": round(quiet, 2), "same_success_streak": best,
            "seconds_fail_to_play": statistics.median(retries) if retries else None,
            "fails": kinds.count("fail"), "successes": kinds.count("success")}


def spike_rooms(runs: dict[str, list[dict]]) -> list[str]:
    fails = Counter(e["room"] for events in runs.values() for e in events
                    if e.get("event") == "fail" and isinstance(e.get("room"), str))
    if len(fails) < 2:
        return []
    middle = statistics.median(fails.values())
    return sorted(room for room, n in fails.items()
                  if n >= SPIKE_MIN_FAILS and n >= SPIKE_FACTOR * middle)


def median_of(per_run: list[dict], key: str):
    values = [m[key] for m in per_run if m[key] is not None]
    return round(statistics.median(values), 2) if values else None


def play(args) -> tuple[bool, str, dict, list[str]]:
    runs = read_events(args.logs)
    per_run = [run_measures(events) for events in runs.values()]
    measures = {key: median_of(per_run, key) for key in
                ("seconds_to_first_action", "seconds_to_first_success",
                 "longest_quiet_seconds", "same_success_streak", "seconds_fail_to_play")}
    spikes = spike_rooms(runs)
    measures["spike_rooms"] = len(spikes)
    measures["runs"] = len(runs)
    problems, warnings, failed = [], [], []
    for rule in RULES:
        value = measures[rule["measure"]]
        if value is None:
            if rule["measure"] in REQUIRED_MEASURES:
                problems.append(f"{rule['id']}: not measured; the harness must log "
                                f"{REQUIRED_MEASURES[rule['measure']]} events")
                failed.append(rule["id"])
            else:
                warnings.append(f"{rule['id']}: not measured in these logs")
            continue
        if value > rule["max"]:
            extra = f" ({', '.join(spikes)})" if rule["id"] == "difficulty_spike" else ""
            problems.append(f"{rule['id']}: {rule['measure']} is {value:g}, limit "
                            f"{rule['max']:g}{extra}; {rule['why']}; lessons: "
                            f"{', '.join(rule['lessons'])}")
            failed.append(rule["id"])
    data = {"measures": measures, "spike_rooms": spikes, "failed_rules": failed,
            "problems": problems}
    if args.out:
        write_review(Path(args.out), args.logs, sorted(runs.values(), key=repr), measures, failed)
        data["review"] = args.out
    ok = not problems
    summary = (f"{len(runs)} run(s) meet every play rule" if ok
               else f"{len(problems)} play rule(s) failed over {len(runs)} run(s)")
    return ok, summary, data, warnings


def write_review(out: Path, logs: list[str], runs: list[list[dict]], measures: dict,
                 failed: list[str]) -> None:
    old = {}
    if out.is_file():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            old = {}
    # A score belongs to the play it judged: another play starts with no scores and no reviewer.
    played = hashlib.sha256(json.dumps(runs, sort_keys=True).encode()).hexdigest()
    old = old if isinstance(old, dict) and old.get("play_sha256") == played else {}
    old_scores = old.get("scores") if isinstance(old.get("scores"), dict) else {}
    blank = {"score": None, "evidence": "", "gap": "", "lessons": []}
    scores = {d: old_scores[d] if isinstance(old_scores.get(d), dict) else dict(blank)
              for d in DIMENSIONS}
    review = {"reviewer": old.get("reviewer", ""), "logs": [str(p) for p in logs],
              "play_sha256": played,
              "measures": measures, "failed_rules": failed, "caps": caps_for(failed),
              "scores": scores}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
