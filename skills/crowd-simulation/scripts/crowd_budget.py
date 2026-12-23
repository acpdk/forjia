#!/usr/bin/env python3
"""Check a crowd plan: density, fit in the area and the per-frame cost of neighbour queries.

    crowd_budget.py crowd.json [--json]

The plan (see assets/crowd.json) gives `agents`, `area_m2` (walkable area they share at the
busiest moment), `agent_radius_m`, `neighbour_radius_m`, `ns_per_neighbour`
(measured cost of one neighbour test), `budget_ms`, `query` (grid or brute) and `lod`, a list
of tiers with `share` of the agents and `update_every` (ticks between updates).

Density = agents / area; Fruin's walkway levels of service: A under 0.31, B under 0.43,
C under 0.72, D under 1.08, E under 2.17, F above (people per m^2). With a grid of cells the
size of the neighbour radius, each updated agent tests the agents in the 3 x 3 cells around it
(density x 9 x radius^2, at most agents - 1); brute force tests every agent.
The check fails when:
- the agents' footprint (agents x pi r^2) exceeds 90 % of the area (they cannot fit);
- density is above 4 people per m^2 (crush risk in crowd safety research);
- LOD shares do not add up to 1;
- the estimated neighbour cost per frame exceeds budget_ms.

Warnings: brute-force queries above 200 agents, level of service E or F (stop-and-go).
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NUMBERS = ("agents", "area_m2", "agent_radius_m", "neighbour_radius_m", "ns_per_neighbour",
           "budget_ms")
LOS = [(0.31, "A"), (0.43, "B"), (0.72, "C"), (1.08, "D"), (2.17, "E")]
CRUSH_DENSITY = 4.0


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise InputError("the plan must be a JSON object")
    for key in NUMBERS:
        value = plan.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise InputError(f"{key} must be a number above 0")
    if plan.get("query", "grid") not in ("grid", "brute"):
        raise InputError("query must be grid or brute")
    lod = plan.get("lod", [{"share": 1, "update_every": 1}])
    if not isinstance(lod, list) or not lod:
        raise InputError("lod must be a non-empty list")
    for tier in lod:
        if not isinstance(tier, dict) or not all(
                isinstance(tier.get(k), (int, float)) and not isinstance(tier.get(k), bool)
                and tier.get(k) > 0 for k in ("share", "update_every")):
            raise InputError("each lod tier needs share and update_every above 0")
    plan["lod"] = lod
    return plan


def level_of_service(density: float) -> str:
    return next((name for limit, name in LOS if density < limit), "F")


def check(plan: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    agents, area = plan["agents"], plan["area_m2"]
    density = agents / area
    footprint = agents * math.pi * plan["agent_radius_m"] ** 2
    if footprint > 0.9 * area:
        problems.append(f"agents cover {footprint:.0f} m^2 of {area} m^2: they cannot fit")
    if density > CRUSH_DENSITY:
        problems.append(f"density {density:.2f} people/m^2 is above {CRUSH_DENSITY} "
                        "(crush risk)")
    los = level_of_service(density)
    if los in ("E", "F"):
        warnings.append(f"level of service {los}: stop-and-go movement")
    shares = sum(t["share"] for t in plan["lod"])
    if abs(shares - 1) > 0.01:
        problems.append(f"lod shares add up to {shares:.2f}, not 1")
    updated = sum(agents * t["share"] / t["update_every"] for t in plan["lod"])
    if plan.get("query", "grid") == "brute":
        tests = agents
        if agents > 200:
            warnings.append("brute-force neighbour queries above 200 agents; use a grid")
    else:
        cell = plan["neighbour_radius_m"]
        in_cells = density * 9 * cell * cell
        tests = min(in_cells, max(agents - 1, 0))
    cost_ms = updated * tests * plan["ns_per_neighbour"] / 1e6
    if cost_ms > plan["budget_ms"]:
        problems.append(f"neighbour queries cost {cost_ms:.2f} ms per frame, over "
                        f"{plan['budget_ms']} ms")
    data = {"density": round(density, 3), "level_of_service": los,
            "agents_updated_per_tick": round(updated, 1),
            "tests_per_agent": round(tests, 1), "cost_ms": round(cost_ms, 3)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a crowd simulation plan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("plan", help="crowd.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.plan)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Crowd fits at level of service {data['level_of_service']} within budget."
                   if ok else f"{len(problems)} crowd plan problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            print(f"  {key}: {value}")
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
