"""~/.forjia/install-manifest.json: everything `forjia install` added.

Uninstall removes only what the manifest lists.
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput
from forjia.locations import forjia_home

MANIFEST_NAME = "install-manifest.json"
MANIFEST_VERSION = 1
# Fields describing the state before the first install; a re-install must not overwrite them.
ORIGINAL_STATE_FIELDS = ("previous", "created_file", "created_parents", "backup")


def manifest_path() -> Path:
    return forjia_home() / MANIFEST_NAME


def read() -> list[dict]:
    path = manifest_path()
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise BadInput(f"{path} is damaged ({exc}); fix or delete it, then run the command "
                       "again. Without it forjia cannot tell what it installed.") from exc
    return list(data.get("entries", []))


def write(entries: list[dict]) -> None:
    path = manifest_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": MANIFEST_VERSION, "entries": entries}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def entry_key(entry: dict) -> tuple:
    return (entry["kind"], entry.get("path") or entry.get("file") or "", entry.get("agent", ""))


def merge(existing: list[dict], added: list[dict]) -> list[dict]:
    """New entries replace old ones with the same key; order is kept."""
    by_key = {entry_key(e): e for e in existing}
    for entry in added:
        old = by_key.get(entry_key(entry))
        if old:
            kept = {f: old[f] for f in ORIGINAL_STATE_FIELDS if f in old}
            entry = {**entry, **kept}
        by_key[entry_key(entry)] = entry
    return list(by_key.values())


def skill_entry(entries: list[dict], path: Path) -> dict | None:
    return next((e for e in entries if e["kind"] == "skill" and Path(e["path"]) == path), None)

