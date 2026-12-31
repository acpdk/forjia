#!/usr/bin/env python3
"""Check how characters behaved in the running game, from the logs of the playthrough bot.

    check_ai_run.py .forjia/bot-runs/ai [more runs] [--need docs/ai/ai-spec.json] [--json]

Reads every events.jsonl in the folders. `forjia play run` writes one `npc` event per tick for
each character whose hooks tell what it does (references/checking-in-the-game.md): `id`, `kind` (its
archetype), `state`, `at` (where it is), `to` (where it is trying to go now; absent while it stands
on purpose), `sees` (true while it sees the player) and `clear` (true when nothing solid is between
them, measured apart from the character's own senses).

Problems:
- stuck: it wants to go somewhere and for --stuck-s seconds hardly moves;
- goes round: it comes back to one spot --rounds times with the same place to go;
- dithers: --flips changes of state inside --flip-s seconds;
- sees through walls: `sees` with `clear` false for over --grace-s seconds, unless its archetype in
  the spec has `senses_through_walls`; or `sees` with no `clear`, which nobody can check;
- never seen: --need names an archetype (`archetypes`) or a character (`npcs`) that is in no run.
Warnings: a state of the spec that no run reached.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import traceback
from collections import defaultdict
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

GAP_S = 1.0         # a longer silence: it died, left or a level was loaded
STILL = 0.1         # of what it covers at its own speed: less than this is not going anywhere
SPOT_S = 0.25       # a spot is as wide as the way it covers in this time
AWAY_S = 1.0        # it has left a spot when it does not touch it for this long


class InputError(Exception):
    pass


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc.strerror}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path.name} must hold a JSON object")
    return data


def logs_in(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for text in paths:
        path = Path(text)
        found += [path] if path.is_file() else sorted(path.rglob("events.jsonl"))
    if not found:
        raise InputError(f"no events.jsonl in {', '.join(paths)}: play the routes first")
    return list(dict.fromkeys(found))


def samples_of(log: Path) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = defaultdict(list)
    for number, line in enumerate(log.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise InputError(f"{log}:{number}: not a bot log: {exc}") from exc
        if isinstance(event, dict) and event.get("event") == "npc":
            found[str(event["id"])].append(event)
    return found


def stretches(samples: list[dict], same) -> list[list[dict]]:
    """Cuts where time jumps or where `same` says that two neighbours do not belong together."""
    cut: list[list[dict]] = []
    for sample in samples:
        last = cut[-1][-1] if cut else None
        if last and 0 <= sample["t"] - last["t"] <= GAP_S and same(last, sample):
            cut[-1].append(sample)
        else:
            cut.append([sample])
    return cut


def usual_speed(samples: list[dict]) -> float:
    """Of its faster steps, so a character that often stands is not taken for a slow one."""
    speeds = sorted(math.dist(a["at"], b["at"]) / (b["t"] - a["t"])
                    for a, b in itertools.pairwise(samples)
                    if 0 < b["t"] - a["t"] <= GAP_S and a.get("at") and b.get("at"))
    moving = [speed for speed in speeds if speed > 0]
    return moving[int(len(moving) * 0.75)] if moving else 0.0


def where(samples: list[dict]) -> str:
    at = ", ".join(f"{x:g}" for x in samples[0]["at"]) if samples[0].get("at") else "?"
    return f"at {samples[0]['t']:g} s near ({at})"


class Checker:
    def __init__(self, options: argparse.Namespace, need: dict):
        self.options = options
        self.archetypes = {row["name"]: row for row in need.get("archetypes") or []}
        self.wanted = set(self.archetypes) | {row["id"] for row in need.get("npcs") or []}
        self.reached: dict[str, set[str]] = defaultdict(set)
        self.met: set[str] = set()
        self.count = 0
        self.problems: list[str] = []
        self.warnings: list[str] = []

    def read(self, log: Path) -> None:
        for who, samples in samples_of(log).items():
            self.count += 1
            kind = str(samples[0].get("kind", who))
            self.met |= {who, kind}
            self.reached[kind] |= {str(s["state"]) for s in samples if s.get("state")}
            for found in (self.stuck(samples), self.dithers(samples), self.sees(samples, kind)):
                if found:
                    self.problems.append(f"{log.parent.name}: {who} {found}")

    def stuck(self, samples: list[dict]) -> str | None:
        speed = usual_speed(samples)
        going = [s for s in samples if s.get("to") and s.get("at")]
        limit = self.options.stuck_s
        for part in stretches(going, lambda a, b: True):
            start = 0
            for index, sample in enumerate(part):
                if math.dist(part[start]["at"], sample["at"]) > STILL * speed * limit:
                    start = index
                elif sample["t"] - part[start]["t"] >= limit:
                    return (f"is stuck {where(part[start:])} in state '{sample.get('state')}': "
                            f"{limit:g} s wanting to go to {sample['to']}")
        for part in stretches(going, lambda a, b: a["to"] == b["to"]):
            spot = self.goes_round(part, speed)
            if spot:
                return spot
        return None

    def goes_round(self, part: list[dict], speed: float) -> str | None:
        size = speed * SPOT_S
        if not size:
            return None
        last: dict[tuple, float] = {}
        visits: dict[tuple, int] = defaultdict(int)
        for sample in part:
            spot = tuple(round(x / size) for x in sample["at"])
            if spot not in last or sample["t"] - last[spot] > AWAY_S:
                visits[spot] += 1
            last[spot] = sample["t"]
            if visits[spot] >= self.options.rounds:
                return (f"goes round {where([sample])}: {visits[spot]} times in one spot on its "
                        f"way to {sample['to']}")
        return None

    def dithers(self, samples: list[dict]) -> str | None:
        told = [s for s in samples if s.get("state")]
        flips = [(b["t"], a["state"], b["state"])
                 for a, b in itertools.pairwise(told) if a["state"] != b["state"]]
        flip_s, most = self.options.flip_s, self.options.flips
        for first, last in zip(flips, flips[most - 1:], strict=False):
            if last[0] - first[0] <= flip_s:
                return (f"dithers at {first[0]:g} s: {most} changes of state in {flip_s:g} s, "
                        f"between '{last[1]}' and '{last[2]}'")
        return None

    def sees(self, samples: list[dict], kind: str) -> str | None:
        if (self.archetypes.get(kind) or {}).get("senses_through_walls"):
            return None
        seeing = [s for s in samples if s.get("sees") is True]
        if any("clear" not in s for s in seeing):
            return "says that it sees the player without 'clear', so nobody can check it"
        blocked = [s for s in seeing if s["clear"] is not True]
        close = self.options.grace_s
        step = min((b["t"] - a["t"] for a, b in itertools.pairwise(samples)
                    if b["t"] > a["t"]), default=0.0)
        for part in stretches(blocked, lambda a, b: b["t"] - a["t"] <= step * 1.5):
            if part[-1]["t"] - part[0]["t"] > close:
                return (f"sees the player through something solid {where(part)} for "
                        f"{part[-1]['t'] - part[0]['t']:.1f} s")
        return None

    def finish(self) -> None:
        if not self.count:
            self.problems.append("no run says what any character does: add the npc keys to the "
                                 "bot's hooks (references/checking-in-the-game.md)")
            return
        for name in sorted(self.wanted - self.met):
            self.problems.append(f"{name}: in no run; play a route that meets it")
        for name, row in self.archetypes.items():
            states = {str(state.get("name")) for state in row.get("states") or []}
            missed = sorted(states - self.reached[name])
            if name in self.met and missed:
                self.warnings.append(f"{name}: no run reached {', '.join(missed)}")


def options_of(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", help="folders of bot runs, or events.jsonl files")
    parser.add_argument("--need", help="ai-spec.json or npcs.json: who must be in the runs")
    parser.add_argument("--stuck-s", type=float, default=3.0, help="default 3 (common practice)")
    parser.add_argument("--rounds", type=int, default=3, help="visits to one spot (default 3)")
    parser.add_argument("--flips", type=int, default=5, help="changes of state (default 5)")
    parser.add_argument("--flip-s", type=float, default=2.0, help="within these s (default 2)")
    parser.add_argument("--grace-s", type=float, default=0.5,
                        help="how long it may still see a player just hidden (default 0.5)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    options = parser.parse_args(argv)
    if min(options.stuck_s, options.flip_s) <= 0 or min(options.rounds, options.flips) < 2 \
            or options.grace_s < 0:
        parser.error("times must be above 0, and --rounds and --flips 2 or more")
    return options


def main(argv: list[str] | None = None) -> int:
    options = options_of(argv)
    try:
        checker = Checker(options, read_json(Path(options.need)) if options.need else {})
        for log in logs_in(options.runs):
            checker.read(log)
        checker.finish()
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if options.json else f"error: {exc}")
        return 2
    problems = checker.problems
    summary = (f"{checker.count} character log(s): nobody stuck, dithering or seeing through walls."
               if not problems else f"{len(problems)} problem(s) in how the characters behave.")
    if options.json:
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
