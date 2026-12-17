"""Stable writer for the YAML subset (block style, short scalar lists in flow style)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

FLOW_LIST_MAX = 80
PLAIN_SAFE_RE = re.compile(r"[A-Za-z0-9_./](?:[A-Za-z0-9_ ./+()\-]*[A-Za-z0-9_./+()\-])?")
RESERVED = {"true", "false", "yes", "no", "on", "off", "null", "~", ""}

def dumps(value: Any) -> str:
    return "\n".join(_dump(value, 0)) + "\n"


def dump(value: Any, path: Path) -> None:
    path.write_text(dumps(value), encoding="utf-8")


def _dump(value: Any, indent: int) -> list[str]:
    pad = " " * indent
    if isinstance(value, dict):
        if not value:
            return [pad + "{}"]
        lines: list[str] = []
        for key, item in value.items():
            lines.extend(_dump_entry(f"{pad}{_quote(str(key))}:", item, indent))
        return lines
    if isinstance(value, list):
        if not value:
            return [pad + "[]"]
        lines = []
        for item in value:
            if isinstance(item, dict) and item:
                inner = _dump(item, indent + 2)
                lines.append(pad + "- " + inner[0].lstrip())
                lines.extend(inner[1:])
            else:
                lines.extend(_dump_entry(pad + "-", item, indent))
        return lines
    return [pad + _quote(value)]


def _dump_entry(prefix: str, item: Any, indent: int) -> list[str]:
    if isinstance(item, dict) and item:
        return [prefix, *_dump(item, indent + 2)]
    if isinstance(item, list) and item:
        flow = _flow_list(item)
        if flow and len(prefix) + len(flow) < FLOW_LIST_MAX:
            return [f"{prefix} {flow}"]
        return [prefix, *_dump(item, indent + 2)]
    if isinstance(item, (dict, list)):
        return [f"{prefix} {'{}' if isinstance(item, dict) else '[]'}"]
    return [f"{prefix} {_quote(item)}"]


def _flow_list(items: list) -> str | None:
    if any(isinstance(i, (dict, list)) for i in items):
        return None
    return "[" + ", ".join(_quote(i) for i in items) + "]"


def _quote(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    text = str(value)
    if text.lower() in RESERVED or not PLAIN_SAFE_RE.fullmatch(text) or _looks_numeric(text):
        return json.dumps(text, ensure_ascii=False)
    return text


def _looks_numeric(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True
