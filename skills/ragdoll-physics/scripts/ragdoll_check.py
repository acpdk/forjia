#!/usr/bin/env python3
"""Check a ragdoll table: masses by body segment, mass ratios, joint limits, one tree.

    ragdoll_check.py ragdoll.json [--json]

The file (see assets/ragdoll.json) gives `character_kg`, `bodies` (name, segment, mass_kg) and
`joints` (parent, child, type hinge or cone, limits in degrees: `max_deg` for a hinge,
`swing_deg` and `twist_deg` for a cone). Segments: head, trunk, upper_arm, forearm, hand,
thigh, shank, foot. Several bodies may share the trunk segment (pelvis, spine, chest).

Reference shares of body mass (Winter, Dempster's data): head 8.1 %, trunk 49.7 %, upper arm
2.8 %, forearm 1.6 %, hand 0.6 %, thigh 10 %, shank 4.65 %, foot 1.45 % (per limb).
The check fails when:
- body masses do not add up to character_kg within 10 %;
- two joined bodies differ in mass by more than 10:1 (stretching, solver instability);
- a joint has no limits, or a hinge bends past 160 degrees, or a cone swings past 120;
- the joints do not form one tree over all bodies (a loop, an orphan or a body with two parents).

Warning: a segment's mass is off its reference share by more than half (missing hands and feet
are fine; their mass moves to the forearm and shank).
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

SHARES = {"head": 0.081, "trunk": 0.497, "upper_arm": 0.028, "forearm": 0.016, "hand": 0.006,
          "thigh": 0.100, "shank": 0.0465, "foot": 0.0145}
PER_LIMB = {"upper_arm", "forearm", "hand", "thigh", "shank", "foot"}
MAX_RATIO = 10.0
HINGE_MAX, SWING_MAX = 160, 120


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("bodies"), list) \
            or not isinstance(data.get("joints"), list) or not data["bodies"]:
        raise InputError("the file needs bodies and joints lists")
    mass = data.get("character_kg")
    if isinstance(mass, bool) or not isinstance(mass, (int, float)) or mass <= 0:
        raise InputError("character_kg must be above 0")
    names = set()
    for body in data["bodies"]:
        if not isinstance(body, dict) or not body.get("name"):
            raise InputError("each body needs a name")
        if body.get("segment") not in SHARES:
            raise InputError(f"{body['name']}: segment must be one of {', '.join(SHARES)}")
        m = body.get("mass_kg")
        if isinstance(m, bool) or not isinstance(m, (int, float)) or m <= 0:
            raise InputError(f"{body['name']}: mass_kg must be above 0")
        if body["name"] in names:
            raise InputError(f"body {body['name']} is listed twice")
        names.add(body["name"])
    for joint in data["joints"]:
        if not isinstance(joint, dict) or joint.get("parent") not in names \
                or joint.get("child") not in names:
            raise InputError("each joint needs a parent and child from bodies")
    return data


def joint_problems(joint: dict) -> list[str]:
    label = f"{joint['parent']}-{joint['child']}"
    kind = joint.get("type")
    if kind == "hinge":
        limit = joint.get("max_deg")
        if not isinstance(limit, (int, float)) or isinstance(limit, bool):
            return [f"{label}: hinge has no max_deg limit"]
        return [f"{label}: hinge bends {limit} degrees, past {HINGE_MAX}"] \
            if limit > HINGE_MAX else []
    if kind == "cone":
        swing, twist = joint.get("swing_deg"), joint.get("twist_deg")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                   for v in (swing, twist)):
            return [f"{label}: cone joint needs swing_deg and twist_deg limits"]
        return [f"{label}: cone swings {swing} degrees, past {SWING_MAX}"] \
            if swing > SWING_MAX else []
    return [f"{label}: type must be hinge or cone"]


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    bodies = {b["name"]: b for b in data["bodies"]}
    total = sum(b["mass_kg"] for b in bodies.values())
    target = data["character_kg"]
    if abs(total - target) > 0.1 * target:
        problems.append(f"bodies add up to {total:.1f} kg, not {target} kg")
    parents: dict[str, list[str]] = defaultdict(list)
    for joint in data["joints"]:
        parents[joint["child"]].append(joint["parent"])
        problems += joint_problems(joint)
        heavy = max(bodies[joint["parent"]]["mass_kg"], bodies[joint["child"]]["mass_kg"])
        light = min(bodies[joint["parent"]]["mass_kg"], bodies[joint["child"]]["mass_kg"])
        if heavy / light > MAX_RATIO:
            problems.append(f"{joint['parent']}-{joint['child']}: mass ratio "
                            f"{heavy / light:.1f}:1 exceeds {MAX_RATIO:.0f}:1")
    roots = [n for n in bodies if n not in parents]
    doubled = [n for n, p in parents.items() if len(p) > 1]
    if len(roots) != 1 or doubled or len(data["joints"]) != len(bodies) - 1:
        problems.append(f"joints do not form one tree (roots: {', '.join(roots) or 'none'}"
                        f"{'; two parents: ' + ', '.join(doubled) if doubled else ''})")
    by_segment: dict[str, list[float]] = defaultdict(list)
    for body in bodies.values():
        by_segment[body["segment"]].append(body["mass_kg"])
    shares = {}
    for segment, masses in by_segment.items():
        per = sum(masses) if segment in ("trunk", "head") else sum(masses) / len(masses)
        share = per / total
        shares[segment] = round(share, 4)
        ref = SHARES[segment]
        if not 0.5 * ref <= share <= 1.5 * ref and segment not in ("forearm", "shank"):
            warnings.append(f"{segment} is {share:.1%} of the mass; reference {ref:.1%}")
    return {"total_mass_kg": round(total, 2), "segment_shares": shares,
            "root": roots[0] if len(roots) == 1 else None}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a ragdoll table.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("ragdoll", help="ragdoll.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.ragdoll)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Ragdoll table holds." if ok else f"{len(problems)} ragdoll problem(s)."
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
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
