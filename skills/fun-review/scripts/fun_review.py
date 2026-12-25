#!/usr/bin/env python3
"""Review whether a game is fun to play: the core-loop card, measured play, the reviewer's scores.

Subcommands (each prints one JSON object with --json):
  loop CARD [--scope S]        the core-loop card (docs/core-loop.json) is complete before any
                               code: 3-5 loop steps, a loop length, why it is fun tied to a
                               pillar and an aesthetic, a first-minute plan, choices with
                               trade-offs, context changes, reference games backed by lesson
                               ids from the design-lessons catalogue, and every core
                               anti-pattern answered, and the depth plan: a
                               progression of steps and ids on every choice and
                               variation, so play can prove them. With --curiosity it also
                               needs the questions the player carries: one open at every
                               step until the last, each answered at a later step
  depth CARD LOG...            the game has depth in play, not only on the card: the bot
                               logs reach every progression step, see every variation,
                               take every choice with two options or more, and repeat the
                               loop (3 successes in one run, 2 kinds of success), and
                               open and answer every question of the card
  play LOG... [--out REVIEW]   bot logs (JSONL, find-the-fun bot log format) meet the play
                               rules: time to first action and first success, longest stretch
                               with nothing happening, the same success repeated, time from a
                               fail back to play, rooms where fails spike. With --out, write
                               the review file with the measures, the failed rules, the score
                               caps they set and an empty score per rubric dimension; scores
                               already written are kept
  verdict REVIEW [--floor N]   the fresh reviewer's scores are complete and honest: every
                               dimension 0-4 (or "n/a" with a reason, at most 2), evidence on
                               every score, a gap under 4, lesson ids that exist, no score above
                               the cap a failed play rule set, none under the floor

Bot log events read by play (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "run_start", "policy": "random"}
  {"run": "r1", "t": 1.2, "event": "action", "action": "jump"}
  {"run": "r1", "t": 9.0, "event": "success", "what": "coin", "room": "r1"}
  {"run": "r1", "t": 20.0, "event": "fail", "what": "fell", "room": "r2"}
  {"run": "r1", "t": 22.0, "event": "choice", "group": "upgrade", "option": "dash"}
  {"run": "r1", "t": 40.0, "event": "progress", "id": "floor-2"}
  {"run": "r1", "t": 41.0, "event": "context", "id": "moths"}
  {"run": "r1", "t": 42.0, "event": "question", "id": "who-lives-here", "state": "open"}
  {"run": "r1", "t": 95.0, "event": "run_end", "result": "win"}
The game logs `progress` when the player reaches a step of the card's progression, `context`
when a variation of the card first appears, `choice` with the card's choice id as `group`, and
`question` with state `open` when the player first meets what makes them wonder, `closed` when
the game answers it.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import statistics
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

CATALOGUE = Path(__file__).resolve().parents[2] / "design-lessons" / "assets" / "lessons.json"
DIMENSIONS = ("core_loop", "first_minute", "choices", "mastery", "feel", "pacing", "variety",
              "fairness", "rewards", "respect")
MAX_NA = 2
FLOOR = 2  # 2 is "competent" on the rubric; under it the game reads as a prototype
CAP = 2  # a dimension whose play rule failed scores at most "competent" until it passes
MAX_BYTES = 50_000_000
AESTHETICS = ("sensation", "fantasy", "narrative", "challenge", "fellowship", "discovery",
              "expression", "submission")  # MDA (Hunicke, LeBlanc, Zubek 2004)
LOOP_STEPS = (3, 5)  # design-pillars default: 3-5 actions
LOOP_SECONDS = (5, 300)  # design-pillars default: every 30 s to a few minutes
MIN_REFERENCES = {"jam": 1, "indie": 2, "aa": 3, "aaa": 3}
MIN_VARIATIONS = {"jam": 1, "indie": 2, "aa": 3, "aaa": 4}
# Steps of growth (levels, waves, unlocks, harder rules) the card plans; common practice: a jam
# game that never changes after its first minute reads as a demo, not a game.
MIN_PROGRESSION = {"jam": 3, "indie": 4, "aa": 5, "aaa": 6}
LOOP_REPEATS = 3  # successes in one run: the loop ran more than once (common practice)
SUCCESS_KINDS = 2  # distinct success `what` values over all runs (common practice)
MIN_OPTIONS = 2  # a choice the bot only ever saw one way is not a choice
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
# Anti-patterns every core-loop card answers before code: avoided (how) or accepted (why).
CORE_ANTI_PATTERNS = ("same-loop-same-context", "obvious-best-choice", "flat-intensity",
                      "floaty-or-laggy-controls", "cheap-deaths-long-restarts",
                      "grind-as-filler", "unskippable-tutorial")
# Play rules: measure (median over runs), limit, the rubric dimension a failure caps, lessons.
RULES = (
    {"id": "first_action", "measure": "seconds_to_first_action", "max": 10.0,
     "dimension": "first_minute", "lessons": ["teach-through-the-first-level",
                                               "unskippable-tutorial"],
     "why": "the player acts within 10 s of the start (common practice)"},
    {"id": "first_success", "measure": "seconds_to_first_success", "max": 60.0,
     "dimension": "first_minute", "lessons": ["vary-the-thirty-seconds"],
     "why": "a first win inside the first minute (common practice)"},
    {"id": "longest_quiet", "measure": "longest_quiet_seconds", "max": 90.0,
     "dimension": "pacing", "lessons": ["flat-intensity", "peaks-and-valleys"],
     "why": "no stretch over 90 s without a success, fail or choice: twice the 45 s rest of the "
            "Left 4 Dead director (Booth 2009); common practice"},
    {"id": "same_success_streak", "measure": "same_success_streak", "max": 10,
     "dimension": "variety", "lessons": ["same-loop-same-context", "vary-the-thirty-seconds"],
     "why": "at most 10 identical successes in a row before the context changes (common "
            "practice)"},
    {"id": "retry_time", "measure": "seconds_fail_to_play", "max": 5.0,
     "dimension": "fairness", "lessons": ["instant-retry", "cheap-deaths-long-restarts"],
     "why": "back in control within 5 s of a fail (common practice)"},
    {"id": "difficulty_spike", "measure": "spike_rooms", "max": 0,
     "dimension": "fairness", "lessons": ["playtest-then-ease"],
     "why": "no room with at least 5 fails and 3 times the median fails per room (common "
            "practice)"},
)
# Measures every round must have, and the bot log event each one needs.
REQUIRED_MEASURES = {"seconds_to_first_action": "action", "seconds_to_first_success": "success",
                     "longest_quiet_seconds": "run_start and run_end"}
SPIKE_FACTOR = 3.0
SPIKE_MIN_FAILS = 5
MEANINGFUL = ("success", "fail", "choice")


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 50 MB")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InputError(f"{path}: not UTF-8 JSON ({exc})") from exc


def lesson_ids(path: Path) -> set[str]:
    data = read_json(path, "design-lessons catalogue")
    lessons = data.get("lessons") if isinstance(data, dict) else None
    if not isinstance(lessons, list):
        raise InputError(f"{path}: no 'lessons' list")
    return {e["id"] for e in lessons if isinstance(e, dict) and isinstance(e.get("id"), str)}


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


# ---------------------------------------------------------------- loop

def question_problems(questions, steps: list[str]) -> list[str]:
    """Curiosity pulls a player on: they know enough to wonder, and the answer is still ahead."""
    if not isinstance(questions, list) or not questions:
        return ["questions: what the player wants to find out, each with 'id', 'ask', 'answer', "
                "and the progression ids where it 'opens' and 'closes'"]
    problems, waiting = id_problems(questions, "questions"), set()
    for i, question in enumerate(questions):
        question = question if isinstance(question, dict) else {}
        if not str(question.get("ask", "")).strip().endswith("?") or not text(
                question.get("answer")):
            problems.append(f"questions[{i}]: 'ask' must be a question the player would ask, and "
                            "'answer' what they find out")
        opens, closes = question.get("opens"), question.get("closes")
        if opens not in steps or closes not in steps or steps.index(opens) >= steps.index(closes):
            problems.append(f"questions[{i}]: 'opens' and 'closes' must be progression ids, and it "
                            "closes at a later step than it opens")
            continue
        waiting |= set(steps[steps.index(opens):steps.index(closes)])
    idle = [step for step in steps[:-1] if step not in waiting]
    if idle:
        problems.append(f"questions: nothing to wonder about at {', '.join(idle)}; open a question "
                        "there before the last one closes")
    return problems


def check_loop(card: dict, scope: str, known: set[str], curiosity: bool = False) -> list[str]:
    problems: list[str] = []
    pillars = card.get("pillars")
    if not (isinstance(pillars, list) and pillars and all(text(p) for p in pillars)):
        problems.append("pillars: list the pillar ids from docs/design.md")
        pillars = []
    steps = card.get("loop")
    low, high = LOOP_STEPS
    if not (isinstance(steps, list) and low <= len(steps) <= high
            and all(isinstance(s, dict) and text(s.get("step")) for s in steps)):
        problems.append(f"loop: {low}-{high} steps, each an object with a 'step' sentence")
    seconds = card.get("loop_seconds")
    if not (number(seconds) and LOOP_SECONDS[0] <= seconds <= LOOP_SECONDS[1]):
        problems.append(f"loop_seconds: one pass of the loop takes {LOOP_SECONDS[0]}-"
                        f"{LOOP_SECONDS[1]} s; got {seconds!r}")
    why = card.get("why_fun")
    if not isinstance(why, dict) or not text(why.get("text")):
        problems.append("why_fun.text: say why the loop is fun in one sentence "
                        "('players enjoy X because Y')")
    else:
        if why.get("pillar") not in pillars:
            problems.append("why_fun.pillar: name one of the card's pillars")
        if why.get("aesthetic") not in AESTHETICS:
            problems.append(f"why_fun.aesthetic: one of {', '.join(AESTHETICS)}")
    first = card.get("first_minute")
    if not isinstance(first, dict) or not text(first.get("plan")):
        problems.append("first_minute.plan: what the player does in the first minute")
    else:
        for key, rule in (("first_action_s", RULES[0]), ("first_success_s", RULES[1])):
            value = first.get(key)
            if not (number(value) and 0 <= value <= rule["max"]):
                problems.append(f"first_minute.{key}: planned seconds, at most {rule['max']:g}")
    choices = card.get("choices")
    if not isinstance(choices, list) or not choices:
        problems.append("choices: at least one choice the loop asks the player to make")
    else:
        for i, choice in enumerate(choices):
            for key in ("tradeoff", "best_when", "feedback"):
                if not (isinstance(choice, dict) and text(choice.get(key))):
                    problems.append(f"choices[{i}].{key}: needed (interesting-decisions)")
    variations = card.get("variation")
    need = MIN_VARIATIONS[scope]
    if not (isinstance(variations, list) and len(variations) >= need and all(
            isinstance(v, dict) and text(v.get("change")) and isinstance(v.get("after_loops"), int)
            and not isinstance(v.get("after_loops"), bool) and v["after_loops"] > 0
            for v in variations)):
        problems.append(f"variation: at least {need} context changes, each with 'change' and "
                        "'after_loops' (vary-the-thirty-seconds)")
    progression = card.get("progression")
    need = MIN_PROGRESSION[scope]
    if not (isinstance(progression, list) and len(progression) >= need and all(
            isinstance(p, dict) and text(p.get("change")) for p in progression)):
        problems.append(f"progression: at least {need} steps for scope {scope}, each with an "
                        "'id' and a 'change' (what is new or harder from that step: a level, a "
                        "wave, an unlock, a rule); a game that never grows is a demo")
    for key in ("choices", "variation", "progression"):
        problems += id_problems(card.get(key), key)
    if curiosity or "questions" in card:
        problems += question_problems(card.get("questions"), card_ids(card, "progression"))
    refs = card.get("references")
    need = MIN_REFERENCES[scope]
    if not isinstance(refs, list) or len(refs) < need:
        problems.append(f"references: at least {need} reference game(s) for scope {scope}")
        refs = refs if isinstance(refs, list) else []
    for i, ref in enumerate(refs):
        if not (isinstance(ref, dict) and text(ref.get("game"))
                and text(ref.get("what_it_does_well"))):
            problems.append(f"references[{i}]: needs 'game' and 'what_it_does_well'")
            continue
        ids = ref.get("lessons")
        if not (isinstance(ids, list) and ids):
            problems.append(f"references[{i}].lessons: at least one design-lessons id")
            continue
        for lid in ids:
            if lid not in known:
                problems.append(f"references[{i}].lessons: unknown lesson id {lid!r}")
    answered = card.get("anti_patterns")
    answered = answered if isinstance(answered, dict) else {}
    for lid in CORE_ANTI_PATTERNS:
        entry = answered.get(lid)
        if text(entry):
            continue
        if isinstance(entry, dict) and text(entry.get("accepted")):
            continue
        problems.append(f"anti_patterns.{lid}: say how the loop avoids it, or "
                        "{\"accepted\": \"reason\"}")
    for lid in answered:
        if lid not in known:
            problems.append(f"anti_patterns: unknown lesson id {lid!r}")
    return problems


def id_problems(entries, key: str) -> list[str]:
    """Every entry has a unique lower-case id the game logs, so play can prove it."""
    if not isinstance(entries, list):
        return []
    problems, seen = [], set()
    for i, entry in enumerate(entries):
        value = entry.get("id") if isinstance(entry, dict) else None
        if not (isinstance(value, str) and ID.match(value)):
            problems.append(f"{key}[{i}].id: a lower-case id the game logs in its "
                            f"{EVENT_OF[key]} event (letters, digits, '-', '_', '.')")
        elif value in seen:
            problems.append(f"{key}[{i}].id: {value!r} is used twice")
        else:
            seen.add(value)
    return problems


EVENT_OF = {"choices": "choice (as group)", "variation": "context", "progression": "progress",
            "questions": "question"}


def loop(args) -> tuple[bool, str, dict, list[str]]:
    card = read_json(Path(args.card), "core-loop card")
    if not isinstance(card, dict):
        raise InputError(f"{args.card}: must be a JSON object")
    known = lesson_ids(Path(args.catalogue))
    problems = check_loop(card, args.scope, known, args.curiosity)
    ok = not problems
    summary = ("core-loop card complete: build the greybox" if ok
               else f"{len(problems)} problem(s) in the core-loop card")
    return ok, summary, {"problems": problems}, []


# ---------------------------------------------------------------- play

def read_events(paths: list[str]) -> dict[str, list[dict]]:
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
    runs: dict[str, list[dict]] = defaultdict(list)
    for path in found:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 50 MB")
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        for line_no, line in enumerate(content.splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{line_no}: not JSON ({exc})") from exc
            if not isinstance(event, dict) or not number(event.get("t")):
                raise InputError(f"{path}:{line_no}: event needs a numeric t")
            runs[f"{path}:{event.get('run', '?')}"].append(event)
    for events in runs.values():
        events.sort(key=lambda e: e["t"])
    return runs


def run_measures(events: list[dict]) -> dict:
    start = next((e["t"] for e in events if e.get("event") == "run_start"), events[0]["t"])
    end = next((e["t"] for e in reversed(events) if e.get("event") == "run_end"),
               events[-1]["t"])
    kinds = [e.get("event") for e in events]
    first_action = next((e["t"] - start for e in events if e.get("event") == "action"), None)
    first_success = next((e["t"] - start for e in events if e.get("event") == "success"), None)
    marks = [start] + [e["t"] for e in events if e.get("event") in MEANINGFUL] + [end]
    quiet = max((b - a for a, b in itertools.pairwise(marks)), default=0.0)
    streak = best = 0
    last = None
    for e in events:
        if e.get("event") != "success":
            continue
        key = (e.get("what"), e.get("room"))
        streak = streak + 1 if key == last else 1
        last = key
        best = max(best, streak)
    retries = []
    for i, e in enumerate(events):
        if e.get("event") != "fail":
            continue
        nxt = next((n["t"] for n in events[i + 1:] if n.get("event") == "action"), None)
        if nxt is not None:
            retries.append(nxt - e["t"])
    return {"seconds_to_first_action": first_action, "seconds_to_first_success": first_success,
            "longest_quiet_seconds": round(quiet, 2), "same_success_streak": best,
            "seconds_fail_to_play": statistics.median(retries) if retries else None,
            "fails": kinds.count("fail"), "successes": kinds.count("success")}


def spike_rooms(runs: dict[str, list[dict]]) -> list[str]:
    fails = Counter(e["room"] for events in runs.values() for e in events
                    if e.get("event") == "fail" and isinstance(e.get("room"), str))
    if len(fails) < 2:
        return []
    middle = statistics.median(fails.values())
    return sorted(room for room, n in fails.items()
                  if n >= SPIKE_MIN_FAILS and n >= SPIKE_FACTOR * middle)


def median_of(per_run: list[dict], key: str):
    values = [m[key] for m in per_run if m[key] is not None]
    return round(statistics.median(values), 2) if values else None


def play(args) -> tuple[bool, str, dict, list[str]]:
    runs = read_events(args.logs)
    per_run = [run_measures(events) for events in runs.values()]
    measures = {key: median_of(per_run, key) for key in
                ("seconds_to_first_action", "seconds_to_first_success",
                 "longest_quiet_seconds", "same_success_streak", "seconds_fail_to_play")}
    spikes = spike_rooms(runs)
    measures["spike_rooms"] = len(spikes)
    measures["runs"] = len(runs)
    problems, warnings, failed = [], [], []
    for rule in RULES:
        value = measures[rule["measure"]]
        if value is None:
            if rule["measure"] in REQUIRED_MEASURES:
                problems.append(f"{rule['id']}: not measured; the harness must log "
                                f"{REQUIRED_MEASURES[rule['measure']]} events")
                failed.append(rule["id"])
            else:
                warnings.append(f"{rule['id']}: not measured in these logs")
            continue
        if value > rule["max"]:
            extra = f" ({', '.join(spikes)})" if rule["id"] == "difficulty_spike" else ""
            problems.append(f"{rule['id']}: {rule['measure']} is {value:g}, limit "
                            f"{rule['max']:g}{extra}; {rule['why']}; lessons: "
                            f"{', '.join(rule['lessons'])}")
            failed.append(rule["id"])
    data = {"measures": measures, "spike_rooms": spikes, "failed_rules": failed,
            "problems": problems}
    if args.out:
        write_review(Path(args.out), args.logs, sorted(runs.values(), key=repr), measures, failed)
        data["review"] = args.out
    ok = not problems
    summary = (f"{len(runs)} run(s) meet every play rule" if ok
               else f"{len(problems)} play rule(s) failed over {len(runs)} run(s)")
    return ok, summary, data, warnings


# ---------------------------------------------------------------- depth

def card_ids(card: dict, key: str) -> list[str]:
    entries = card.get(key) if isinstance(card.get(key), list) else []
    return [e["id"] for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)]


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


def write_review(out: Path, logs: list[str], runs: list[list[dict]], measures: dict,
                 failed: list[str]) -> None:
    old = {}
    if out.is_file():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            old = {}
    # A score belongs to the play it judged: another play starts with no scores and no reviewer.
    played = hashlib.sha256(json.dumps(runs, sort_keys=True).encode()).hexdigest()
    old = old if isinstance(old, dict) and old.get("play_sha256") == played else {}
    old_scores = old.get("scores") if isinstance(old.get("scores"), dict) else {}
    blank = {"score": None, "evidence": "", "gap": "", "lessons": []}
    scores = {d: old_scores[d] if isinstance(old_scores.get(d), dict) else dict(blank)
              for d in DIMENSIONS}
    review = {"reviewer": old.get("reviewer", ""), "logs": [str(p) for p in logs],
              "play_sha256": played,
              "measures": measures, "failed_rules": failed, "caps": caps_for(failed),
              "scores": scores}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def caps_for(failed: list[str]) -> dict[str, int]:
    return {r["dimension"]: CAP for r in RULES if r["id"] in failed}


# ---------------------------------------------------------------- verdict

def verdict(args) -> tuple[bool, str, dict, list[str]]:
    review = read_json(Path(args.review), "review")
    scores = review.get("scores") if isinstance(review, dict) else None
    if not isinstance(scores, dict):
        raise InputError(f"{args.review}: no scores object; run play --out first")
    known = lesson_ids(Path(args.catalogue))
    failed = review.get("failed_rules") if isinstance(review.get("failed_rules"), list) else []
    # Caps come from the failed rule ids and the fixed RULES table, never from editable caps.
    caps = caps_for([f for f in failed if isinstance(f, str)])
    problems, gaps, total, reached, not_applicable = [], [], 0, 0, 0
    if not text(review.get("reviewer")):
        problems.append("reviewer: name the fresh reviewer (never the agent that built it)")
    for dim in DIMENSIONS:
        entry = scores.get(dim)
        if not isinstance(entry, dict):
            problems.append(f"{dim}: not scored")
            continue
        score = entry.get("score")
        evidence = str(entry.get("evidence") or "").strip()
        gap = str(entry.get("gap") or "").strip()
        for lid in entry.get("lessons") or []:
            if lid not in known:
                problems.append(f"{dim}: unknown lesson id {lid!r}")
        if score == "n/a":
            not_applicable += 1
            if not evidence:
                problems.append(f"{dim}: n/a needs the reason in evidence")
            continue
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            problems.append(f"{dim}: score must be 0-4 or \"n/a\", got {score!r}")
            continue
        if not evidence:
            problems.append(f"{dim}: score {score} has no evidence (a log, a capture, a measure)")
        if score < 4 and not gap:
            problems.append(f"{dim}: score {score} must name what is missing in gap")
        if dim in caps and score > caps[dim]:
            problems.append(f"{dim}: score {score} is above the cap {caps[dim]} set by a failed "
                            "play rule; fix the game or lower the score")
        if score < args.floor:
            problems.append(f"{dim}: score {score} is under the floor {args.floor}: "
                            f"{gap or 'rework this dimension'}")
        total += 4
        reached += score
        gaps.append((score, dim, gap))
    if not_applicable > MAX_NA:
        problems.append(f"{not_applicable} dimensions are n/a; at most {MAX_NA}")
    percent = round(100 * reached / total) if total else 0
    widest = [{"dimension": d, "score": s, "gap": g} for s, d, g in sorted(gaps)[:3] if s < 4]
    ok = not problems
    summary = (f"fun review reaches {percent}% of the target" if ok
               else f"{len(problems)} problem(s) in the fun review")
    return ok, summary, {"percent": percent, "widest_gaps": widest, "problems": problems}, []


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the core-loop card, the play rules on bot logs and the fun "
                    "reviewer's scores.", epilog="Exit codes: 0 pass, 1 problems, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    parser.add_argument("--catalogue", default=str(CATALOGUE),
                        help="design-lessons catalogue (default: the installed one)")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("loop", help="check the core-loop card before any code")
    c.add_argument("card")
    c.add_argument("--scope", choices=tuple(MIN_REFERENCES), default="indie")
    c.add_argument("--curiosity", action="store_true",
                   help="also require the questions the player carries from step to step")
    c.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    g = sub.add_parser("play", help="measure bot logs against the play rules")
    g.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    g.add_argument("--out", help="write the review file (e.g. .forjia/fun/review.json)")
    g.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    d = sub.add_parser("depth", help="prove the card's progression, variation and choices "
                       "in bot logs")
    d.add_argument("card")
    d.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    d.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    v = sub.add_parser("verdict", help="check the fresh reviewer's scores")
    v.add_argument("review")
    v.add_argument("--floor", type=int, default=FLOOR,
                   help=f"lowest score accepted on any dimension (default {FLOOR})")
    v.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    handler = {"loop": loop, "play": play, "depth": depth, "verdict": verdict}[args.command]
    try:
        ok, summary, data, warnings = handler(args)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    return emit(args.json, ok, summary, data, warnings, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
