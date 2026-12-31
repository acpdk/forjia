#!/usr/bin/env python3
"""Check an AI behaviour spec for readability and fairness from the player's side.

Reads the JSON written from assets/ai-spec.json: archetypes with awareness states (each with
the cues the player sees or hears), perception, attacks with telegraphs, plus group rules.

It checks what the spec promises, never which states or how many a character has. Problems:
- a state with no cue: the player cannot read it;
- an archetype the player can hide from (`can_be_avoided`) that fights with no step the player can
  see before it, notices at once, or never gives up;
- an attack with no cue, or with a telegraph under reaction + latency and no `fair_because`;
- characters that fight together with neither `max_attackers` nor `readable_because`;
- a text still to be filled in (`<...>`).
Warnings: a fight that begins in silence, and 360-degree sight in one the player can hide from.
What a state is for comes from its `is` (calm, notices, fights, gives_up); without it, from its
name.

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

PARTS = ("calm", "notices", "fights", "gives_up")
NAMES = {
    "calm": {"idle", "patrol", "unaware", "wander", "sleep", "work"},
    "notices": {"suspicious", "investigate", "curious", "alerted", "notice", "searching"},
    "fights": {"combat", "attack", "engage", "hostile", "chase"},
    "gives_up": {"search", "searching", "return", "give_up", "lost"},
}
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


def filled(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("<")


def parts_of(state: dict) -> set[str]:
    part = state.get("is")
    if part is None:
        name = str(state.get("name", "")).lower()
        return {part for part, names in NAMES.items() if name in names}
    if part not in PARTS:
        raise InputError(f"state '{state.get('name')}': 'is' must be one of {', '.join(PARTS)}")
    return {part}


def blanks(value, path: str = "") -> list[str]:
    """Every text of the template that nobody filled in."""
    if isinstance(value, dict):
        return [b for k, v in value.items() for b in blanks(v, f"{path}.{k}".lstrip("."))]
    if isinstance(value, list):
        return [b for i, v in enumerate(value) for b in blanks(v, f"{path}[{i}]")]
    return [path] if isinstance(value, str) and value.strip().startswith("<") else []


def check_hiding(name: str, arch: dict, parts: set[str]) -> tuple[list[str], list[str]]:
    """What the player who hides needs: a warning, time and an end."""
    problems, warnings = [], []
    if "fights" in parts and "notices" not in parts:
        problems.append(f"{name}: the player can hide from it, but it fights with no step before "
                        "that the player can see")
    if "fights" in parts and "gives_up" not in parts:
        problems.append(f"{name}: the player can hide from it, but it never gives up")
    perception = arch.get("perception") or {}
    if perception.get("sight_m") is not None:
        if float(perception.get("notice_ms") or 0) <= 0:
            problems.append(f"{name}: sight notices instantly; give notice_ms so the player can "
                            "break line of sight")
        if float(perception.get("fov_deg") or 360) >= 360:
            warnings.append(f"{name}: 360-degree sight in one the player can hide from")
    return problems, warnings


def check_attacks(name: str, attacks: list[dict], floor_ms: float) -> list[str]:
    problems = []
    for attack in attacks:
        label = f"{name}.{attack.get('name', '?')}"
        if not attack.get("cues"):
            problems.append(f"{label}: no telegraph cue")
        warned = float(attack.get("telegraph_ms") or 0)
        if warned < floor_ms and not filled(attack.get("fair_because")):
            problems.append(f"{label}: telegraph {warned:g} ms is under {floor_ms:g} ms; lengthen "
                            "it or say in 'fair_because' how the player can still avoid it")
    return problems


def check(spec: dict, floor_ms: float) -> tuple[list[str], list[str], dict]:
    problems = [f"{path}: not filled in" for path in blanks(spec)]
    warnings, summary = [], []
    group = spec.get("group") or {}
    fighters = 0
    for arch in spec["archetypes"]:
        name, attacks = arch.get("name", "?"), arch.get("attacks") or []
        states = arch.get("states") or []
        if not states:
            problems.append(f"{name}: no states listed")
            continue
        parts = set().union(*(parts_of(state) for state in states))
        for state in states:
            cues = {str(cue).lower() for cue in state.get("cues") or []}
            if not cues:
                problems.append(f"{name}.{state.get('name')}: no cue; the player cannot read this "
                                "state")
            elif "fights" in parts_of(state) and not cues & SOUND:
                warnings.append(f"{name}.{state.get('name')}: the fight begins in silence; a "
                                "player who looks elsewhere will not know")
        if arch.get("can_be_avoided"):
            found = check_hiding(name, arch, parts)
            problems += found[0]
            warnings += found[1]
        problems += check_attacks(name, attacks, floor_ms)
        fighters += bool(attacks or "fights" in parts)
        summary.append({"archetype": name, "states": sorted(str(s.get("name")) for s in states),
                        "attacks": len(attacks)})
    together = fighters > 1 or (fighters and (group.get("max_group_size") or 1) > 1)
    if together and not group.get("max_attackers") and not filled(group.get("readable_because")):
        problems.append("group: neither max_attackers nor readable_because; say how many attack at "
                        "once, or how the player reads the fight when all do")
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
    summary = ("AI spec passes: every state can be read, and what sees or attacks is fair."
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
