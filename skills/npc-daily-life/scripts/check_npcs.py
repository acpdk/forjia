#!/usr/bin/env python3
"""Check docs/npcs.json: characters that live in the world without fighting.

    check_npcs.py docs/npcs.json [--json]

The format is in assets/npcs-format.md. Problems:
- a character with nothing to notice, or with no place, day plan or need;
- a place, fact or need that does not exist or leads nowhere;
- a day plan that can never be chosen, or no usual one (`always`) at the end;
- a walk longer than the time for it, even in a straight line;
- an activity in a place that is closed, or with more characters than it holds;
- a fact that no character shows.
Warnings: a walk that takes over half of its time in a straight line, and a character that reacts to
nothing.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TIME = re.compile(r"(\d{1,2}):([0-5]\d)")
USUAL = "always"


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict) or not plan.get("npcs"):
        raise InputError("the file needs at least one character in 'npcs'")
    return plan


def minutes(text: str, day: int) -> int:
    found = TIME.fullmatch(text)
    if not found or int(found[1]) * 60 + int(found[2]) >= day:
        raise InputError(f"'{text}' is not a time HH:MM inside a day of {day} minutes")
    return int(found[1]) * 60 + int(found[2])


def filled(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("<")


class Checker:
    def __init__(self, plan: dict):
        self.npcs = plan["npcs"]
        self.places = plan.get("places") or {}
        self.facts = plan.get("facts") or {}
        self.problems: list[str] = []
        self.warnings: list[str] = []
        clock = plan.get("clock") or {}
        self.day, self.pace = int(clock.get("day_min", 0)), float(clock.get("s_per_min", 0))
        if any(npc.get("days") for npc in self.npcs) and (self.day <= 0 or self.pace <= 0):
            raise InputError("day plans need clock.day_min and clock.s_per_min above 0")

    def run(self) -> None:
        ids = [npc.get("id") for npc in self.npcs]
        for twice in sorted({str(i) for i in ids if ids.count(i) > 1}):
            self.problems.append(f"{twice}: two characters have this id")
        for npc in self.npcs:
            self.check_npc(npc)
        self.check_facts()
        if not self.problems:  # the count of a place needs sound plans
            self.check_room()

    def check_npc(self, npc: dict) -> None:
        name = npc.get("id", "?")
        if not filled(npc.get("noticed")):
            self.problems.append(f"{name}: 'noticed' does not say what the player would notice")
        if not (npc.get("stays") or npc.get("days") or npc.get("needs")):
            self.problems.append(f"{name}: has no place ('stays'), day plan ('days') or 'needs'")
        used = [npc["stays"]] if npc.get("stays") else []
        for need, where in (npc.get("needs") or {}).items():
            if not where:
                self.problems.append(f"{name}: nothing meets the need '{need}'")
            used += where
        for place in used:
            self.known(name, place)
        if npc.get("days"):
            self.check_days(name, npc)
        if not npc.get("reacts"):
            self.warnings.append(f"{name}: reacts to nothing the player does")

    def known(self, name: str, place: str) -> bool:
        if place not in self.places:
            self.problems.append(f"{name}: place '{place}' does not exist")
        return place in self.places

    def check_days(self, name: str, npc: dict) -> None:
        conditions = [day.get("when") for day in npc["days"]]
        if conditions[-1] != USUAL:
            self.problems.append(f"{name}: the last day plan must be the usual one "
                                 f"(\"when\": \"{USUAL}\"), or some days it has none")
        for index, when in enumerate(conditions[1:], 1):
            if USUAL in conditions[:index] or when in conditions[:index]:
                self.problems.append(f"{name}: the plan '{when}' is never chosen, an earlier one "
                                     "always applies first")
        speed = float(npc.get("speed", 0))
        if speed <= 0:
            raise InputError(f"{name}: a day plan needs 'speed' above 0")
        for day in npc["days"]:
            self.check_plan(f"{name} ({day.get('when')})", day.get("plan") or [], speed)

    def check_plan(self, label: str, plan: list[dict], speed: float) -> None:
        if not plan:
            self.problems.append(f"{label}: the plan is empty")
            return
        if not all([self.known(label, step.get("place")) for step in plan]):
            return
        times = [minutes(step["at"], self.day) for step in plan]
        if times != sorted(set(times)):
            self.problems.append(f"{label}: the times are not in order")
            return
        for index, step in enumerate(plan):
            start, end = times[index], times[(index + 1) % len(plan)]
            if not self.is_open(step["place"], start, end):
                self.problems.append(f"{label}: is in '{step['place']}' from {step['at']} when "
                                     "it is closed")
            after = plan[(index + 1) % len(plan)]
            self.check_walk(label, step, after, (end - start) % self.day or self.day, speed)

    def check_walk(self, label: str, step: dict, after: dict, free: int, speed: float) -> None:
        here, there = (self.places[s["place"]]["at"] for s in (step, after))
        needed = math.dist(here, there) / speed / self.pace
        said = (f"{label}: '{step['place']}' to '{after['place']}' takes {needed:.0f} min in a "
                f"straight line and has {free}")
        if needed > free:
            self.problems.append(said)
        elif needed > free / 2:
            self.warnings.append(said + "; the real way is longer")

    def is_open(self, place: str, start: int, end: int) -> bool:
        hours = self.places[place].get("open")
        if not hours:
            return True
        opens, closes = (minutes(text, self.day) for text in hours)
        length = (end - start) % self.day or self.day
        return (start - opens) % self.day + length <= ((closes - opens) % self.day or self.day)

    def check_facts(self) -> None:
        shown = set()
        for npc in self.npcs:
            for reaction in npc.get("reacts") or []:
                shown.add(reaction.get("to"))
                if reaction.get("to") not in self.facts:
                    self.problems.append(f"{npc.get('id')}: reacts to '{reaction.get('to')}', "
                                         "which is not in 'facts'")
                if not filled(reaction.get("shows")):
                    self.problems.append(f"{npc.get('id')}: the reaction to '{reaction.get('to')}'"
                                         " shows nothing")
        for fact, row in self.facts.items():
            if fact not in shown:
                self.problems.append(f"fact '{fact}': no character shows it; drop it or show it")
            for field in ("set_by", "ends"):
                if not filled(row.get(field)):
                    self.problems.append(f"fact '{fact}': '{field}' is missing")

    def check_room(self) -> None:
        """Counts who is in each place at each change, once for every condition that has a plan."""
        conditions = dict.fromkeys(day["when"] for npc in self.npcs for day in npc.get("days", []))
        for when in conditions or {USUAL: None}:
            stays = [npc["stays"] for npc in self.npcs if npc.get("stays") and not npc.get("days")]
            plans = []
            for npc in self.npcs:
                if npc.get("days"):
                    day = next((d for d in npc["days"] if d["when"] == when), npc["days"][-1])
                    plans.append([(minutes(s["at"], self.day), s["place"]) for s in day["plan"]])
            for now in sorted({at for plan in plans for at, _ in plan}) or [0]:
                there = stays + [self.place_at(plan, now) for plan in plans]
                for place in dict.fromkeys(there):
                    holds = self.places[place].get("holds")
                    if holds is not None and there.count(place) > holds:
                        self.problems.append(
                            f"'{place}' holds {holds} and has {there.count(place)} at "
                            f"{now // 60:02d}:{now % 60:02d} ({when})")

    @staticmethod
    def place_at(plan: list[tuple[int, str]], now: int) -> str:
        return next((place for at, place in reversed(plan) if at <= now), plan[-1][1])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="docs/npcs.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        checker = Checker(load(Path(args.path)))
        checker.run()
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    problems = checker.problems
    summary = (f"{len(checker.npcs)} character(s): the plan holds together." if not problems
               else f"{len(problems)} problem(s) in the characters' plan.")
    if args.json:
        print(json.dumps({"ok": not problems, "summary": summary, "data": {"problems": problems},
                          "warnings": checker.warnings, "next": None}, indent=2))
    else:
        print("\n".join([summary, *(f"  problem: {p}" for p in problems),
                         *(f"  warning: {w}" for w in checker.warnings)]))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
