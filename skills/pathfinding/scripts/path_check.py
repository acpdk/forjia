#!/usr/bin/env python3
"""Check a level map's paths: A* between every start and goal, flow-field reachability.

    path_check.py level.txt [--diagonal | --four] [--max-expanded N] [--json]

The map is text, one row per line: `#` blocked, `.` floor (cost 1), `~` costly floor
(cost 3), `=` road (cost 0.5), `S` a start and `G` a goal (both floor). Moves are 8-direction
by default without cutting corners past blocked cells (`--four` for 4-direction). A* uses the
octile (or Manhattan) distance scaled by the cheapest cell cost, so it stays optimal.

The check fails when:
- the map has no start or no goal;
- a start cannot reach a goal;
- an A* search expands more nodes than --max-expanded (the search is too slow for one frame;
  time-slice it, use a hierarchy or a flow field).

Warnings: floor cells that no goal can reach (islands, often a level bug). Reported: path cost
and nodes expanded per pair, the flow-field cell count reachable from the goals.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COSTS = {".": 1.0, "S": 1.0, "G": 1.0, "~": 3.0, "=": 0.5}
MAX_CELLS = 4_000_000


class InputError(Exception):
    pass


def load(path: Path) -> list[str]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    rows = [line.rstrip("\n\r") for line in path.read_text(encoding="utf-8").splitlines()]
    rows = [r for r in rows if r]
    if not rows:
        raise InputError("the map is empty")
    width = max(len(r) for r in rows)
    if width * len(rows) > MAX_CELLS:
        raise InputError("the map is too large for this check")
    rows = [r.ljust(width, "#") for r in rows]
    bad = {c for r in rows for c in r} - set(COSTS) - {"#"}
    if bad:
        raise InputError(f"unknown map characters: {''.join(sorted(bad))}")
    return rows


def neighbours(rows, x, y, diagonal):
    height, width = len(rows), len(rows[0])
    steps = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    for dx, dy in steps:
        nx, ny = x + dx, y + dy
        if not (0 <= nx < width and 0 <= ny < height) or rows[ny][nx] == "#":
            continue
        if dx and dy and (rows[y][nx] == "#" or rows[ny][x] == "#"):
            continue  # no corner cutting
        length = math.sqrt(2) if dx and dy else 1.0
        yield nx, ny, length * COSTS[rows[ny][nx]]


def heuristic(a, b, diagonal, scale):
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    if diagonal:
        return scale * (max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy))
    return scale * (dx + dy)


def astar(rows, start, goal, diagonal, scale):
    best = {start: 0.0}
    frontier = [(heuristic(start, goal, diagonal, scale), 0.0, start)]
    expanded = 0
    closed = set()
    while frontier:
        _, cost, node = heapq.heappop(frontier)
        if node in closed:
            continue
        closed.add(node)
        expanded += 1
        if node == goal:
            return cost, expanded
        for nx, ny, step in neighbours(rows, *node, diagonal):
            new = cost + step
            if new < best.get((nx, ny), math.inf):
                best[(nx, ny)] = new
                heapq.heappush(frontier,
                               (new + heuristic((nx, ny), goal, diagonal, scale), new, (nx, ny)))
    return None, expanded


def flow_field(rows, goals, diagonal) -> dict:
    """Dijkstra from every goal at once: the integration field of a flow field."""
    dist = {g: 0.0 for g in goals}
    frontier = [(0.0, g) for g in goals]
    while frontier:
        cost, node = heapq.heappop(frontier)
        if cost > dist.get(node, math.inf):
            continue
        for nx, ny, step in neighbours(rows, *node, diagonal):
            new = cost + step
            if new < dist.get((nx, ny), math.inf):
                dist[(nx, ny)] = new
                heapq.heappush(frontier, (new, (nx, ny)))
    return dist


def check(rows, diagonal, max_expanded) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    cells = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r)]
    starts = [p for p in cells if rows[p[1]][p[0]] == "S"]
    goals = [p for p in cells if rows[p[1]][p[0]] == "G"]
    if not starts or not goals:
        raise InputError("the map needs at least one S and one G")
    scale = min(COSTS[rows[y][x]] for x, y in cells if rows[y][x] != "#")
    pairs = []
    for s in starts:
        for g in goals:
            cost, expanded = astar(rows, s, g, diagonal, scale)
            pairs.append({"start": list(s), "goal": list(g),
                          "cost": None if cost is None else round(cost, 2),
                          "expanded": expanded})
            if cost is None:
                problems.append(f"start {s} cannot reach goal {g}")
            elif max_expanded and expanded > max_expanded:
                problems.append(f"A* from {s} to {g} expands {expanded} nodes, over "
                                f"{max_expanded}")
    field = flow_field(rows, goals, diagonal)
    floor = [p for p in cells if rows[p[1]][p[0]] != "#"]
    islands = [p for p in floor if p not in field]
    if islands:
        warnings.append(f"{len(islands)} floor cell(s) cannot reach any goal, first at "
                        f"{islands[0]}")
    data = {"size": [len(rows[0]), len(rows)], "floor_cells": len(floor),
            "flow_reachable": len(field), "pairs": pairs}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check paths on a text level map.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("map", help="level map as text")
    parser.add_argument("--four", action="store_true", help="4-direction moves")
    parser.add_argument("--max-expanded", type=int, default=0,
                        help="fail when one search expands more nodes")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.map)), not args.four,
                                         args.max_expanded)
    except (InputError, OSError, UnicodeDecodeError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Every start reaches every goal ({len(data['pairs'])} pair(s))." if ok
                   else f"{len(problems)} pathfinding problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for pair in data.get("pairs", []):
            print(f"  {pair['start']} -> {pair['goal']}: cost {pair['cost']}, "
                  f"{pair['expanded']} expanded")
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
