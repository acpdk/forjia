"""What the agent said last, from the event of a hook or from its transcript."""

from __future__ import annotations

import json
from pathlib import Path


def last_message(payload: dict) -> str:
    for key in ("last_assistant_message", "prompt_response"):
        if isinstance(payload.get(key), str):
            return payload[key]
    path = payload.get("transcript_path")
    if isinstance(path, str) and path:
        return _last_from_transcript(Path(path))
    return ""


def _last_from_transcript(path: Path) -> str:
    """The text of the last assistant message in a JSONL transcript (Claude Code's format)."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get("message") if isinstance(entry, dict) else None
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            texts = [c.get("text", "") for c in content if isinstance(c, dict)
                     and c.get("type") == "text"]
            if texts:
                return "\n".join(texts)
    return ""
