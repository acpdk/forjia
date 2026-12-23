#!/usr/bin/env python3
"""Walk a metroidvania world graph by ability stage: reachability, softlocks, ability order.

    gate_check.py world-graph.json [--max-save-distance 8] [--json]

The graph (see assets/world-graph.json) has `start`, `end`, `rooms` (list of ids),
`connections` ({from, to, requires: [abilities], one_way: bool}; two-way unless one_way),
`pickups` (room -> ability or key) and optional `saves` (room ids).

The walk starts with no abilities, reaches every room it can, collects pickups found there, and
repeats until nothing new is collected: each round is a stage. The check fails when:
- a room, a pickup or the end room is never reached;
- softlock: at some stage, a reachable room has no path (with that stage's abilities) back to
  the start and no path to a pickup not yet taken nor to the end;
- a connection or pickup names an unknown room.

Warning: a reachable room farther than --max-save-distance connections from every save room.
Prints the ability order (pickups per stage).
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections import deque
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("rooms"), list) \
            or not isinstance(data.get("connections"), list):
        raise InputError("the graph needs rooms and connections lists")
    rooms = set(data["rooms"])
    for key in ("start", "end"):
        if data.get(key) not in rooms:
            raise InputError(f"{key} must be one of the rooms")
    for conn in data["connections"]:
        if not isinstance(conn, dict) or conn.get("from") not in rooms \
                or conn.get("to") not in rooms:
            raise InputError(f"connection {conn} names an unknown room")
        if not isinstance(conn.get("requires", []), list):
            raise InputError("requires must be a list")
    pickups = data.get("pickups") or {}
    if not isinstance(pickups, dict) or any(room not in rooms for room in pickups):
        raise InputError("pickups must map known rooms to abilities")
    if any(room not in rooms for room in data.get("saves", [])):
        raise InputError("saves must be known rooms")
    return data


def edges(data: dict, abilities: set) -> dict[str, list[str]]:
    graph: dict[str, list[str]] = {room: [] for room in data["rooms"]}
    for conn in data["connections"]:
        if set(conn.get("requires", [])) <= abilities:
            graph[conn["from"]].append(conn["to"])
            if not conn.get("one_way"):
                graph[conn["to"]].append(conn["from"])
    return graph


def reach(graph: dict, start: str) -> dict[str, int]:
    dist, queue = {start: 0}, deque([start])
    while queue:
        node = queue.popleft()
        for nxt in graph[node]:
            if nxt not in dist:
                dist[nxt] = dist[node] + 1
                queue.append(nxt)
    return dist


def check(data: dict, max_save: int) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    pickups = data.get("pickups") or {}
    abilities: set = set()
    taken: set = set()
    stages = []
    reached: set = set()
    softlocked: set = set()
    while True:
        graph = edges(data, abilities)
        here = set(reach(graph, data["start"]))
        reached |= here
        targets = {data["start"], data["end"]} | {r for r in pickups if r not in taken}
        for room in sorted(here):
            if room in softlocked:
                continue
            if not targets & set(reach(graph, room)):
                softlocked.add(room)
                problems.append(f"softlock: from {room} with {sorted(abilities) or 'nothing'} "
                                "there is no way back or forward")
        new = sorted(r for r in here if r in pickups and r not in taken)
        if not new:
            break
        stages.append([pickups[r] for r in new])
        taken |= set(new)
        abilities |= {pickups[r] for r in new}
    for room in data["rooms"]:
        if room not in reached:
            problems.append(f"room {room} is never reached")
    for room, item in pickups.items():
        if room not in taken:
            problems.append(f"pickup {item} in {room} is never reached")
    if data["end"] not in reached:
        problems.append(f"end room {data['end']} is never reached")
    saves = data.get("saves", [])
    if saves:
        final = edges(data, abilities)
        nearest: dict[str, int] = {}
        for save in saves:
            for room, d in reach(final, save).items():
                nearest[room] = min(d, nearest.get(room, d))
        far = sorted(r for r in reached if nearest.get(r, max_save + 1) > max_save)
        if far:
            warnings.append(f"{len(far)} room(s) more than {max_save} connections from a save, "
                            f"first {far[0]}")
    return {"ability_order": stages, "rooms_reached": len(reached),
            "rooms": len(data["rooms"])}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a metroidvania world graph.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("graph", help="world-graph.json")
    parser.add_argument("--max-save-distance", type=int, default=8)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.graph)), args.max_save_distance)
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Every room is reachable and nothing traps the player." if ok
                   else f"{len(problems)} world graph problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for i, stage in enumerate(data.get("ability_order", []), 1):
            print(f"  stage {i}: {', '.join(stage)}")
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
