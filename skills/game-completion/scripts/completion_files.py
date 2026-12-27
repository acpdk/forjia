"""Reading the JSON files and the game.yaml of a project. Not a command."""

from __future__ import annotations

import json
import re
from pathlib import Path

GAME_FILE = "game.yaml"
MAX_BYTES = 50_000_000


class InputError(Exception):
    pass


def read_json(path: Path):
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 50 MB")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise InputError(f"{path}: not UTF-8 JSON ({exc})") from exc


def read_object(path: Path) -> dict:
    """The JSON object in path, {} when there is no file."""
    if not path.is_file():
        return {}
    data = read_json(path)
    if not isinstance(data, dict):
        raise InputError(f"{path}: must be a JSON object")
    return data


def text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def rows(value) -> list[dict]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def yaml_value(root: Path, key: str) -> str | None:
    """One plain `key: value` line of game.yaml (no YAML library here)."""
    path = root / GAME_FILE
    if not path.is_file():
        return None
    found = re.search(rf"^\s+{key}\s*:\s*(['\"]?)(.+?)\1\s*(?:\s#.*)?$",
                      path.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    return found.group(2).strip() if found else None
