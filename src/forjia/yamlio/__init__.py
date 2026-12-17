"""Read and write the small YAML subset forjia uses (game.yaml, catalog.yaml, tools.yaml).

PyYAML is used for reading when it is installed; otherwise the subset parser in `reader`.
Writing always uses the subset writer so output is stable across machines.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forjia.envelope import BadInput
from forjia.yamlio.reader import parse_subset
from forjia.yamlio.writer import dump, dumps

__all__ = ["dump", "dumps", "load", "loads", "parse_subset"]


def load(path: Path) -> Any:
    """Load a YAML or JSON file; BadInput when it is missing or malformed."""
    if not path.is_file():
        raise BadInput(f"File not found: {path}")
    text = path.read_text(encoding="utf-8")
    try:
        return loads(text, json_first=path.suffix == ".json")
    except ValueError as exc:
        raise BadInput(f"Cannot parse {path.name}: {exc}") from exc


def loads(text: str, json_first: bool = False) -> Any:
    if json_first or text.lstrip().startswith(("{", "[")):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if json_first:
                raise
    try:
        import yaml  # type: ignore[import-untyped]
    except ImportError:
        return parse_subset(text)
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ValueError(str(exc)) from exc
