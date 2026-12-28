"""The obvious options of each key decision, and how far the choice is from them."""

from __future__ import annotations

import json

from soul_bible import PLACEHOLDER_RE
from soul_files import has_story, left_out, text, words

KEY_DECISIONS = ("premise", "protagonist", "mechanic", "palette", "music", "title")
OBVIOUS_MIN = 5
MIN_DIFFERENCE_WORDS = 6  # shorter says "it is different", not how; common practice


def same_idea(choice: str, obvious: str) -> bool:
    a, b = words(choice), words(obvious)
    if not a or not b:
        return False
    return a == b or len(a & b) / len(a | b) >= 0.6


def nearest_problems(name: str, nearest, obvious: list[str]) -> list[str]:
    """Shared words miss an obvious idea told in other words, so a judge compares the meaning."""
    if not isinstance(nearest, dict) or nearest.get("option") not in obvious:
        return [f"{name}: 'nearest.option' must copy the obvious option closest in meaning to the "
                "choice"]
    if nearest.get("same") is not False:
        return [f"{name}: the choice is the obvious option '{nearest['option']}' in other words; "
                "push past it" if nearest.get("same") is True else
                f"{name}: 'nearest.same' must be true or false: would a player do the same thing?"]
    difference = text(nearest.get("difference"))
    if difference is None or len(words(difference)) < MIN_DIFFERENCE_WORDS:
        return [f"{name}: 'nearest.difference' must say in a sentence what the player does or sees "
                "that the obvious option does not have"]
    return []


def options_problems(name: str, key: str, options) -> list[str]:
    if not isinstance(options, list) or not all(text(o) for o in options):
        return [f"{name}: '{key}' must list the options anyone would think of first"]
    distinct = len({o.strip().lower() for o in options})
    return [] if distinct >= OBVIOUS_MIN else [
        f"{name}: '{key}': list at least {OBVIOUS_MIN} different obvious options; got {distinct}"]


def signature_problems(data: dict, judged: bool) -> list[str]:
    """The author of a choice always finds it new, so another agent judges it."""
    author, judge = text(data.get("author")), text(data.get("judge"))
    if author is None:
        return ["'author' must name who made and wrote the choices"]
    if judged and judge is None:
        return ["'judge' must name who compared the choices with the obvious options: a fresh "
                "agent that did not choose"]
    if judge and judge.casefold() == author.casefold():
        return ["'author' and 'judge' must name two different agents: whoever made a choice does "
                "not judge it"]
    return []


def obvious_problems(data, judged: bool) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("decisions"), list):
        return ["the file must be an object with a 'decisions' list"]
    judged = judged or text(data.get("judge")) is not None
    found, seen = signature_problems(data, judged), set()
    if PLACEHOLDER_RE.search(json.dumps([data.get("author"), data["decisions"]])):
        found.append("a template placeholder <...> is left")
    for index, item in enumerate(data["decisions"]):
        if not isinstance(item, dict) or text(item.get("decision")) is None:
            found.append(f"decisions[{index}]: needs a 'decision' name")
            continue
        name = item["decision"].strip().lower()
        seen.add(name)
        lists = ("obvious", "fresh") if judged else ("obvious",)
        found += [p for key in lists for p in options_problems(name, key, item.get(key))]
        obvious = [o for key in lists if isinstance(item.get(key), list)
                   for o in item[key] if text(o)]
        choice = text(item.get("choice"))
        if choice is None:
            found.append(f"{name}: 'choice' is empty")
        else:
            close = [o for o in obvious if same_idea(choice, o)]
            if close:
                found.append(f"{name}: the choice '{choice}' is one of the discarded obvious "
                             f"options ('{close[0]}'); push past it")
            found += nearest_problems(name, item.get("nearest"), obvious) if judged else []
        link = text(item.get("seed_link"))
        if link is None or len(words(link)) < 6:
            found.append(f"{name}: 'seed_link' must say in a full sentence how the choice "
                         "comes from the seed")
    keys = (*KEY_DECISIONS, *(("ending",) if has_story() else ()))
    missing = [d for d in keys if d not in seen and d not in left_out()]
    if missing:
        found.append(f"missing key decisions: {', '.join(missing)}")
    return found
