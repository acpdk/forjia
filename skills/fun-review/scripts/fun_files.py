"""Reading the card, the review and the catalogue of lessons."""

from __future__ import annotations

import json
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parents[2] / "design-lessons" / "assets" / "lessons.json"
MAX_BYTES = 50_000_000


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


def lesson_ids(path: Path = CATALOGUE) -> set[str]:
    data = read_json(path, "design-lessons catalogue")
    lessons = data.get("lessons") if isinstance(data, dict) else None
    if not isinstance(lessons, list):
        raise InputError(f"{path}: no 'lessons' list")
    return {e["id"] for e in lessons if isinstance(e, dict) and isinstance(e.get("id"), str)}


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)
