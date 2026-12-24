"""The .gitignore and .gitattributes of a game: the part every engine shares, then the engine's.

Git gives each attribute the value of the last line that matches, so the shared `* text=auto` comes
before the engine's own rules and never cancels their `-text`.
"""

from __future__ import annotations

from forjia.envelope import BadInput
from forjia.locations import data_path


def templates(kind: str, engine: str) -> list[str]:
    """kind: gitignore or gitattributes."""
    return [f"env/{kind}/common.{kind}", f"env/{kind}/{engine}.{kind}"]


def compose(parts: list[str]) -> str:
    texts = []
    for template in parts:
        source = data_path(template)
        if source is None:
            raise BadInput(f"template {template} is missing from the forjia installation")
        texts.append(source.read_text(encoding="utf-8").rstrip("\n"))
    return "\n\n".join(texts) + "\n"
