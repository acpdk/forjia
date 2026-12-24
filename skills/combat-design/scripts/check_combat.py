#!/usr/bin/env python3
"""Check combat tables: telegraphs, risk/reward, hits and time to kill, encounter curve.

Reads three CSV files (templates in assets/):
- combatants.csv: name,hp,role,threat,target_hits   (one row named `player`; target_hits like 2-3)
- attacks.csv:    actor,attack,kind,windup_ms,active_ms,recovery_ms,damage,telegraph
                  (kind: attack or defend; telegraph: channels separated by ';', e.g. anim;sfx)
- encounter-table.csv: encounter,order,enemies,max_attackers,intensity
                  (enemies like `enemy_a*3;enemy_b*1`; intensity 1-10)

Checks:
- every enemy attack telegraphs longer than the player's fastest attack windup, and at least
  reaction + latency + the player's fastest defensive startup;
- every enemy attack has a telegraph channel; heavy attacks (>= 25% of player hp) have two;
- no player attack is dominated (more commitment for less damage per committed millisecond);
- hits to kill fall inside each combatant's target range when one is given;
- encounters introduce at most one new enemy type each, and threat budgets follow intensity.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


class InputError(Exception):
    pass


def read_csv(path: Path, required: tuple[str, ...]) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [{k.strip(): (v or "").strip() for k, v in row.items() if k}
                for row in csv.DictReader(handle)]
    if rows and not set(required) <= set(rows[0]):
        raise InputError(f"{path.name} needs columns: {', '.join(required)}")
    return rows


def number(row: dict, key: str, default: float = 0.0) -> float:
    value = row.get(key, "")
    try:
        return float(value) if value != "" else default
    except ValueError as exc:
        raise InputError(f"'{key}' must be a number, got '{value}'") from exc


def parse_group(text: str) -> dict[str, int]:
    group = {}
    for part in filter(None, (p.strip() for p in text.split(";"))):
        name, _, count = part.partition("*")
        group[name.strip()] = group.get(name.strip(), 0) + int(count or 1)
    return group


def check(combatants: list[dict], attacks: list[dict], encounters: list[dict],
          reaction_ms: float, latency_ms: float) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    actors = {r["name"]: r for r in combatants}
    if "player" not in actors:
        raise InputError("combatants.csv needs a row named 'player'.")
    player_hp = number(actors["player"], "hp")
    mine = [a for a in attacks if a["actor"] == "player"]
    offence = [a for a in mine if a.get("kind", "attack") != "defend"]
    defence = [a for a in mine if a.get("kind") == "defend"]
    if not offence:
        raise InputError("attacks.csv needs at least one player attack.")
    fastest_attack = min(number(a, "windup_ms") for a in offence)
    fastest_defence = min((number(a, "windup_ms") for a in defence), default=0.0)
    floor = reaction_ms + latency_ms + fastest_defence

    for attack in attacks:
        if attack["actor"] == "player":
            continue
        if attack["actor"] not in actors:
            problems.append(f"attack '{attack['attack']}' belongs to unknown actor "
                            f"'{attack['actor']}'")
            continue
        label = f"{attack['actor']}.{attack['attack']}"
        windup = number(attack, "windup_ms")
        channels = [c for c in attack.get("telegraph", "").split(";") if c.strip()]
        if windup <= fastest_attack:
            problems.append(f"{label}: windup {windup:g} ms is not longer than the player's "
                            f"fastest attack windup {fastest_attack:g} ms")
        if windup < floor:
            problems.append(f"{label}: windup {windup:g} ms is under the readable floor "
                            f"{floor:g} ms (reaction {reaction_ms:g} + latency {latency_ms:g} "
                            f"+ fastest defence {fastest_defence:g})")
        if not channels:
            problems.append(f"{label}: no telegraph channel (animation, sound, VFX)")
        elif number(attack, "damage") >= 0.25 * player_hp and len(channels) < 2:
            problems.append(f"{label}: heavy attack telegraphed by one channel only")

    def per_ms(a: dict) -> float:
        commit = number(a, "windup_ms") + number(a, "active_ms") + number(a, "recovery_ms")
        return number(a, "damage") / commit if commit else math.inf

    for a in offence:
        for b in offence:
            commit_a = number(a, "windup_ms") + number(a, "recovery_ms")
            commit_b = number(b, "windup_ms") + number(b, "recovery_ms")
            if commit_a > commit_b and per_ms(a) <= per_ms(b) and \
                    number(a, "damage") <= number(b, "damage"):
                warnings.append(f"player attack '{a['attack']}' commits longer than "
                                f"'{b['attack']}' for no extra reward; it will go unused")

    primary = offence[0]
    cycle = sum(number(primary, k) for k in ("windup_ms", "active_ms", "recovery_ms"))
    ttk = []
    for name, actor in actors.items():
        if name == "player":
            continue
        hits = math.ceil(number(actor, "hp") / max(number(primary, "damage"), 1e-9))
        row = {"enemy": name, "hits_to_kill": hits, "ttk_ms": hits * cycle}
        target = actor.get("target_hits", "")
        if target:
            low, _, high = target.partition("-")
            low_n, high_n = int(low), int(high or low)
            if not low_n <= hits <= high_n:
                problems.append(f"{name}: dies in {hits} hits of '{primary['attack']}', target "
                                f"{target}")
        enemy_hits = [number(a, "damage") for a in attacks if a["actor"] == name]
        if enemy_hits and max(enemy_hits) > 0:
            row["hits_to_kill_player"] = math.ceil(player_hp / max(enemy_hits))
        ttk.append(row)

    seen: set[str] = set()
    budgets = []
    for enc in sorted(encounters, key=lambda r: number(r, "order")):
        group = parse_group(enc.get("enemies", ""))
        unknown = [n for n in group if n not in actors or n == "player"]
        if unknown:
            problems.append(f"encounter '{enc['encounter']}' uses unknown enemies: "
                            f"{', '.join(unknown)}")
            continue
        new = [n for n in group if n not in seen]
        if len(new) > 1:
            warnings.append(f"encounter '{enc['encounter']}' introduces {len(new)} new enemy "
                            f"types at once ({', '.join(new)}); introduce one at a time")
        seen.update(group)
        budget = sum(count * number(actors[n], "threat", 1) for n, count in group.items())
        if sum(group.values()) >= 4 and not enc.get("max_attackers"):
            warnings.append(f"encounter '{enc['encounter']}' has 4+ enemies but no "
                            "max_attackers limit")
        budgets.append({"encounter": enc["encounter"], "threat": budget,
                        "intensity": number(enc, "intensity")})
    for a in budgets:
        for b in budgets:
            if a["intensity"] < b["intensity"] and a["threat"] > b["threat"]:
                warnings.append(f"'{a['encounter']}' (intensity {a['intensity']:g}) has more "
                                f"threat than '{b['encounter']}' (intensity {b['intensity']:g})")
    data = {"readable_floor_ms": floor, "fastest_player_windup_ms": fastest_attack,
            "primary_attack": primary["attack"], "ttk": ttk, "encounters": budgets}
    return problems, sorted(set(warnings)), data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--combatants", required=True, help="combatants.csv")
    parser.add_argument("--attacks", required=True, help="attacks.csv")
    parser.add_argument("--encounters", help="encounter-table.csv")
    parser.add_argument("--reaction-ms", type=float, default=250,
                        help="player reaction time to a visual cue (default 250)")
    parser.add_argument("--latency-ms", type=float, default=67,
                        help="input-to-screen latency (default 67, four steps at 60 Hz)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        combatants = read_csv(Path(args.combatants), ("name", "hp"))
        attacks = read_csv(Path(args.attacks), ("actor", "attack", "windup_ms", "damage"))
        encounters = read_csv(Path(args.encounters), ("encounter", "enemies")) \
            if args.encounters else []
        problems, warnings, data = check(combatants, attacks, encounters, args.reaction_ms,
                                         args.latency_ms)
    except (InputError, ValueError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Combat tables pass: telegraphs readable, kill times in range."
               if ok else f"{len(problems)} combat problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for row in data["ttk"]:
            print(f"  {row['enemy']}: {row['hits_to_kill']} hits, {row['ttk_ms']:g} ms")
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
