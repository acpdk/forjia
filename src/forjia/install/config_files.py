"""Merge forjia's MCP entry into agent config files (JSON or TOML) without touching other keys."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from forjia.envelope import BadInput

BACKUP_SUFFIX = ".bak"


def backup(path: Path) -> Path | None:
    """Copy path to path.bak (or path.N.bak when .bak is taken) before the first edit."""
    if not path.exists():
        return None
    target = path.with_name(path.name + BACKUP_SUFFIX)
    counter = 1
    while target.exists() and target.read_bytes() != path.read_bytes():
        target = path.with_name(f"{path.name}.{counter}{BACKUP_SUFFIX}")
        counter += 1
    shutil.copy2(path, target)
    return target


# ---------------------------------------------------------------- JSON

def read_json(path: Path) -> dict:
    """The file's object, {} when absent; ValueError when it is not plain JSON."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return {}
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"{path} does not hold a JSON object")
    return data


def json_get(data: dict, key: list[str]):
    node = data
    for part in key:
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def json_set(data: dict, key: list[str], value) -> list[str]:
    """Set data[key...] = value; return the parent keys that had to be created."""
    created: list[str] = []
    node = data
    for depth, part in enumerate(key[:-1]):
        if part not in node:
            node[part] = {}
            created.append(".".join(key[: depth + 1]))
        node = node[part]
        if not isinstance(node, dict):
            raise BadInput(f"'{'.'.join(key[: depth + 1])}' in the config file is not an object; "
                           "fix it by hand, then run this again.")
    node[key[-1]] = value
    return created


def json_delete(data: dict, key: list[str], created_parents: list[str]) -> None:
    """Delete key, then remove parents forjia created if they are now empty."""
    parents = [data]
    for part in key[:-1]:
        parents.append(parents[-1].get(part, {}))
    parents[-1].pop(key[-1], None)
    for depth in range(len(key) - 1, 0, -1):
        dotted = ".".join(key[:depth])
        holder = parents[depth - 1]
        if dotted in created_parents and holder.get(key[depth - 1]) == {}:
            holder.pop(key[depth - 1])


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- TOML

def toml_table(table: str, entry: dict) -> str:
    lines = [f"[{table}]"]
    for key, value in entry.items():
        lines.append(f"{key} = {json.dumps(value)}")
    return "\n".join(lines) + "\n"


def table_span(lines: list[str], table: str) -> tuple[int, int] | None:
    header = re.compile(r"^\s*\[\s*" + re.escape(table) + r"\s*\]\s*(#.*)?$")
    sub = re.compile(r"^\s*\[\s*" + re.escape(table) + r"\.")
    start = next((i for i, line in enumerate(lines) if header.match(line)), None)
    if start is None:
        return None
    end = start + 1
    while end < len(lines):
        stripped = lines[end].lstrip()
        if stripped.startswith("[") and not sub.match(lines[end]):
            break
        end += 1
    return start, end


def toml_has_table(text: str, table: str) -> bool:
    return table_span(text.splitlines(), table) is not None


def toml_upsert(text: str, table: str, entry: dict) -> str:
    lines = text.splitlines()
    block = toml_table(table, entry).rstrip("\n").splitlines()
    span = table_span(lines, table)
    if span:
        start, end = span
        trailing_blank = [""] if end < len(lines) else []
        lines[start:end] = block + trailing_blank
    else:
        if lines and lines[-1].strip():
            lines.append("")
        lines.extend(block)
    return "\n".join(lines) + "\n"


def toml_remove(text: str, table: str) -> str:
    lines = text.splitlines()
    span = table_span(lines, table)
    if not span:
        return text
    start, end = span
    del lines[start:end]
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + ("\n" if lines else "")


def toml_table_names(text: str, prefix: str) -> list[str]:
    pattern = re.compile(r"^\s*\[\s*" + re.escape(prefix) + r"\.([^\].]+)\s*\]")
    return [m.group(1).strip('"') for line in text.splitlines() if (m := pattern.match(line))]
