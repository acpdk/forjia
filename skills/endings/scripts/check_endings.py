#!/usr/bin/env python3
"""Check that every ending is reachable and tied to choices the game records.

Reads the story graph JSON shared with `forjia review narrative-graph`, extended with flags:

    {"start": "intro",
     "nodes": [{"id": "intro"},
               {"id": "spare", "sets": ["spared_rival"]},
               {"id": "ending_mercy", "ending": true, "requires": ["spared_rival"]}],
     "edges": [["intro", "spare"], ["spare", "ending_mercy"]]}

`sets` lists flags recorded when the player enters a node; `requires` lists flags that must be
set before the node can be entered. A flag written `!flag` requires the flag to be absent.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections import deque
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_STATES = 200_000


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or "start" not in data or "nodes" not in data:
        raise InputError("The graph needs start, nodes and edges.")
    nodes = {}
    for node in data["nodes"]:
        if "id" not in node:
            raise InputError(f"Node without id: {node}")
        nodes[str(node["id"])] = {
            "ending": bool(node.get("ending")),
            "sets": [str(f) for f in node.get("sets", [])],
            "requires": [str(f) for f in node.get("requires", [])],
        }
    edges: dict[str, list[str]] = {n: [] for n in nodes}
    for pair in data.get("edges", []):
        a, b = str(pair[0]), str(pair[1])
        if a not in nodes or b not in nodes:
            raise InputError(f"Edge {a} -> {b} uses an unknown node.")
        edges[a].append(b)
    if str(data["start"]) not in nodes:
        raise InputError(f"Start node '{data['start']}' does not exist.")
    return {"start": str(data["start"]), "nodes": nodes, "edges": edges}


def allowed(requires: list[str], flags: frozenset[str]) -> bool:
    for flag in requires:
        if flag.startswith("!"):
            if flag[1:] in flags:
                return False
        elif flag not in flags:
            return False
    return True


def explore(graph: dict) -> tuple[dict[str, list[frozenset[str]]], bool]:
    """Every (node, flags) state the player can reach; True when the search was cut short."""
    nodes, edges = graph["nodes"], graph["edges"]
    start = graph["start"]
    first = (start, frozenset(nodes[start]["sets"]))
    seen = {first}
    queue = deque([first])
    while queue:
        node, flags = queue.popleft()
        for nxt in edges[node]:
            if not allowed(nodes[nxt]["requires"], flags):
                continue
            state = (nxt, flags | frozenset(nodes[nxt]["sets"]))
            if state not in seen:
                if len(seen) >= MAX_STATES:
                    return _group(seen), True
                seen.add(state)
                queue.append(state)
    return _group(seen), False


def _group(states: set) -> dict[str, list[frozenset[str]]]:
    grouped: dict[str, list[frozenset[str]]] = {}
    for node, flags in states:
        grouped.setdefault(node, []).append(flags)
    return grouped


def analyse(graph: dict) -> tuple[list[str], list[str], dict]:
    nodes = graph["nodes"]
    endings = sorted(n for n, v in nodes.items() if v["ending"])
    problems, warnings = [], []
    if not endings:
        return ["the graph has no ending"], [], {"endings": []}
    reached, truncated = explore(graph)
    if truncated:
        warnings.append(f"stopped after {MAX_STATES} states; split the graph into acts")
    set_anywhere = {f for v in nodes.values() for f in v["sets"]}
    for ending in endings:
        if ending not in reached:
            problems.append(f"ending '{ending}' cannot be reached with its required flags")
        for flag in nodes[ending]["requires"]:
            if flag.lstrip("!") not in set_anywhere:
                problems.append(f"ending '{ending}' requires '{flag}' but no node sets it")
    if len(endings) > 1:
        for ending in endings:
            if not nodes[ending]["requires"]:
                problems.append(f"ending '{ending}' is not tied to any recorded choice "
                                "(add requires)")
        signatures: dict[tuple, str] = {}
        for ending in endings:
            key = tuple(sorted(nodes[ending]["requires"]))
            if key and key in signatures:
                problems.append(f"endings '{signatures[key]}' and '{ending}' require the same "
                                "flags, so the player's choices cannot tell them apart")
            signatures.setdefault(key, ending)
    stats = {"endings": endings, "reached_states": sum(len(v) for v in reached.values()),
             "flags": sorted(set_anywhere)}
    return problems, warnings, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that every ending is reachable and tied to recorded choices.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("graph", help="story graph JSON (start, nodes, edges, sets, requires)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, stats = analyse(load(Path(args.graph)))
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{len(stats['endings'])} ending(s), all reachable and tied to choices."
               if ok else f"{len(problems)} ending problem(s).")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, warnings, 0 if ok else 1)


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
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
