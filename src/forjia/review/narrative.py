"""Narrative-graph gate: every node reachable, no dead ends, every ending reachable.

Input: YAML/JSON `{start, nodes: [{id, ending?}], edges: [[from, to], ...]}` or a compiled Ink
story (.json with inkVersion), where knots are nodes, diverts are edges and knots that reach
`end`/`done` are endings.
"""

from __future__ import annotations

from collections import deque
from pathlib import Path

from forjia import yamlio
from forjia.envelope import BadInput, Envelope, checked

INK_END_COMMANDS = {"end", "done"}
INK_START = "__start__"


def load_graph(path: Path) -> dict:
    data = yamlio.load(path)
    if isinstance(data, dict) and "inkVersion" in data:
        return ink_graph(data)
    if not isinstance(data, dict) or "nodes" not in data or "start" not in data:
        raise BadInput("Graph must have start, nodes and edges (or be compiled Ink JSON).")
    nodes = {n["id"]: bool(n.get("ending")) for n in data["nodes"]}
    edges = [(str(a), str(b)) for a, b in data.get("edges", [])]
    return {"start": data["start"], "nodes": nodes, "edges": edges}


def _ink_targets(value, found: set[str], ends: list[bool]) -> None:
    if isinstance(value, dict):
        for key in ("->", "c-0", "f()", "->t->"):
            target = value.get(key)
            if isinstance(target, str):
                found.add(target.split(".")[0])
        for item in value.values():
            _ink_targets(item, found, ends)
    elif isinstance(value, list):
        for item in value:
            _ink_targets(item, found, ends)
    elif isinstance(value, str) and value in INK_END_COMMANDS:
        ends.append(True)


def ink_graph(story: dict) -> dict:
    root = story.get("root", [])
    named = root[-1] if root and isinstance(root[-1], dict) else {}
    knots = {k: v for k, v in named.items() if not k.startswith("#") and k != "global decl"}
    nodes, edges = {INK_START: False}, []
    start_targets: set[str] = set()
    _ink_targets(root[:-1], start_targets, [])
    edges += [(INK_START, t) for t in start_targets if t in knots]
    for name, content in knots.items():
        targets: set[str] = set()
        ends: list[bool] = []
        _ink_targets(content, targets, ends)
        nodes[name] = bool(ends)
        edges += [(name, t) for t in targets if t in knots and t != name]
    return {"start": INK_START, "nodes": nodes, "edges": edges}


def _reachable(start: str, adjacency: dict[str, set[str]]) -> set[str]:
    seen, queue = {start}, deque([start])
    while queue:
        for nxt in adjacency.get(queue.popleft(), ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def analyse(graph: dict) -> tuple[list[str], dict]:
    nodes, start = graph["nodes"], graph["start"]
    problems = [f"edge {a} -> {b} uses an unknown node" for a, b in graph["edges"]
                if a not in nodes or b not in nodes]
    if start not in nodes:
        return [*problems, f"start node '{start}' does not exist"], {}
    forward: dict[str, set[str]] = {n: set() for n in nodes}
    backward: dict[str, set[str]] = {n: set() for n in nodes}
    for a, b in graph["edges"]:
        if a in nodes and b in nodes:
            forward[a].add(b)
            backward[b].add(a)
    reachable = _reachable(start, forward)
    endings = {n for n, is_end in nodes.items() if is_end}
    can_finish = set().union(*(_reachable(e, backward) for e in endings)) if endings else set()
    unreachable = sorted(set(nodes) - reachable)
    dead_ends = sorted(n for n in reachable if not forward[n] and n not in endings)
    traps = sorted(n for n in reachable - can_finish if n not in dead_ends)
    problems += [f"node '{n}' is unreachable from '{start}'" for n in unreachable]
    problems += [f"node '{n}' has no exit and is not an ending" for n in dead_ends]
    problems += [f"node '{n}' cannot reach any ending (loop with no way out)" for n in traps]
    if not endings:
        problems.append("the graph has no ending")
    problems += [f"ending '{e}' is unreachable" for e in sorted(endings - reachable)]
    stats = {"nodes": len(nodes), "edges": len(graph["edges"]), "endings": sorted(endings),
             "reachable": len(reachable)}
    return problems, stats


def gate(path: str) -> Envelope:
    graph = load_graph(Path(path))
    problems, stats = analyse(graph)
    return checked(problems, f"Story graph OK: {stats.get('nodes')} nodes, "
                   f"{len(stats.get('endings', []))} endings, all reachable.",
                   f"Story graph has {len(problems)} problem(s).", stats)
