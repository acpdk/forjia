"""The map of music and sounds: reading it and the files each event may play. Not a command."""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath

KEEP = "keep"  # as `music`: the music of the state before goes on
SOUND_FILE_RE = re.compile(r"\.(?:wav|ogg|mp3|flac|opus|m4a|webm)$", re.IGNORECASE)


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"{what} not found: {path}") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"{what} is not valid JSON: {path}: {exc}") from exc


def stem(path: str) -> str:
    return PurePosixPath(str(path).replace("\\", "/")).stem.casefold()


def load_map(path: Path) -> dict:
    data = read_json(path, "audio map")
    if not isinstance(data, dict) or not isinstance(data.get("states"), list) \
            or not isinstance(data.get("events"), list):
        raise InputError("the audio map needs a 'states' list and an 'events' list")
    for index, entry in enumerate(data["states"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("state"), str):
            raise InputError(f"states[{index}] needs a 'state' name")
    for index, entry in enumerate(data["events"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("event"), str):
            raise InputError(f"events[{index}] needs an 'event' name")
    return data


def takes_of(entry: dict) -> list[str]:
    """Every file an event may play: its sound, then its variations."""
    more = entry.get("variations")
    return [str(f) for f in (entry.get("sound"), *(more if isinstance(more, list) else [])) if f]


def unread_files(data: dict) -> list[str]:
    """Sound files under a key nothing here reads: the game may play them, and no check would."""
    found = []
    for kind, read in (("states", ("music",)), ("events", ("sound", "variations"))):
        for entry in data[kind]:
            name = entry[kind[:-1]]
            for key, value in entry.items():
                parts = value if isinstance(value, list) else [value]
                if key not in read and any(isinstance(v, str) and SOUND_FILE_RE.search(v)
                                           for v in parts):
                    found.append(f"{kind[:-1]} {name}: '{key}' names sound files and is not read; "
                                 f"list them under '{read[-1]}'")
    return found
