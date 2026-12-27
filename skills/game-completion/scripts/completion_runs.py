"""Whether a bot run reached an ending of the game. Not a command."""

from __future__ import annotations

import json
from pathlib import Path

from completion_files import InputError, read_json, read_object, text
from completion_genres import asked
from completion_plan import ARC, CONTRACT, SMALL, plan_problems

RUNS = ".forjia/bot-runs"

# Seconds an ending stays before the next screen: shorter is a text flash. Common practice.
MIN_ENDING_S = {"jam": 3.0, "indie": 6.0, "aa": 10.0, "aaa": 10.0}
PROVING = ("scripted", "explore")  # as `forjia play check`: other policies measure, not prove
GAME_LEVEL = "game"


def clean_runs(folders: list[Path]) -> list[dict]:
    """Bot runs with their events, leaving out runs that used cheats or logged errors."""
    found = []
    for folder in folders:
        for file in sorted(folder.rglob("result.json")) if folder.is_dir() else []:
            result = read_json(file)
            log = file.with_name("events.jsonl")
            if not isinstance(result, dict) or result.get("cheats") or \
                    result.get("log_errors") or not log.is_file():
                continue
            events = []
            for number, line in enumerate(log.read_text(encoding="utf-8").splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                    event["t"] = float(event["t"])
                except (ValueError, KeyError, TypeError) as exc:
                    raise InputError(f"{log}:{number}: not a bot log event ({exc})") from exc
                events.append(event)
            events.sort(key=lambda e: e["t"])
            found.append({"file": str(file), "result": result, "events": events})
    return found


def after(events: list[dict], start: int, kind: str, key: str, value) -> int | None:
    """Index of the first such event past start."""
    return next((i for i in range(start + 1, len(events)) if events[i].get("event") == kind
                 and events[i].get(key) == value), None)


def ending_run(events: list[dict], contract: dict, ending: dict, min_s: float) -> tuple[int, str]:
    """How far one run got towards an ending: (steps passed, what it missed; "" when all)."""
    here = after(events, -1, "state", "state", contract["starts_at"])
    if here is None:
        return 0, f"it never was in the state {contract['starts_at']!r}"
    passed = 1
    for name in ARC:
        step = contract["arc"][name]["at"]
        found = after(events, here, "progress", "id", step)
        if found is None:
            return passed, f"it never reached the {name} (progress {step!r}) after that"
        here, passed = found, passed + 1
    start = after(events, here, "ending", "id", ending["id"])
    if start is None:
        return passed, "the ending never started (no ending event after the climax)"
    end = after(events, start, "state", "state", ending["after"])
    if end is None:
        return passed + 1, f"after the ending it never reached the state {ending['after']!r}"
    stayed = events[end]["t"] - events[start]["t"]
    if stayed < min_s:
        return passed + 2, (f"the ending lasted {stayed:.1f} s before {ending['after']!r}; at "
                            f"least {min_s:g} s, or it is a flash and not an ending")
    return passed + 3, ""


def play_problems(root: Path, folders: list[Path] | None = None) -> list[str]:
    want = asked(root)
    broken = plan_problems(root, want)
    if broken:
        return [f"{CONTRACT}: {p}" for p in broken]
    contract = read_object(root / CONTRACT)
    runs = clean_runs(folders or [root / RUNS])
    if not runs:
        return ["no bot run without cheats or errors: play the game with `forjia play run`"]
    seen = {(e.get("event"), e.get("id")) for r in runs for e in r["events"]}
    states = {e.get("state") for r in runs for e in r["events"] if e.get("event") == "state"}
    if want["deliverable"] in SMALL:
        return [f"shows {item['id']!r} never worked in a bot run: no {{\"event\": \"shown\", "
                f"\"id\": \"{item['id']}\"}} logged" for item in contract["shows"]
                if ("shown", item["id"]) not in seen]
    problems = []
    whole = [r for r in runs if r["result"].get("level") == GAME_LEVEL
             and r["result"].get("policy") in PROVING and r["result"].get("passed")
             and r["result"].get("outcome") == "win"]
    if not whole:
        problems.append("no passing run of the route whose level is 'game' (from the title to "
                        "the ending)")
    for ending in contract["endings"] if whole else []:
        if ending["kind"] == "lose":
            if ("ending", ending["id"]) not in seen:
                problems.append(f"ending {ending['id']!r} never reached")
            continue
        tries = [ending_run(r["events"], contract, ending, MIN_ENDING_S[want["scope"]])
                 for r in whole]
        if all(missed for _, missed in tries):
            problems.append(f"ending {ending['id']!r} never played from start to end; the "
                            f"closest run: {max(tries)[1]}")
    lose = contract["lose"]
    if not text(lose.get("none")) and lose["screen"] not in states:
        problems.append(f"no bot run lost: the state {lose['screen']!r} was never reached")
    for piece in contract["pieces"]:
        if text(piece.get("how")) and ("piece", piece["id"]) not in seen:
            problems.append(f"piece {piece['id']!r} never happened in play: no {{\"event\": "
                            f"\"piece\", \"id\": \"{piece['id']}\"}} logged ({piece['how']})")
    return problems
