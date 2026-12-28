"""The progression, variations and choices the card promises are met in play."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from fun_card import card_ids
from fun_files import InputError, read_json
from fun_play import read_events

LOOP_REPEATS = 3  # successes in one run: the loop ran more than once (common practice)
SUCCESS_KINDS = 2  # distinct success `what` values over all runs (common practice)
MIN_OPTIONS = 2  # a choice the bot only ever saw one way is not a choice


def answered(events: list[dict], question: str) -> bool:
    """The run opened the question and closed it later."""
    states = [e.get("state") for e in events
              if e.get("event") == "question" and e.get("id") == question]
    return "open" in states and "closed" in states[states.index("open"):]


def depth_problems(card: dict, runs: dict[str, list[dict]]) -> tuple[list[str], dict]:
    """What the card promises that the bot never met while playing."""
    events = [e for evs in runs.values() for e in evs]
    reached = {e.get("id") for e in events if e.get("event") == "progress"}
    seen = {e.get("id") for e in events if e.get("event") == "context"}
    options: dict[str, set] = defaultdict(set)
    for e in events:
        if e.get("event") == "choice" and isinstance(e.get("group"), str):
            options[e["group"]].add(json.dumps(e.get("option"), sort_keys=True))
    problems = []
    steps = card_ids(card, "progression")
    if not steps:
        problems.append("the card has no progression ids: run `fun_review.py loop` first")
    for sid in steps:
        if sid not in reached:
            problems.append(f"progression step {sid!r} never reached: no bot run logged "
                            f"{{\"event\": \"progress\", \"id\": \"{sid}\"}}; play further (a "
                            "longer or full-game route) or build the step")
    for vid in card_ids(card, "variation"):
        if vid not in seen:
            problems.append(f"variation {vid!r} never appeared: no bot run logged "
                            f"{{\"event\": \"context\", \"id\": \"{vid}\"}}; the context "
                            "never changes in play")
    for cid in card_ids(card, "choices"):
        taken = len(options.get(cid, ()))
        if taken == 0:
            problems.append(f"choice {cid!r} never offered: no `choice` event with group "
                            f"{cid!r}")
        elif taken < MIN_OPTIONS:
            problems.append(f"choice {cid!r}: the bots only ever took one option; give it two "
                            "real options and play it with a random or greedy run too")
    problems += [f"question {qid!r}: no run opened it and then closed it (`question` events with "
                 "state open, then closed); the player never wonders, or never finds out"
                 for qid in card_ids(card, "questions") if not any(
                     answered(evs, qid) for evs in runs.values())]
    best = max((sum(e.get("event") == "success" for e in evs) for evs in runs.values()),
               default=0)
    kinds = {json.dumps(e.get("what"), sort_keys=True) for e in events
             if e.get("event") == "success"}
    if best < LOOP_REPEATS:
        problems.append(f"the loop never repeats: at most {best} success event(s) in one run, "
                        f"need {LOOP_REPEATS}")
    if len(kinds) < SUCCESS_KINDS:
        problems.append(f"{len(kinds)} kind(s) of success over every run (the `what` of "
                        f"`success` events), need {SUCCESS_KINDS}: one repeated goal is a demo")
    data = {"progression": {"planned": len(steps), "reached": len(set(steps) & reached)},
            "variation": {"planned": len(card_ids(card, "variation")),
                          "seen": len(set(card_ids(card, "variation")) & seen)},
            "choices": {cid: len(options.get(cid, ())) for cid in card_ids(card, "choices")},
            "most_successes_in_a_run": best, "success_kinds": len(kinds), "runs": len(runs)}
    return problems, data


def depth(args) -> tuple[bool, str, dict, list[str]]:
    card = read_json(Path(args.card), "core-loop card")
    if not isinstance(card, dict):
        raise InputError(f"{args.card}: must be a JSON object")
    problems, data = depth_problems(card, read_events(args.logs))
    ok = not problems
    summary = ("the game shows its depth in play: every progression step, variation and "
               "choice was met by the bots" if ok else
               f"{len(problems)} depth problem(s): the card promises more than the game plays")
    return ok, summary, {**data, "problems": problems}, []
