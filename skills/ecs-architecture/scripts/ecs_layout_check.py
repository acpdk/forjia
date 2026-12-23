#!/usr/bin/env python3
"""Check an ECS table: component sizes, write conflicts within a phase, ordering cycles.

    ecs_layout_check.py ecs.json [--json]

The table (see assets/ecs.json) has `phases` (ordered names), `components` (name -> fields:
field name -> type) and `systems`, each with `name`, `phase`, `reads`, `writes` and optional
`after` (systems in the same phase that must run first).

Type sizes in bytes: bool, u8, i8 1; u16, i16, f16 2; u32, i32, f32 4; u64, i64, f64, entity 8;
vec2 8; vec3 12; vec4, quat 16; mat4 64; other types count 8 (a handle or pointer).
The check fails when:
- two systems in the same phase write the same component and neither is ordered after the
  other (through `after`, directly or by a chain): the result depends on scheduling;
- one system writes a component another system in the same phase reads, without an order;
- `after` forms a cycle or names a system outside the phase;
- a system names an unknown component or phase.

Warnings: a component over 64 bytes (more than one cache line: split hot and cold fields), a
component written but never read.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections import defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SIZES = {"bool": 1, "u8": 1, "i8": 1, "u16": 2, "i16": 2, "f16": 2, "u32": 4, "i32": 4,
         "f32": 4, "u64": 8, "i64": 8, "f64": 8, "entity": 8, "vec2": 8, "vec3": 12,
         "vec4": 16, "quat": 16, "mat4": 64}
CACHE_LINE = 64


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("components"), dict) \
            or not isinstance(data.get("systems"), list) or not isinstance(data.get("phases"),
                                                                          list):
        raise InputError("the table needs phases, components and systems")
    names = set()
    for system in data["systems"]:
        if not isinstance(system, dict) or not system.get("name"):
            raise InputError("each system needs a name")
        if system["name"] in names:
            raise InputError(f"system {system['name']} is listed twice")
        names.add(system["name"])
        for key in ("reads", "writes", "after"):
            if not isinstance(system.get(key, []), list):
                raise InputError(f"{system['name']}.{key} must be a list")
    for name, fields in data["components"].items():
        if not isinstance(fields, dict):
            raise InputError(f"component {name} needs a fields object")
    return data


def reachable(order: dict[str, list[str]], start: str) -> set[str]:
    seen, stack = set(), list(order.get(start, []))
    while stack:
        node = stack.pop()
        if node not in seen:
            seen.add(node)
            stack.extend(order.get(node, []))
    return seen


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    components, phases = data["components"], data["phases"]
    sizes = {n: sum(SIZES.get(str(t), 8) for t in f.values()) for n, f in components.items()}
    for name, size in sizes.items():
        if size > CACHE_LINE:
            warnings.append(f"{name} is {size} bytes: split hot and cold fields")
    by_phase: dict[str, list[dict]] = defaultdict(list)
    read_anywhere = set()
    for system in data["systems"]:
        if system.get("phase") not in phases:
            problems.append(f"{system['name']}: unknown phase {system.get('phase')!r}")
            continue
        for comp in system.get("reads", []) + system.get("writes", []):
            if comp not in components:
                problems.append(f"{system['name']}: unknown component {comp!r}")
        read_anywhere.update(system.get("reads", []))
        by_phase[system["phase"]].append(system)
    for phase, systems in by_phase.items():
        names = {s["name"] for s in systems}
        order = {s["name"]: list(s.get("after", [])) for s in systems}
        for s in systems:
            for dep in s.get("after", []):
                if dep not in names:
                    problems.append(f"{s['name']}: after {dep!r}, which is not in {phase}")
            if s["name"] in reachable(order, s["name"]):
                problems.append(f"{s['name']}: ordering cycle in {phase}")
        for i, a in enumerate(systems):
            for b in systems[i + 1:]:
                if b["name"] in reachable(order, a["name"]) or \
                        a["name"] in reachable(order, b["name"]):
                    continue
                aw, bw = set(a.get("writes", [])), set(b.get("writes", []))
                ar, br = set(a.get("reads", [])), set(b.get("reads", []))
                both = sorted(aw & bw)
                if both:
                    problems.append(f"{phase}: {a['name']} and {b['name']} both write "
                                    f"{', '.join(both)} with no order")
                cross = sorted((aw & br) | (bw & ar))
                if cross:
                    problems.append(f"{phase}: {a['name']} and {b['name']} write and read "
                                    f"{', '.join(cross)} with no order")
    written = {c for s in data["systems"] for c in s.get("writes", [])}
    for comp in sorted(written - read_anywhere):
        warnings.append(f"{comp} is written but never read")
    return {"component_bytes": sizes, "systems": len(data["systems"])}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an ECS component and system table.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="ecs.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.table)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Systems are ordered and components fit." if ok
                   else f"{len(problems)} ECS problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for name, size in data.get("component_bytes", {}).items():
            print(f"  {name}: {size} bytes")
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
