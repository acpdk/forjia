"""Cut a long text into pages that an agent's shell shows whole.

Claude Code keeps only the first 30,000 characters of a command's output by default
(https://code.claude.com/docs/en/env-vars, BASH_MAX_OUTPUT_LENGTH) and other agents have limits
of their own. A text over the limit would lose its end in silence, so it is cut here, between
sections when they fit, and the envelope names the command that gives the next page.
"""

from __future__ import annotations

import json
import re

PAGE_CHARS = 26_000
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def size(text: str) -> int:
    """Characters the text takes inside the printed JSON."""
    return len(json.dumps(text))


def sections(text: str) -> list[str]:
    """The text cut before each `# ` or `## ` heading outside code; joined, it is the text."""
    found, current, fence = [], [], None
    for line in text.splitlines(keepends=True):
        marker = FENCE_RE.match(line)
        if marker:
            fence = None if fence == marker[1] else fence or marker[1]
        elif fence is None and line.startswith(("# ", "## ")) and current:
            found.append("".join(current))
            current = []
        current.append(line)
    return [*found, "".join(current)] if current else found


def _pieces(text: str, limit: int) -> list[str]:
    """Sections, and the lines (then the characters) of a section that is over the limit."""
    out = []
    for section in sections(text):
        if size(section) <= limit:
            out.append(section)
            continue
        for line in section.splitlines(keepends=True):
            while size(line) > limit:
                out.append(line[:limit // 6])  # an escaped character takes six at most
                line = line[limit // 6:]
            out.append(line)
    return out


def split(text: str, limit: int = PAGE_CHARS) -> list[str]:
    """Pages under the limit; joined, they are exactly the text."""
    pages, current, used = [], [], 0
    for piece in _pieces(text, limit):
        length = size(piece)
        if current and used + length > limit:
            pages.append("".join(current))
            current, used = [], 0
        current.append(piece)
        used += length
    return [*pages, "".join(current)] if current or not pages else pages
