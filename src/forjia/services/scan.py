"""Look for service keys inside a game, without ever printing one."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, checked
from forjia.services import keys

KEY_VARIABLES = {"TRIPO_API_KEY": "tripo", "FREESOUND_API_KEY": "freesound",
                 **{variable: service for service, variable in keys.VARIABLES.items()}}
SHAPES = {"tripo": rb"\btsk_[A-Za-z0-9_-]{20,}", "retro-diffusion": rb"\brdpk-[A-Za-z0-9_-]{16,}",
          "elevenlabs": rb"\bsk_[0-9a-f]{40,}"}
SKIPPED = {".git", "node_modules", ".venv", ".godot", "Library", "Temp", "Intermediate",
           "DerivedDataCache"}
CACHE_MARK = "CACHEDIR.TAG"  # in a folder that its program makes again, such as Cargo's target/
CHUNK = 8 * 1024 * 1024
OVERLAP = 512
MIN_KEY = 12


def tripo_config() -> Path:
    return Path(os.environ.get("TRIPO_HOME") or Path.home() / ".tripo") / "config.json"


def _strings(value) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [value] if isinstance(value, str) else []


def patterns() -> dict[str, re.Pattern[bytes]]:
    """The shape of each service's keys, and the exact keys this computer has."""
    parts: dict[str, list[bytes]] = {name: [shape] for name, shape in SHAPES.items()}
    known = [(service, os.environ.get(variable, "").strip())
             for variable, service in KEY_VARIABLES.items()]
    known += [(service, keys.stored(service) or "") for service in keys.VARIABLES]
    try:
        stored = json.loads(tripo_config().read_text(encoding="utf-8"))
        known += [("tripo", text) for text in _strings(stored) if text.startswith("tsk_")]
    except (OSError, ValueError):
        pass
    for service, key in known:
        if len(key) >= MIN_KEY:
            parts.setdefault(service, []).append(re.escape(key.encode()))
    return {name: re.compile(b"|".join(options)) for name, options in parts.items()}


def _files(root: Path):
    if root.is_file():
        yield root
        return
    for folder, names, files in os.walk(root):
        names[:] = [n for n in names if n not in SKIPPED
                    and not (Path(folder) / n / CACHE_MARK).is_file()]
        yield from (Path(folder) / name for name in files)


def _services_in(path: Path, wanted: dict[str, re.Pattern[bytes]]) -> set[str]:
    found: set[str] = set()
    tail = b""
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            block = tail + chunk
            found |= {name for name, pattern in wanted.items() if pattern.search(block)}
            tail = block[-OVERLAP:]
    return found


def leaks(root: Path, max_bytes: int | None = None) -> tuple[list[str], int, list[str]]:
    """Problems, how many files were read, and the files that could not be."""
    wanted, problems, count, unread = patterns(), [], 0, []
    for path in _files(root):
        try:
            if not path.is_file() or (max_bytes and path.stat().st_size > max_bytes):
                continue
            found = _services_in(path, wanted)
        except OSError:
            unread.append(str(path))
            continue
        count += 1
        problems += [f"{path}: holds a {name} key" for name in sorted(found)]
    return problems, count, unread


def scan(paths: list[str]) -> Envelope:
    problems, count, unread = [], 0, []
    for raw in paths or ["."]:
        root = Path(raw)
        if not root.exists():
            raise BadInput(f"Not found: {raw}")
        found, read, lost = leaks(root)
        problems, count, unread = problems + found, count + read, unread + lost
    return checked(problems, f"No service key in {count} file(s).",
                   f"{len(problems)} service key(s) inside the game.", {"files": count},
                   [f"not readable: {name}" for name in unread],
                   next="Remove it, and ask the person to delete that key on the service's site "
                   "and make a new one: a key that was in a file may have been copied"
                   if problems else None)
