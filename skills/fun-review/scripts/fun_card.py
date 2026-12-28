"""The core-loop card is complete before any code."""

from __future__ import annotations

import re
from pathlib import Path

from fun_files import InputError, lesson_ids, number, read_json, text
from fun_rules import RULES

AESTHETICS = ("sensation", "fantasy", "narrative", "challenge", "fellowship", "discovery",
              "expression", "submission")  # MDA (Hunicke, LeBlanc, Zubek 2004)
LOOP_STEPS = (3, 5)  # design-pillars default: 3-5 actions
LOOP_SECONDS = (5, 300)  # design-pillars default: every 30 s to a few minutes
MIN_REFERENCES = {"jam": 1, "indie": 2, "aa": 3, "aaa": 3}
MIN_VARIATIONS = {"jam": 1, "indie": 2, "aa": 3, "aaa": 4}

# Steps of growth (levels, waves, unlocks, harder rules) the card plans; common practice: a jam
# game that never changes after its first minute reads as a demo, not a game.
MIN_PROGRESSION = {"jam": 3, "indie": 4, "aa": 5, "aaa": 6}
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")

# Anti-patterns every core-loop card answers before code: avoided (how) or accepted (why).
CORE_ANTI_PATTERNS = ("same-loop-same-context", "obvious-best-choice", "flat-intensity",
                      "floaty-or-laggy-controls", "cheap-deaths-long-restarts",
                      "grind-as-filler", "unskippable-tutorial")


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


def card_ids(card: dict, key: str) -> list[str]:
    entries = card.get(key) if isinstance(card.get(key), list) else []
    return [e["id"] for e in entries if isinstance(e, dict) and isinstance(e.get("id"), str)]
