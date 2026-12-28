"""The design the game promised is played: loop, own rule and known errors."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from delivery_files import RUNS, results, sibling

CORE_LOOP = "docs/core-loop.json"
SIGNATURE = "docs/signature-rule.json"
RULE_OFF = ".forjia/rule-off"
GAME_FILE = "game.yaml"
REVIEW = "docs/design-review.json"
LEVEL_REVIEW = "docs/design-review-levels.json"
SCOPE = re.compile(r"^\s*scope\s*:\s*['\"]?(jam|indie|aa|aaa)['\"]?\s*(#.*)?$", re.MULTILINE)


def game_scope(root: Path) -> str:
    """The scope in game.yaml (a plain `scope:` line), else indie."""
    path = root / GAME_FILE
    if path.is_file():
        found = SCOPE.search(path.read_text(encoding="utf-8", errors="replace"))
        if found:
            return found.group(1)
    return "indie"


def depth_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    cards, played = sibling("fun-review", "fun_card"), sibling("fun-review", "fun_depth")
    path = root / CORE_LOOP
    if not path.is_file():
        return [f"{CORE_LOOP} is missing: fun-review's core-loop card plans the loop, its "
                "progression, variations and choices before any code"], [], {}
    try:
        card = cards.read_json(path, "core-loop card")
        if not isinstance(card, dict):
            raise cards.InputError(f"{CORE_LOOP}: must be a JSON object")
        problems = [f"{CORE_LOOP}: {p}" for p in
                    cards.check_loop(card, game_scope(root), cards.lesson_ids())]
    except cards.InputError as exc:
        return [str(exc)], [], {}
    existing = [str(r) for r in runs if r.exists()]
    try:
        logs = played.read_events(existing) if existing else {}
    except played.InputError as exc:
        return [*problems, f"bot logs: {exc}"], [], {}
    if not logs:
        return [*problems, "no bot logs: play the whole game with the bot"], [], {}
    found, data = played.depth_problems(card, logs)
    return problems + found, [], data


def rule_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    """The game's own rule happens in play. A game begun before the file existed has none."""
    path = root / SIGNATURE
    if not path.is_file():
        return [], [f"{SIGNATURE} is missing: nothing shows that the game's own rule is played"], {}
    signature = sibling("signature-rule", "signature")
    levels = root / "docs/levels/progression.json"
    try:
        data = signature.read_json(path, "the signature rule")
        if signature.plain_genre(data):
            return [], [], {}
        logs = signature.read_runs([str(r) for r in runs if r.exists()] or [str(root / RUNS)])
        off = root / RULE_OFF
        found, facts = signature.play(
            data, logs, signature.read_runs([str(off)]) if off.is_dir() else None,
            progression=signature.read_json(levels, "the progression") if levels.is_file()
            else None)
    except signature.InputError as exc:
        return [str(exc)], [], {}
    missing = [] if off.is_dir() else [f"{RULE_OFF} is missing: play the level routes with the "
                                       "rule switched off (signature-rule, step 7)"]
    return found + missing, [], facts


def error_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    lessons = sibling("design-lessons", "lessons")
    if not (root / REVIEW).is_file():
        return [f"{REVIEW} is missing: it answers the known errors of this kind of game "
                "(design-lessons, lessons.py review)"], [], {}
    try:
        catalogue = lessons.valid_lessons(lessons.DEFAULT_CATALOGUE)
        card = lessons.read_json(root / CORE_LOOP, "card") if (root / CORE_LOOP).is_file() else {}
        problems, warnings, data = lessons.review(
            catalogue, lessons.read_json(root / REVIEW, "Design review"), card)
        accepted = set(data["accepted"])
        if (root / LEVEL_REVIEW).is_file():
            levels = lessons.read_json(root / LEVEL_REVIEW, "Level review")
            accepted |= set(lessons.review(catalogue, levels)[2]["accepted"])
    except lessons.InputError as exc:
        return [str(exc)], [], {}
    problems = [f"{REVIEW}: {p}" for p in problems]
    broken, noted = played_errors(runs, accepted)
    return problems + broken, warnings + noted, {"answered": len(data["owed"])}


def played_errors(runs: list[Path], accepted: set[str]) -> tuple[list[str], list[str]]:
    """The play rules the whole-game runs break; an accepted error only warns."""
    fun = sibling("fun-review", "fun_play")
    logs = sorted({str(log) for r in results([r for r in runs if r.exists()])
                   if r.get("level") == "game" for log in Path(r["_file"]).parent.glob("*.jsonl")})
    if not logs:
        return ["no bot run of the whole game (a route whose level is \"game\"): the errors a "
                "bot can measure are not measured"], []
    try:
        _, _, data, _ = fun.play(argparse.Namespace(logs=logs, out=None))
    except fun.InputError as exc:
        return [f"bot logs: {exc}"], []
    kept = {rule["id"] for rule in fun.RULES if accepted & set(rule["lessons"])}
    broken, noted = [], []
    for problem in data["problems"]:
        (noted if problem.split(":")[0] in kept else broken).append(f"in play: {problem}")
    return broken, noted
