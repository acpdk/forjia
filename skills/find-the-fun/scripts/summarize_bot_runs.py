#!/usr/bin/env python3
"""Turn bot playthrough logs into the measures of a bot-mode fun-gate round.

Reads one or more JSONL files (or folders of them) written by the playtest harness. One event per
line (format: references/bot-fun-gate.md):

  {"run": "r1", "t": 0.0, "event": "run_start", "policy": "random",
   "actions_available": ["jump", "dash", "lamp"]}
  {"run": "r1", "t": 2.4, "event": "action", "action": "jump"}
  {"run": "r1", "t": 5.0, "event": "choice", "group": "wick", "option": "long",
   "options": ["long", "bright", "steady"]}
  {"run": "r1", "t": 9.1, "event": "success", "what": "found secret"}
  {"run": "r1", "t": 15.0, "event": "fail", "what": "oil ran out"}
  {"run": "r1", "t": 40.2, "event": "stuck", "where": "floor 2 east door"}
  {"run": "r1", "t": 61.0, "event": "run_end", "result": "win"}

Prints the measures to paste into the round: bot_runs, completion_rate (runs that end in a win),
stuck_rate (runs with a stuck event or a timeout, over the runs that read the screen),
action_variety_rate (mean share of the available actions each run used),
median_seconds_to_first_success, median_seconds_played and fails_per_run, plus the places where
bots got stuck most.

Any other event with run, t and a name is somebody else's (states and audio for the audio map, the
steps of `forjia play run`, the game's own): it is counted in other_events and read no further. A
misspelt name shows up there.

Depth measures, from the bot policy on run_start (scripted, explore, random, greedy, single, rote,
fail-first):
skill_gap (win rate of greedy runs minus random runs: playing well must pay off),
single_action_win_rate (single runs repeat one action and should almost never win: the rate of the
action that wins most, because an average over actions that never win hides the one that does; every
action's rate is in single_actions, and one with under 10 runs says "too few runs" there and leaves
single_action_win_rate out: one lucky win is not a strategy), exploit_gain (win rate of the best of
the rote runs, a fixed opening that reads nothing, and the fail-first runs, a loss on
purpose, minus the greedy one: neither may be the best plan), and
unbalanced_choices (choice groups where one option is taken in more than 80% of picks or an
offered option in under 5%, once a group has 20 picks; common practice).
Each unbalanced choice also gives its share per policy: one that only the greedy runs take that way
may show the rule of the bot, not the game. Core measures leave
single, rote and fail-first runs out, because they probe for a degenerate strategy, not for how
players play.
stuck_rate also leaves random runs out when there are scripted or greedy ones: pressing keys
without looking gets nowhere in a good game of skill, and says nothing about readable spaces.
Their share is printed apart, as random_stuck_rate.

win_rates says what wins, which picks alone do not show: an option can be taken as often as the
others and still decide the run. `options` compares, among greedy runs, those that took an option
the first time it was offered with those that left it, among offers of the same size; `setups`
gives the win rate per policy of each value the game logged for the run:
  {"run": "r1", "t": 0.1, "event": "setup", "kind": "character", "value": "<id>"}
Each rate comes with its 95% interval, and under 20 runs it is not given (common practice). They
are for reading: no gate fails on them.

Usage: summarize_bot_runs.py PATH [PATH ...] [--json]
Exit codes: 0 measures printed, 1 no complete run found, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import traceback
from collections import Counter
from pathlib import Path

from bot_win_rates import win_rates

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_BYTES = 200_000_000  # bot logs for a large game stay well under this
EVENTS = {"run_start", "action", "choice", "success", "fail", "stuck", "run_end", "setup"}
RESULTS = {"win", "lose", "quit", "timeout"}
POLICIES = {"scripted", "explore", "random", "greedy", "single", "rote", "fail-first"}
EXPLOITS = ("rote", "fail-first")
PROBES = {"single", *EXPLOITS}  # look for a strategy that empties the game, not how people play
SINGLE_MIN_RUNS = 10  # single runs of an action before its win rate is judged; common practice
CHOICE_MIN_PICKS = 20  # picks in a group before its balance is judged; common practice
CHOICE_TOP = 0.8  # one option above this share of picks dominates; common practice
CHOICE_FLOOR = 0.05  # an offered option below this share is dead weight; common practice


class InputError(Exception):
    pass


def files(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            found.append(path)
        else:
            raise InputError(f"not found: {path}")
    if not found:
        raise InputError("no .jsonl bot logs found")
    if sum(p.stat().st_size for p in found) > MAX_BYTES:
        raise InputError("bot logs larger than 200 MB; summarise one round at a time")
    return found


def finite(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def read_runs(paths: list[Path]) -> tuple[dict[str, dict], list[str], Counter]:
    runs: dict[str, dict] = {}
    problems: list[str] = []
    others: Counter = Counter()
    for path in paths:
        try:
            lines = path.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read {path}: {exc}") from exc
        for number, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            where = f"{path.name}:{number}"
            try:
                event = json.loads(line)
            except ValueError:
                problems.append(f"{where}: not JSON")
                continue
            if not isinstance(event, dict) or not isinstance(event.get("event"), str) or \
                    not isinstance(event.get("run"), str) or finite(event.get("t")) is None:
                problems.append(f"{where}: needs 'run' and 'event' (strings) and 't' "
                                "(seconds)")
                continue
            if event["event"] not in EVENTS:
                others[event["event"]] += 1
                continue
            key = f"{path}#{event['run']}"
            run = runs.setdefault(key, {"start": None, "end": None, "result": None,
                                        "available": set(), "used": set(), "first_success":
                                        None, "fails": 0, "stuck": [], "policy": None,
                                        "choices": [], "repeats": None, "error": False,
                                        "setup": {}})
            kind, when = event["event"], float(event["t"])
            if kind == "run_start":
                run["start"] = when
                available = event.get("actions_available", [])
                if isinstance(available, list):
                    run["available"] |= {a for a in available if isinstance(a, str)}
                policy = event.get("policy")
                if policy is not None and policy not in POLICIES:
                    problems.append(f"{where}: 'policy' must be one of "
                                    f"{', '.join(sorted(POLICIES))}")
                run["policy"] = policy if policy in POLICIES else None
                repeats = event.get("repeats")
                run["repeats"] = repeats if isinstance(repeats, str) else None
            elif kind == "choice":
                group, option = event.get("group"), event.get("option")
                options = event.get("options")
                if not isinstance(group, str) or not isinstance(option, str) or \
                        not isinstance(options, list) or option not in options:
                    problems.append(f"{where}: a choice needs 'group', 'option' and the "
                                    "'options' offered, with the option among them")
                else:
                    run["choices"].append((group, option,
                                           tuple(o for o in options if isinstance(o, str))))
            elif kind == "setup":
                name, value = event.get("kind"), event.get("value")
                if not isinstance(name, str) or not isinstance(value, str):
                    problems.append(f"{where}: a setup needs 'kind' and 'value' (strings)")
                elif run["setup"].setdefault(name, value) != value:
                    run["setup"][name] = None
                    problems.append(f"{where}: a second {name} in one run, '{value}'; log it once, "
                                    "when it is settled. This run is left out of that setup")
            elif kind == "action" and isinstance(event.get("action"), str):
                run["used"].add(event["action"])
            elif kind == "success" and run["first_success"] is None:
                run["first_success"] = when
            elif kind == "fail":
                run["fails"] += 1
            elif kind == "stuck":
                run["stuck"].append(str(event.get("where", "unknown")))
            elif kind == "run_end":
                run["end"] = when
                run["error"] = event.get("error") is True
                result = event.get("result")
                run["result"] = result if result in RESULTS else None
                if result not in RESULTS:
                    problems.append(f"{where}: run_end 'result' must be one of "
                                    f"{', '.join(sorted(RESULTS))}")
    return runs, problems, others


def win_rate(runs: list[dict]) -> float | None:
    return sum(r["result"] == "win" for r in runs) / len(runs) if runs else None


def choice_balance(runs: list[dict]) -> list[dict]:
    """Groups where one option dominates or an offered option is almost never taken."""
    picks: dict[str, Counter] = {}
    by_policy: dict[str, dict[str, Counter]] = {}
    offered: dict[str, Counter] = {}
    for run in runs:
        for group, option, options in run["choices"]:
            picks.setdefault(group, Counter())[option] += 1
            by_policy.setdefault(group, {}).setdefault(run["policy"] or "unset",
                                                       Counter())[option] += 1
            offered.setdefault(group, Counter()).update(set(options))
    found = []
    for group, counter in sorted(picks.items()):
        total = sum(counter.values())
        if total < CHOICE_MIN_PICKS:
            continue
        for option in sorted(offered[group]):
            share = counter[option] / total
            if share > CHOICE_TOP or share < CHOICE_FLOOR:
                found.append({"group": group, "option": option, "share": round(share, 3),
                              "problem": "dominant" if share > CHOICE_TOP else "ignored",
                              "share_by_policy": {
                                  policy: round(took[option] / sum(took.values()), 3)
                                  for policy, took in sorted(by_policy[group].items())}})
    return found


def single_actions(runs: list[dict]) -> dict[str, float | str]:
    """The win rate of each action that a single run repeated, with what it needs first, or that it
    has too few runs to tell a strategy from luck."""
    groups: dict[str, list[dict]] = {}
    for run in runs:
        groups.setdefault(run["repeats"] or "+".join(sorted(run["used"])) or "none",
                          []).append(run)
    return {name: round(win_rate(group), 3) if len(group) >= SINGLE_MIN_RUNS else
            f"too few runs ({len(group)} of {SINGLE_MIN_RUNS})"
            for name, group in sorted(groups.items())}


def depth(complete: list[dict]) -> tuple[dict, list[dict]]:
    by_policy = {p: [r for r in complete if r["policy"] == p] for p in POLICIES}
    result = {}
    greedy, random = win_rate(by_policy["greedy"]), win_rate(by_policy["random"])
    if greedy is not None and random is not None:
        result["skill_gap"] = round(greedy - random, 3)
    rates = single_actions(by_policy["single"]).values()
    if rates and not any(isinstance(rate, str) for rate in rates):
        result["single_action_win_rate"] = max(rates)
    exploits = [win_rate(by_policy[p]) for p in EXPLOITS if by_policy[p]]
    if exploits and greedy is not None:
        result["exploit_gain"] = round(max(exploits) - greedy, 3)
    balance = choice_balance([r for r in complete if r["policy"] not in PROBES])
    if any(r["choices"] for r in complete):
        result["unbalanced_choices"] = len({(c["group"], c["option"]) for c in balance})
    return result, balance


def stuck_rate(runs: list[dict]) -> float:
    return round(sum(bool(r["stuck"]) or r["result"] == "timeout" for r in runs) / len(runs), 3)


def measures(runs: dict[str, dict]) -> dict:
    ended = [r for r in runs.values() if r["start"] is not None and r["end"] is not None]
    every = [r for r in ended if not r["error"]]  # a run that broke measured nothing
    complete = [r for r in every if r["policy"] not in PROBES]
    if not complete:
        return {"bot_runs": 0, "errored_runs": len(ended) - len(every)}
    count = len(complete)
    firsts = [r["first_success"] - r["start"] for r in complete
              if r["first_success"] is not None]
    variety = [len(r["used"] & r["available"]) / len(r["available"])
               for r in complete if r["available"]]
    blind = [r for r in complete if r["policy"] == "random"]
    readers = [r for r in complete if r["policy"] != "random"]
    stuck_places = Counter(place for r in complete for place in r["stuck"])
    result = {
        "bot_runs": count,
        "completion_rate": round(sum(r["result"] == "win" for r in complete) / count, 3),
        "stuck_rate": stuck_rate(readers or complete),
        "median_seconds_played": round(statistics.median(r["end"] - r["start"]
                                                         for r in complete), 1),
        "fails_per_run": round(sum(r["fails"] for r in complete) / count, 2),
    }
    if blind and readers:
        result["random_stuck_rate"] = stuck_rate(blind)
    if variety:
        result["action_variety_rate"] = round(statistics.fmean(variety), 3)
    if firsts:
        result["median_seconds_to_first_success"] = round(statistics.median(firsts), 1)
    extra, balance = depth(every)
    result.update(extra)
    return {"measures": result, "stuck_places": stuck_places.most_common(5),
            "choices": balance,
            "win_rates": win_rates(complete),
            "single_actions": single_actions([r for r in every if r["policy"] == "single"]),
            "policies": dict(sorted(Counter(
                r["policy"] or "unset" for r in every).items())),
            "errored_runs": len(ended) - len(every),
            "incomplete_runs": len(runs) - len(ended)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="JSONL files or folders of them")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        runs, problems, others = read_runs(files(args.paths))
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}}) if args.json
              else f"error: {exc}")
        return 2
    data = measures(runs)
    ok = bool(data.get("measures"))
    summary = (f"{data['measures']['bot_runs']} complete bot run(s) summarised." if ok
               else "No complete run (run_start and run_end) in the logs.")
    problems = [f"single action {name}: {rate}, so it is not judged; play it with other seeds"
                for name, rate in data.get("single_actions", {}).items()
                if isinstance(rate, str)] + problems
    if data["errored_runs"]:
        problems.insert(0, f"{data['errored_runs']} run(s) ended in an error and are left out: "
                        "fix the cause in `reason` of run_end and play them again")
    data["problems"] = problems[:50]
    data["other_events"] = dict(sorted(others.items()))
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data}, indent=2,
                         ensure_ascii=False))
    else:
        print(summary)
        if ok:
            print(json.dumps(data["measures"], indent=2))
            for row in data["win_rates"]["options"]:
                if row["verdict"] in ("stronger", "weaker"):
                    print(f"  {row['group']} {row['option']}: {row['verdict']}, "
                          f"{row['gain']:+.0%} wins ({row['low']:+.0%} to {row['high']:+.0%})")
        for line in problems[:50]:
            print(f"  problem: {line}")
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
