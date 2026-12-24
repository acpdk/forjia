#!/usr/bin/env python3
"""Check an AI behaviour spec for readability and fairness from the player's side.

Reads the JSON written from assets/ai-spec.json: archetypes with awareness states (each with
the cues the player sees or hears), perception, attacks with telegraphs, plus group rules.

Checks:
- awareness has an intermediate step (suspicious, investigate, ...) between unaware and
  combat, so the player can react before being fought;
- every state shows at least one cue, and the combat state has a sound cue (bark, sfx, music);
- sight needs time to notice (notice_ms > 0) and a field of view under 360 degrees;
- every attack has a cue and a telegraph at or above reaction + latency;
- a group attacker limit (attack tokens) exists when enemies fight together;
- a lose-target state (search, return) exists, warned when missing.
An archetype with no combat state and no attack (a rival at a table, a racer, a villager) is
checked only for the cue of each state.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

UNAWARE = {"idle", "patrol", "unaware", "wander", "sleep", "work"}
INTERMEDIATE = {"suspicious", "investigate", "curious", "alerted", "notice", "searching"}
COMBAT = {"combat", "attack", "engage", "hostile", "chase"}
LOSE = {"search", "searching", "return", "give_up", "lost"}
SOUND = {"bark", "sfx", "music", "voice", "sound"}


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(spec, dict) or not spec.get("archetypes"):
        raise InputError("The AI spec needs at least one archetype.")
    return spec


def check(spec: dict, floor_ms: float) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    group = spec.get("group") or {}
    roles = set(group.get("roles") or [])
    summary = []
    for arch in spec["archetypes"]:
        name = arch.get("name", "?")
        states = {s.get("name", "").lower(): s for s in arch.get("states", [])}
        if not states:
            problems.append(f"{name}: no states listed")
            continue
        has_combat = bool(states.keys() & COMBAT)
        if has_combat and states.keys() & UNAWARE and not states.keys() & INTERMEDIATE:
            problems.append(f"{name}: goes from unaware straight to combat; add a suspicious or "
                            "investigate state the player can see")
        if has_combat and not states.keys() & LOSE:
            warnings.append(f"{name}: no search or return state; it will chase forever or "
                            "forget instantly")
        for state_name, state in states.items():
            cues = {c.lower() for c in state.get("cues", [])}
            if not cues:
                problems.append(f"{name}.{state_name}: no cue; the player cannot read this state")
            elif state_name in COMBAT and not cues & SOUND:
                problems.append(f"{name}.{state_name}: entering combat has no sound cue "
                                "(bark, sfx or music)")
        perception = arch.get("perception") or {}
        if perception.get("sight_m") is not None:
            if float(perception.get("notice_ms", 0)) <= 0:
                problems.append(f"{name}: sight notices instantly; give notice_ms so the player "
                                "can break line of sight")
            if float(perception.get("fov_deg", 360)) >= 360:
                warnings.append(f"{name}: 360-degree vision makes sneaking impossible")
        for attack in arch.get("attacks", []):
            label = f"{name}.{attack.get('name', '?')}"
            if not attack.get("cues"):
                problems.append(f"{label}: no telegraph cue")
            if float(attack.get("telegraph_ms", 0)) < floor_ms:
                problems.append(f"{label}: telegraph {attack.get('telegraph_ms', 0)} ms is under "
                                f"{floor_ms:g} ms")
        if roles and arch.get("role") not in roles:
            warnings.append(f"{name}: role '{arch.get('role')}' is not in the group roles")
        summary.append({"archetype": name, "states": sorted(states),
                        "attacks": len(arch.get("attacks", []))})
    fights = any(a.get("attacks") or {s.get("name", "").lower() for s in a.get("states", [])}
                 & COMBAT for a in spec["archetypes"])
    fights_together = fights and (len(spec["archetypes"]) > 1
                                  or group.get("max_group_size", 1) > 1)
    if fights_together and not group.get("max_attackers"):
        problems.append("group: no max_attackers; everyone attacks at once and fights become "
                        "unreadable")
    return problems, warnings, {"archetypes": summary,
                                "max_attackers": group.get("max_attackers")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="AI spec JSON")
    parser.add_argument("--floor-ms", type=float, default=317,
                        help="minimum attack telegraph (default 317 = 250 reaction + 67 latency)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, data = check(load(Path(args.path)), args.floor_ms)
    except (InputError, TypeError, ValueError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("AI spec passes: every state has a cue, and what sees or attacks is fair."
               if ok else f"{len(problems)} AI readability problem(s).")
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
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
