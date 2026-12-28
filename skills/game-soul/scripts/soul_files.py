"""Reading the design files, and what the person's brief leaves out of the game."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

MAX_BYTES = 2_000_000


class InputError(Exception):
    pass


def left_out() -> frozenset[str]:
    """"music" and "sfx" when the person asked for a game without them."""
    script = Path(__file__).resolve().parents[2] / "audio-to-engine/scripts/check_audio_map.py"
    if not script.is_file():
        return frozenset()
    if str(script.parent) not in sys.path:  # it imports modules of its own folder
        sys.path.append(str(script.parent))
    spec = importlib.util.spec_from_file_location("soul_audio_map", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.left_out(Path("."))
    except module.InputError as error:
        raise InputError(str(error)) from None


def has_story() -> bool:
    """The brief of this folder asks for a story."""
    brief = Path(".forjia/brief.json")
    data = read_json(brief, "brief") if brief.is_file() else {}
    content = data.get("content") if isinstance(data, dict) else None
    return isinstance(content, dict) and content.get("narrative") is True


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def read_json(path: Path, what: str):
    try:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path} is too large for a {what}")
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"{path}: no such {what} file") from None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{path}: cannot read the {what}: {error}") from None


def words(value: str) -> set[str]:
    return set(re.findall(r"\w+", value.lower()))


def readable(path: Path) -> bool:
    try:
        path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return True
