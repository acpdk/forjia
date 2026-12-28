"""Reading the design files and test plans of feature QA."""

from __future__ import annotations

import json
import re
from pathlib import Path

SAFE_ID = re.compile(r"[^a-z0-9_.-]+")


class InputError(Exception):
    pass


def safe(text: str) -> str:
    return SAFE_ID.sub("-", str(text).strip().lower()).strip("-.") or "x"


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc


def as_list(value, where: str) -> list:
    if value is None:
        return []
    if not isinstance(value, list):
        raise InputError(f"{where} must be a list")
    return [v for v in value if isinstance(v, dict)]
