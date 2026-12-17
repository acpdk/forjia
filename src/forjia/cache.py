"""Results cached by content hash in <project>/.forjia/cache/, only inside a game project."""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable
from pathlib import Path

from forjia.locations import STATE_DIR_NAME, find_project

CHUNK = 1 << 20
log = logging.getLogger("forjia")


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def cached(tag: str, path: Path, compute: Callable[[Path], dict]) -> dict:
    """compute(path), reusing a stored result when the file content has not changed."""
    project = find_project(path.parent if path.parent.exists() else None)
    if project is None:
        return compute(path)
    store = project / STATE_DIR_NAME / "cache" / tag
    entry = store / f"{file_hash(path)}.json"
    if entry.is_file():
        log.info("cache hit: %s", path)
        return json.loads(entry.read_text(encoding="utf-8"))
    result = compute(path)
    store.mkdir(parents=True, exist_ok=True)
    entry.write_text(json.dumps(result), encoding="utf-8")
    return result
