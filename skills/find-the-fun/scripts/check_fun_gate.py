#!/usr/bin/env python3
"""Check the fun gate: is the core loop proven fun before content production starts?

Reads `.forjia/fun-gate.json` (format: assets/fun-gate-format.md, passing example:
assets/fun-gate.json) and checks that:
- at least one fun hypothesis exists and is tied to a pillar id;
- rounds are numbered 1..n in order, with valid dates that never go backwards;
- every round has at least the minimum testers for the scope (jam 3, indie 5, aa 8, aaa 12;
  common practice) and at least one first-time tester;
- a round tested only by the author ("tester_sources": ["self"]) claims no first-time tester;
- every round has a decision (keep, change, kill) and a reason; the last round of an open gate may
  say "pending" while its reviewer has not decided, and never passes the gate;
- a change round describes exactly one change;
- rates are within 0..1, minutes are >= 0, and counts never exceed the testers;
- verdict "passed" needs the last round's decision "keep", its core measures present, and at
  least one round tested by someone other than the author;
- verdict "killed" needs the last round's decision "kill" and a verdict reason.

Bot mode ("mode": "bot", used by one-shot runs, see references/bot-fun-gate.md) replaces
testers with bot playthroughs: each round needs at least the scope minimum of bot runs (jam 20,
indie 50, aa 100, aaa 200; common practice), a bot log path and, for "passed", the core bot
measures inside their bands (completion 0.2-0.95, stuck at most 0.1, action variety at least
0.5, skill gap at least 0.1, single-action wins at most 0.1, no unbalanced choice when choices
were logged, exploit gain at most 0.05 when exploit runs were played; common practice) and
"reviewer_confirmed": true from a fresh reviewer agent.

With --require-passed (for the router, before content production) it also fails unless the
verdict is "passed" and owner_confirmed is true (people mode) or reviewer_confirmed is true
(bot mode).

Usage: check_fun_gate.py [GATE.json] [--json] [--require-passed]
Default path: .forjia/fun-gate.json. Exit codes: 0 pass, 1 problems, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; game names and notes may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_BYTES = 2_000_000  # a gate file is a few kilobytes; more is a wrong file
DEFAULT_PATH = ".forjia/fun-gate.json"
SCOPES = ("jam", "indie", "aa", "aaa")
MIN_TESTERS = {"jam": 3, "indie": 5, "aa": 8, "aaa": 12}  # per round; common practice
ROUND_LIMIT = {"jam": 2, "indie": 4, "aa": 6, "aaa": 6}  # time-box before re-deciding; common
BUILDS = {"paper", "greybox", "engine_prototype"}
DECISIONS = {"keep", "change", "kill"}
PENDING = "pending"  # the round was played and its judge has not decided yet
VERDICTS = {"open", "passed", "killed"}
SOURCES = {"self", "team", "friends_family", "community", "audience", "colleagues"}
CORE_MEASURES = ("voluntary_replay_rate", "median_minutes_played", "explained_goal")
MODES = ("people", "bot")
MIN_BOT_RUNS = {"jam": 20, "indie": 50, "aa": 100, "aaa": 200}  # per round; common practice
BOT_CORE = ("completion_rate", "stuck_rate", "action_variety_rate",
            "median_seconds_to_first_success", "skill_gap", "single_action_win_rate")
# Bands a passing bot round stays inside (common practice proxies for "learnable, not trivial").
BOT_BANDS = {"completion_rate": (0.2, 0.95), "stuck_rate": (0.0, 0.1),
             "action_variety_rate": (0.5, 1.0),
             # depth: playing well beats playing at random, pressing one action does not win,
             # and no choice is always or never taken (summarize_bot_runs.py)
             "skill_gap": (0.1, 1.0), "single_action_win_rate": (0.0, 0.1),
             "unbalanced_choices": (0, 0),
             # a fixed opening or a planned failure must not beat reading the game
             "exploit_gain": (-1.0, 0.05)}
COUNT_MEASURES = ("explained_goal", "asked_to_play_again", "finished_test")
MAX_COUNT = 1_000_000  # more testers than this in one round is a typing error
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than {MAX_BYTES // 1_000_000} MB; not a gate file")
    try:
        gate = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(gate, dict):
        raise InputError("The gate must be a JSON object with 'hypotheses' and 'rounds'.")
    for key in ("hypotheses", "rounds"):
        if not isinstance(gate.get(key), list):
            raise InputError(f"'{key}' must be a list (it may be empty while the gate is open).")
    return gate


def number(value) -> float | None:
    """A finite real number, or None (booleans, strings, NaN and infinity are not numbers)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def whole(value) -> int | None:
    """A whole number from 0 to MAX_COUNT, or None (booleans and huge numbers are refused)."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_COUNT:
        return None
    return value


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def parse_date(value) -> datetime.date | None:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def check_hypotheses(gate: dict, problems: list[str], warnings: list[str]) -> int:
    hypotheses = gate["hypotheses"]
    known = gate.get("pillars")
    known_ids = {p for p in known if isinstance(p, str)} if isinstance(known, list) else None
    if known is not None and not isinstance(known, list):
        problems.append("pillars: must be a list of pillar ids")
    if not hypotheses:
        problems.append("hypotheses: none written; state one fun hypothesis per core loop "
                        "(\"players enjoy X because Y\")")
        return 0
    ids: set[str] = set()
    tied = 0
    for index, hyp in enumerate(hypotheses):
        if not isinstance(hyp, dict):
            problems.append(f"hypotheses[{index}] must be an object")
            continue
        hid = text(hyp.get("id"))
        label = f"hypothesis '{hid}'" if hid else f"hypotheses[{index}]"
        if hid is None:
            problems.append(f"{label}: needs a string 'id'")
        elif hid in ids:
            problems.append(f"{label}: id is used twice")
        else:
            ids.add(hid)
        if text(hyp.get("sentence")) is None:
            problems.append(f"{label}: needs a 'sentence' (\"players enjoy X because Y\")")
        pillars = hyp.get("pillars")
        names = [p for p in pillars if text(p)] if isinstance(pillars, list) else []
        if isinstance(pillars, list) and len(names) != len(pillars):
            problems.append(f"{label}: 'pillars' must hold pillar ids as strings")
        if not names:
            warnings.append(f"{label}: tied to no pillar; a hypothesis no pillar needs tests "
                            "the wrong thing")
            continue
        tied += 1
        if known_ids is not None:
            for pid in names:
                if pid not in known_ids:
                    problems.append(f"{label}: pillar '{pid}' is not in 'pillars'")
    if tied == 0:
        problems.append("hypotheses: none is tied to a pillar id; link each to the pillar it "
                        "serves (design-pillars)")
    return len(ids)


def check_measures(label: str, measures, testers: int | None, problems: list[str]) -> None:
    if measures is None:
        return
    if not isinstance(measures, dict):
        problems.append(f"{label}: 'measures' must be an object")
        return
    for key, value in measures.items():
        if key.endswith("_rate"):
            found = number(value)
            if found is None or not 0 <= found <= 1:
                problems.append(f"{label}: {key} must be a number from 0 to 1")
        elif key in ("skill_gap", "exploit_gain"):
            found = number(value)
            if found is None or not -1 <= found <= 1:
                problems.append(f"{label}: {key} must be a number from -1 to 1")
        elif key == "unbalanced_choices":
            if whole(value) is None:
                problems.append(f"{label}: unbalanced_choices must be a whole number >= 0")
        elif "seconds" in key:
            found = number(value)
            if found is None or found < 0:
                problems.append(f"{label}: {key} must be a number of seconds >= 0")
        elif key.endswith("_minutes") or key.startswith("median_minutes") or \
                key.startswith("minutes_"):
            found = number(value)
            if found is None or found < 0:
                problems.append(f"{label}: {key} must be a number of minutes >= 0")
        elif key in COUNT_MEASURES:
            count = whole(value)
            if count is None:
                problems.append(f"{label}: {key} must be a whole number >= 0")
            elif testers is not None and count > testers:
                problems.append(f"{label}: {key} ({count}) is more than the testers ({testers})")


def check_change(label: str, change, problems: list[str], warnings: list[str]) -> None:
    if isinstance(change, list):
        items = [c for c in change if text(c)]
        if len(change) != 1 or len(items) != 1:
            problems.append(f"{label}: a change round changes exactly one thing; "
                            f"'change' lists {len(change)}")
        return
    described = text(change)
    if described is None:
        problems.append(f"{label}: decision 'change' needs a 'change' describing the one "
                        "change to test next")
    elif ";" in described or "\n" in described:
        problems.append(f"{label}: 'change' looks like several changes; test one at a time "
                        "so the next round shows what helped")
    elif " and " in f" {described.lower()} ":
        warnings.append(f"{label}: 'change' contains \"and\"; make sure it is one change")


def check_bot_players(label: str, rnd: dict, minimum: int, problems: list[str],
                      warnings: list[str]) -> None:
    runs = whole(rnd.get("bot_runs"))
    if runs is None:
        problems.append(f"{label}: 'bot_runs' must be a whole number of bot playthroughs")
    elif runs < minimum:
        problems.append(f"{label}: {runs} bot run(s); this scope needs at least {minimum} per "
                        "round (common practice)")
    if text(rnd.get("bot_log")) is None:
        problems.append(f"{label}: 'bot_log' must name the JSONL log the measures come from")
    measures = rnd.get("measures")
    check_measures(label, measures, None, problems)
    if isinstance(measures, dict) and "skill_gap" in measures and \
            text(rnd.get("greedy_rule")) is None:
        warnings.append(f"{label}: no 'greedy_rule': say in one sentence how the greedy bot "
                        "chooses, because the skill gap and the choice shares measure that rule "
                        "as much as the game")


def check_round(rnd: dict, expected: int, minimum: int, problems: list[str],
                warnings: list[str], mode: str = "people",
                pending_ok: bool = False) -> tuple[str | None, bool]:
    """Check one round; return its decision and whether only the author tested it."""
    label = f"round {expected}"
    if whole(rnd.get("round")) != expected:
        problems.append(f"{label}: 'round' must be {expected} (rounds are numbered 1..n "
                        f"in order); got {rnd.get('round')!r}")
    if parse_date(rnd.get("date")) is None:
        problems.append(f"{label}: 'date' must be a date like 2026-11-02")
    build = rnd.get("build")
    if not (isinstance(build, str) and build in BUILDS):
        problems.append(f"{label}: 'build' must be one of {', '.join(sorted(BUILDS))}; "
                        f"got {build!r}")
    if mode == "bot":
        if build == "paper":
            problems.append(f"{label}: a bot cannot play a paper test; use greybox or "
                            "engine_prototype")
        check_bot_players(label, rnd, minimum, problems, warnings)
        return check_decision(label, rnd, problems, warnings, pending_ok), False
    testers = whole(rnd.get("testers"))
    first = whole(rnd.get("first_time_testers"))
    if testers is None:
        problems.append(f"{label}: 'testers' must be a whole number from 0 to {MAX_COUNT:,}")
        testers = None
    elif testers < minimum:
        problems.append(f"{label}: {testers} tester(s); this scope needs at least {minimum} "
                        "per round (common practice)")
    if first is None:
        problems.append(f"{label}: 'first_time_testers' must be a whole number")
    elif first < 1:
        problems.append(f"{label}: no first-time tester; people who know the game cannot "
                        "show whether a newcomer finds it fun")
    elif testers is not None and first > testers:
        problems.append(f"{label}: first_time_testers ({first}) is more than testers "
                        f"({testers})")
    sources = rnd.get("tester_sources")
    self_only = False
    if sources is not None:
        if not isinstance(sources, list) or not sources or \
                not all(isinstance(s, str) and s in SOURCES for s in sources):
            problems.append(f"{label}: 'tester_sources' must list some of "
                            f"{', '.join(sorted(SOURCES))}")
        else:
            self_only = set(sources) == {"self"}
            if self_only and first is not None and first > 0:
                problems.append(f"{label}: tested only by the author but claims "
                                f"{first} first-time tester(s)")
    check_measures(label, rnd.get("measures"), testers, problems)
    return check_decision(label, rnd, problems, warnings, pending_ok), self_only


def check_decision(label: str, rnd: dict, problems: list[str], warnings: list[str],
                   pending_ok: bool = False) -> str | None:
    for key in ("observations",):
        value = rnd.get(key)
        if value is not None and not (isinstance(value, list)
                                      and all(isinstance(v, str) for v in value)):
            problems.append(f"{label}: '{key}' must be a list of strings")
    decision = rnd.get("decision")
    if decision == PENDING and pending_ok:
        return PENDING
    if not (isinstance(decision, str) and decision in DECISIONS):
        problems.append(f"{label}: 'decision' must be keep, change or kill (or pending, in "
                        f"the last round of an open gate); got {decision!r}")
        decision = None
    if text(rnd.get("reason")) is None:
        problems.append(f"{label}: needs a 'reason' for its decision")
    if decision == "change":
        check_change(label, rnd.get("change"), problems, warnings)
    return decision


def check(gate: dict) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    scope = gate.get("scope")
    if not (isinstance(scope, str) and scope in SCOPES):
        problems.append(f"scope: must be one of {', '.join(SCOPES)}; got {scope!r}")
        scope = "indie"
    mode = gate.get("mode", "people")
    if mode not in MODES:
        problems.append(f"mode: must be people or bot; got {mode!r}")
        mode = "people"
    minimum = MIN_BOT_RUNS[scope] if mode == "bot" else MIN_TESTERS[scope]
    if text(gate.get("game")) is None:
        warnings.append("game: no name; add it so the gate file is easy to recognise")
    hypotheses = check_hypotheses(gate, problems, warnings)

    decisions: list[str | None] = []
    self_only_rounds = 0
    previous = None
    for index, rnd in enumerate(gate["rounds"], start=1):
        if not isinstance(rnd, dict):
            problems.append(f"round {index}: must be an object")
            decisions.append(None)
            continue
        decision, self_only = check_round(rnd, index, minimum, problems, warnings, mode,
                                          index == len(gate["rounds"])
                                          and gate.get("verdict") == "open")
        decisions.append(decision)
        self_only_rounds += self_only
        when = parse_date(rnd.get("date"))
        if when and previous and when < previous:
            problems.append(f"round {index}: date {when} is before round {index - 1}")
        previous = when or previous
        if decision in {"keep", "kill"} and index < len(gate["rounds"]):
            warnings.append(f"round {index}: decision '{decision}' but more rounds follow; "
                            "a keep or kill ends the gate")
    rounds = len(gate["rounds"])
    if rounds > ROUND_LIMIT[scope]:
        warnings.append(f"{rounds} rounds, above the {ROUND_LIMIT[scope]} planned for {scope} "
                        "(common practice): " + ("the reviewer decides keep or kill now"
                                                 if mode == "bot" else
                                                 "ask whether to keep iterating or try another "
                                                 "idea"))

    verdict = gate.get("verdict")
    if not (isinstance(verdict, str) and verdict in VERDICTS):
        problems.append(f"verdict: must be open, passed or killed; got {verdict!r}")
        verdict = None
    confirmed = gate.get("owner_confirmed", False if mode == "bot" else None)
    if not isinstance(confirmed, bool):
        problems.append("owner_confirmed: must be true or false")
        confirmed = False
    reviewed = gate.get("reviewer_confirmed", False)
    if not isinstance(reviewed, bool):
        problems.append("reviewer_confirmed: must be true or false")
        reviewed = False
    last = decisions[-1] if decisions else None
    if verdict == "passed":
        if last != "keep":
            problems.append(f"verdict 'passed' needs the last round's decision 'keep'; "
                            f"got {last!r}")
        last_round = gate["rounds"][-1] if rounds else None
        measures = last_round.get("measures") if isinstance(last_round, dict) else None
        core = BOT_CORE if mode == "bot" else CORE_MEASURES
        missing = [m for m in core if not isinstance(measures, dict) or m not in measures]
        if rounds and missing:
            problems.append("verdict 'passed' needs these measures in the last round: "
                            + ", ".join(missing))
        if mode == "bot":
            problems += band_problems(measures if isinstance(measures, dict) else {})
            if isinstance(measures, dict) and "exploit_gain" not in measures:
                warnings.append("no exploit_gain: no run tried a fixed opening or a planned "
                                "failure, so nobody knows whether one is the best plan")
            warnings.append("passed by bot playthroughs and a reviewer agent, not by people; "
                            "watch first-time players before spending money on the game")
            if not reviewed:
                warnings.append("bot verdict 'passed' is not confirmed by a fresh reviewer yet")
        elif rounds and self_only_rounds == rounds:
            problems.append("verdict 'passed' but every round was tested only by the author; "
                            "test with people who have not seen the game")
        if mode == "people" and not confirmed:
            warnings.append("verdict 'passed' is not confirmed by the owner yet; ask the "
                            "verdict card before content production")
    elif verdict == "killed":
        if last != "kill":
            problems.append(f"verdict 'killed' needs the last round's decision 'kill'; "
                            f"got {last!r}")
        if text(gate.get("verdict_reason")) is None:
            problems.append("verdict 'killed' needs a 'verdict_reason': what was learned")
    elif verdict == "open" and last in {"keep", "kill"}:
        warnings.append(f"last round decided '{last}' but the verdict is still open; "
                        + ("write the reviewer's verdict" if mode == "bot"
                           else "ask the verdict card"))
    if verdict == "passed" and text(gate.get("verdict_reason")) is None:
        warnings.append("verdict 'passed' has no 'verdict_reason'")

    data = {"game": gate.get("game") if isinstance(gate.get("game"), str) else None,
            "scope": scope, "min_testers": minimum, "hypotheses": hypotheses,
            "rounds": rounds, "last_decision": last, "verdict": verdict,
            "owner_confirmed": confirmed, "mode": mode, "reviewer_confirmed": reviewed,
            "confirmed": confirmed if mode == "people" else reviewed}
    return problems, warnings, data


def band_problems(measures: dict) -> list[str]:
    found = []
    for key, (low, high) in BOT_BANDS.items():
        value = number(measures.get(key))
        if value is not None and not low <= value <= high:
            found.append(f"verdict 'passed' needs {key} from {low} to {high} (common "
                         f"practice); the last round has {value}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", default=DEFAULT_PATH,
                        help=f"fun gate file (default {DEFAULT_PATH})")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--require-passed", action="store_true",
                        help="also fail unless the verdict is passed and confirmed (owner in "
                             "people mode, reviewer in bot mode)")
    args = parser.parse_args(argv)
    try:
        gate = load(Path(args.path))
        problems, warnings, data = check(gate)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {exc}")
        return 2
    if args.require_passed and not (data["verdict"] == "passed" and data["confirmed"]):
        who = "owner_confirmed" if data["mode"] == "people" else "reviewer_confirmed"
        problems.append(f"gate not passed: verdict {data['verdict']!r}, {who} "
                        f"{data['confirmed']}; content production waits for a passed, "
                        "confirmed gate (find-the-fun)")
    ok = not problems
    summary = (f"Fun gate checks pass: verdict {data['verdict']}, {data['rounds']} round(s), "
               f"{data['mode']} mode, confirmed: {str(data['confirmed']).lower()}." if ok
               else f"{len(problems)} fun-gate problem(s).")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None if ok else "find-the-fun"}, indent=2,
                         ensure_ascii=False))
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
