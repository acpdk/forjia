"""What was heard in the bot runs of the game. Not a command."""

from __future__ import annotations

import json
from pathlib import Path

from sound_map import KEEP, InputError, stem, takes_of

START_WITHIN_S = 3.0  # music must start this soon after a state begins; common practice
GAP_S = 3.0  # music stopped this long inside a non-silent state is a gap; common practice


def read_logs(paths: list[Path]) -> tuple[dict[str, list[dict]], set[str]]:
    """The events of each run, and the runs played on the fast clock."""
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            files.append(path)
        else:
            raise InputError(f"bot log not found: {path}")
    if not files:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = {}
    fast: set[str] = set()
    for file in files:
        on_fast_clock = fast_clock(file)
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except ValueError as exc:
                raise InputError(f"{file}:{number}: not JSON: {exc}") from exc
            if isinstance(event, dict) and isinstance(event.get("t"), (int, float)):
                name = f"{file}:{event.get('run', '')}"
                runs.setdefault(name, []).append(event)
                fast |= {name} if on_fast_clock else set()
    return runs, fast


def fast_clock(log: Path) -> bool:
    """The run played faster than real time, so its seconds say nothing about its music."""
    try:
        clock = json.loads((log.parent / "result.json").read_text(encoding="utf-8")).get("clock")
    except (OSError, ValueError, AttributeError):
        return False  # a harness of the game's own: its log is in real time
    return isinstance(clock, dict) and clock.get("pace") == "fast"


def one_run(name: str, events: list[dict], by_state: dict[str, dict], only: str | None,
            late: set[str] | None = None) -> tuple[list[str], set[str], set[str]]:
    """Problems, states visited and sounds heard in one bot run. With `late`, a run on the fast
    clock, a state whose music looks late, stopped or wrong is added there: no problem yet."""
    problems: list[str] = []
    visited: set[str] = set()
    fired: set[str] = set()
    now = {"state": None, "entered": 0.0, "playing": None, "quiet": None, "started": False}

    def cue() -> str | None:
        return None if only == "sfx" else by_state.get(now["state"], {}).get("music")

    def close(at: float) -> None:
        if not cue():
            return
        if late is not None:
            quiet = now["entered"] if not now["started"] else now["quiet"]
            if quiet is not None and at - quiet > min(START_WITHIN_S, GAP_S):
                late.add(now["state"])
            return
        if not now["started"] and at - now["entered"] > START_WITHIN_S:
            problems.append(f"{name}: state {now['state']} had no music for "
                            f"{at - now['entered']:.1f} s after it began")
        elif now["started"] and now["quiet"] is not None and at - now["quiet"] > GAP_S:
            problems.append(f"{name}: music stopped in state {now['state']} for "
                            f"{at - now['quiet']:.1f} s")

    for event in sorted(events, key=lambda e: e["t"]):
        kind, t = event.get("event"), float(event["t"])
        if kind == "state":
            close(t)
            now["state"], now["entered"] = str(event.get("state")), t
            visited.add(now["state"])
            now["started"] = bool(cue() and now["playing"] and
                                  (cue() == KEEP or stem(now["playing"]) == stem(cue())))
            now["quiet"] = None if now["started"] else t
        elif kind == "audio" and event.get("kind") == "music":
            if not event.get("playing", True):
                if now["playing"] or now["quiet"] is None:  # told twice, it stopped once
                    now["quiet"] = t
                now["playing"] = None
                continue
            now["playing"] = str(event.get("file", ""))
            if not cue():
                continue
            if cue() != KEEP and stem(now["playing"]) != stem(cue()):
                if late is None:
                    problems.append(f"{name}: state {now['state']} played {now['playing']}, "
                                    f"the map says {cue()}")
                else:  # it may be the cue of the state before, late
                    late.add(now["state"])
                continue
            close(t)
            now["started"], now["quiet"] = True, None
        elif kind == "audio" and event.get("kind") == "sfx":
            fired.add(stem(event.get("file", "")))
    if events:
        close(max(float(e["t"]) for e in events))
    return problems, visited, fired


def play_problems(data: dict, runs: dict[str, list[dict]], only: str | None,
                  fast_runs: frozenset[str] | set[str] = frozenset()) -> list[str]:
    by_state = {s["state"]: s for s in data["states"]}
    visited: set[str] = set()
    fired: set[str] = set()
    problems: list[str] = []
    late: set[str] = set()
    timed: set[str] = set()  # states that a run in real time visited
    for name, events in runs.items():
        fast = name in fast_runs
        found, seen, heard = one_run(name, events, by_state, only, late if fast else None)
        problems += found
        visited |= seen
        timed |= set() if fast else seen
        fired |= heard
    problems += [f"state {name}: only runs on the fast clock visited it, and they cannot time its "
                 'music; play it in a route with "sound": true' for name in sorted(late - timed)]
    if only != "sfx":
        problems += [f"state {name} was never visited by the bots; play the whole game "
                     "(title to ending) in the logs" for name in by_state if name not in visited]
    if only != "music":
        problems += [f"event {e['event']}: its sound {e['sound']} never played"
                     + (", and no variation of it" if len(takes_of(e)) > 1 else "")
                     for e in data["events"] if e.get("sound")
                     and not fired & {stem(f) for f in takes_of(e)}]
    return problems
