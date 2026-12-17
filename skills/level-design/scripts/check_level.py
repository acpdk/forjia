#!/usr/bin/env python3
"""Check a level spec: reachability with keys in order, soft-locks, pacing, teaching, metrics.

Reads the JSON written from assets/level-spec.json:
- rooms with exits (one-way; write both directions for a normal door), `needs` on an exit and
  `grants` on a room (a key or ability, never consumed);
- beats in play order with type (teach, develop, twist, test, combat, rest, story, explore,
  climax), intensity 0..1 and the mechanic they use;
- traversals (gap or ledge sizes) checked against the measured jump metrics.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BEAT_TYPES = {"teach", "develop", "twist", "test", "combat", "rest", "story", "explore",
              "climax"}
PRESSURE = {"test", "combat", "climax"}
MAX_STATES = 100_000


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    for key in ("start", "goal", "rooms"):
        if key not in spec:
            raise InputError(f"The level spec needs '{key}'.")
    rooms = spec["rooms"]
    for name in (spec["start"], spec["goal"]):
        if name not in rooms:
            raise InputError(f"Room '{name}' is not defined in rooms.")
    for name, room in rooms.items():
        for exit_ in room.get("exits", []):
            if exit_.get("to") not in rooms:
                raise InputError(f"Room '{name}' has an exit to unknown room '{exit_.get('to')}'.")
    return spec


def _grants(room: dict) -> list[str]:
    value = room.get("grants") or []
    return [value] if isinstance(value, str) else list(value)


def successors(rooms: dict, state: tuple[str, frozenset]) -> list[tuple[str, frozenset]]:
    room, keys = state
    out = []
    for exit_ in rooms[room].get("exits", []):
        need = exit_.get("needs")
        if need is None or need in keys:
            target = exit_["to"]
            out.append((target, keys | frozenset(_grants(rooms[target]))))
    return out


def explore(rooms: dict, start: str) -> set[tuple[str, frozenset]]:
    first = (start, frozenset(_grants(rooms[start])))
    seen, queue = {first}, deque([first])
    while queue and len(seen) < MAX_STATES:
        for nxt in successors(rooms, queue.popleft()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def can_reach_goal(states: set, rooms: dict, goal: str) -> set:
    """States from which the goal can still be reached (backward fixpoint over `states`)."""
    good = {s for s in states if s[0] == goal}
    changed = True
    while changed:
        changed = False
        for state in states - good:
            if any(n in good for n in successors(rooms, state)):
                good.add(state)
                changed = True
    return good


def check_graph(spec: dict) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    rooms, goal = spec["rooms"], spec["goal"]
    states = explore(rooms, spec["start"])
    if len(states) >= MAX_STATES:
        warnings.append("state search stopped early; split the level into sections")
    reached_rooms = {s[0] for s in states}
    if goal not in reached_rooms:
        problems.append(f"goal '{goal}' cannot be reached from '{spec['start']}' with the keys "
                        "and abilities the level grants")
    else:
        good = can_reach_goal(states, rooms, goal)
        stuck = sorted({s[0] for s in states - good})
        for room in stuck:
            problems.append(f"soft-lock: a player can reach '{room}' in a state from which the "
                            "goal is unreachable (one-way drop or key behind its own door)")
    for room in sorted(set(rooms) - reached_rooms):
        warnings.append(f"room '{room}' is never reachable")
    return problems, warnings, {"rooms": len(rooms), "reachable_rooms": len(reached_rooms),
                                "states": len(states)}


def check_beats(beats: list[dict], rooms: dict, high: float, max_run: int) -> tuple[list, list]:
    problems, warnings = [], []
    if not beats:
        return problems, ["no beats listed; pacing and teaching were not checked"]
    if beats[0].get("type") != "teach":
        problems.append(f"the level opens with a '{beats[0].get('type')}' beat, not a teach beat")
    run, taught, uses = 0, set(), {}
    for index, beat in enumerate(beats):
        kind, room = beat.get("type"), beat.get("room")
        if kind not in BEAT_TYPES:
            problems.append(f"beat {index + 1}: unknown type '{kind}'")
        if room is not None and room not in rooms:
            problems.append(f"beat {index + 1}: unknown room '{room}'")
        intensity = float(beat.get("intensity", 0))
        if not 0 <= intensity <= 1:
            problems.append(f"beat {index + 1}: intensity {intensity} is outside 0..1")
        run = run + 1 if intensity >= high else 0
        if run > max_run:
            problems.append(f"beat {index + 1} ({room}): {run} high-intensity beats in a row; "
                            "add a rest")
        if kind == "climax" and (index == 0 or beats[index - 1].get("type") != "rest"):
            problems.append(f"beat {index + 1} ({room}): no rest beat right before the climax")
        mechanic = beat.get("mechanic")
        if mechanic:
            uses.setdefault(mechanic, []).append(kind)
            if kind == "teach":
                taught.add(mechanic)
            elif kind in PRESSURE and mechanic not in taught:
                problems.append(f"beat {index + 1}: '{mechanic}' is tested before it is taught "
                                "in a safe space")
    for mechanic, kinds in uses.items():
        if "teach" in kinds and not set(kinds) & {"develop", "twist", "test", "combat", "climax"}:
            warnings.append(f"'{mechanic}' is taught but never developed, twisted or tested")
    climaxes = [float(b.get("intensity", 0)) for b in beats if b.get("type") == "climax"]
    if climaxes and max(climaxes) < max(float(b.get("intensity", 0)) for b in beats):
        warnings.append("a non-climax beat is more intense than the climax")
    return problems, warnings


def check_metrics(spec: dict, required_ratio: float, optional_ratio: float) -> tuple[list, list]:
    problems, warnings = [], []
    metrics = spec.get("metrics") or {}
    traversals = spec.get("traversals") or []
    if traversals and not metrics.get("measured"):
        warnings.append("metrics are not marked measured; measure the real controller")
    limits = {"gap": metrics.get("jump_reach"), "ledge": metrics.get("jump_height")}
    for item in traversals:
        kind, size = item.get("kind"), float(item.get("size", 0))
        limit = limits.get(kind)
        if limit is None:
            problems.append(f"traversal in '{item.get('room')}': no metric for kind '{kind}'")
            continue
        ratio = required_ratio if item.get("required", True) else optional_ratio
        if size > limit * ratio:
            label = "required" if item.get("required", True) else "optional"
            problems.append(f"{label} {kind} of {size:g} in '{item.get('room')}' exceeds "
                            f"{ratio:g} x measured {limit:g}")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="level spec JSON")
    parser.add_argument("--high", type=float, default=0.7, help="high-intensity threshold")
    parser.add_argument("--max-high-run", type=int, default=2,
                        help="high-intensity beats allowed in a row")
    parser.add_argument("--required-ratio", type=float, default=0.7,
                        help="largest required gap as a share of measured reach")
    parser.add_argument("--optional-ratio", type=float, default=0.95,
                        help="largest optional gap as a share of measured reach")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        spec = load(Path(args.path))
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    problems, warnings, data = check_graph(spec)
    p, w = check_beats(spec.get("beats") or [], spec["rooms"], args.high, args.max_high_run)
    problems += p
    warnings += w
    p, w = check_metrics(spec, args.required_ratio, args.optional_ratio)
    problems += p
    warnings += w
    ok = not problems
    summary = ("Level passes: goal reachable, no soft-locks, pacing and metrics in range."
               if ok else f"{len(problems)} level problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
