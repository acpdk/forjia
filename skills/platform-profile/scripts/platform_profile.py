"""The platform a brief asks for: its devices, resolutions and orientation."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

DEVICES = ("pc", "mobile")
ORIENTATIONS = ("landscape", "portrait")
PC_TARGETS = {"windows", "linux", "macos", "web", "steamdeck"}
PHONE_TARGETS = {"android", "ios"}
MOBILE_TARGETS = PHONE_TARGETS | {"web"}  # a phone browser game is a mobile profile on web
RES_RE = re.compile(r"^([1-9]\d{2,4})x([1-9]\d{2,4})$")
MAX_BYTES = 5_000_000


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path.name}: larger than 5 MB; not a {what}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
        raise InputError(f"cannot read {path} as JSON: {exc}") from exc


def size_of(text) -> tuple[int, int] | None:
    match = RES_RE.fullmatch(text) if isinstance(text, str) else None
    return (int(match[1]), int(match[2])) if match else None


def number(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def res_list(prof: dict) -> list[str]:
    """A profile's resolutions as strings; anything else is reported by resolution_problems."""
    value = prof.get("resolutions")
    return [r for r in value if isinstance(r, str)] if isinstance(value, list) else []


def part(prof: dict, key: str) -> dict:
    """A section of a profile, or an empty one when it is missing or not an object."""
    value = prof.get(key)
    return value if isinstance(value, dict) else {}


def span(value) -> tuple[float, float] | None:
    """A [min, max] range of positive numbers, as sessions and levels give their minutes."""
    if (isinstance(value, list) and len(value) == 2 and all(number(v) for v in value)
            and 0 < value[0] <= value[1]):
        return float(value[0]), float(value[1])
    return None


def platform_of(doc) -> dict:
    """The platform object of a brief, or of game.yaml read as JSON (under 'game')."""
    if not isinstance(doc, dict):
        raise InputError("the brief must be a JSON object")
    if "platform" in doc:
        return doc["platform"]
    if isinstance(doc.get("game"), dict) and "platform" in doc["game"]:
        return doc["game"]["platform"]
    return {}


def targets_of(doc) -> list:
    if isinstance(doc.get("targets"), list):
        return doc["targets"]
    game = doc.get("game")
    return game.get("targets", []) if isinstance(game, dict) else []


def profile_problems(platform, targets: list | None = None) -> list[str]:
    """Problems with a brief's platform object; shared with orchestrate.py check-brief."""
    if not isinstance(platform, dict) or not isinstance(platform.get("profiles"), list) \
            or not platform["profiles"]:
        return ["'platform.profiles' must list at least one device profile (gamedev-start asks "
                "it; the default is PC at 1920x1080, landscape)"]
    found, seen = [], set()
    for index, prof in enumerate(platform["profiles"]):
        where = f"platform.profiles[{index}]"
        if not isinstance(prof, dict):
            found.append(f"{where} must be an object")
            continue
        device = prof.get("device")
        if device not in DEVICES:
            found.append(f"{where}.device must be pc or mobile; got {device!r}")
            continue
        if device in seen:
            found.append(f"{where}: {device} appears twice; one profile per device")
        seen.add(device)
        orientation = prof.get("orientation", "landscape" if device == "pc" else None)
        if orientation not in ORIENTATIONS:
            found.append(f"{where}.orientation must be landscape or portrait"
                         + (" (a phone game chooses one)" if device == "mobile" else ""))
        found += resolution_problems(where, prof.get("resolutions"), orientation)
    if targets is not None:
        names = {t for t in targets if isinstance(t, str)}
        if "mobile" in seen and not names & MOBILE_TARGETS:
            found.append("a mobile profile needs android, ios or web in 'targets'")
        if names & PHONE_TARGETS and "mobile" not in seen:
            found.append("'targets' has android or ios but there is no mobile profile: a phone "
                         "game is designed for touch, not ported")
        if "pc" in seen and not names & PC_TARGETS:
            found.append("a pc profile needs windows, linux, macos, web or steamdeck in "
                         "'targets'")
    return found


def resolution_problems(where: str, resolutions, orientation) -> list[str]:
    if not isinstance(resolutions, list) or not resolutions:
        return [f"{where}.resolutions must list at least one WIDTHxHEIGHT; the first is the "
                "base the UI is laid out at"]
    found = []
    for res in resolutions:
        size = size_of(res)
        if size is None:
            found.append(f"{where}: resolution {res!r} must be WIDTHxHEIGHT, as 1920x1080")
        elif orientation == "landscape" and size[0] < size[1]:
            found.append(f"{where}: {res} is portrait in a landscape profile")
        elif orientation == "portrait" and size[0] > size[1]:
            found.append(f"{where}: {res} is landscape in a portrait profile")
    if len(set(map(str, resolutions))) != len(resolutions):
        found.append(f"{where}: a resolution is listed twice")
    return found
