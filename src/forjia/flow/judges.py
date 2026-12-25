"""Who judged a task: the answers of the `game-reviewer` and `game-guardian` subagents, kept as
the agent program shows them to its hooks.

ANSWERS holds one JSON object per line; `orchestrate.py verdict` and the delivery gate read it
(game-orchestrator's judge_proof.py describes the rows) and guard.py refuses to let the agent
write it. Only Claude Code and Codex tell a hook which subagent ended and what it said (fields
`agent_type`, `agent_id` and `last_assistant_message` of `SubagentStop`;
https://code.claude.com/docs/en/hooks, https://learn.chatgpt.com/docs/hooks). Claude Code may
deliver the answer through its tool HANDBACK instead, whose input the tool hook sees.
Checked 2026-12-25.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from forjia.flow import agent_hooks
from forjia.install import registry

ANSWERS = ".forjia/judge-answers.jsonl"
HANDBACK = "SubagentHandback"
JUDGES = {"game-reviewer": "reviewer", "game-guardian": "guardian"}
ROLE = "game-"  # every ForjIA subagent
VERDICT = re.compile(r"orchestrate\.py\b[^\n;|&]*\bverdict\b")


def role_of(payload: dict) -> str:
    """The subagent's name, without the plugin's prefix (`forjia:game-reviewer`)."""
    return str(payload.get("agent_type") or "").rsplit(":", 1)[-1]


def said(payload: dict) -> str:
    text = payload.get("last_assistant_message")
    return text if isinstance(text, str) else ""


def handed_back(payload: dict) -> str:
    given = payload.get("tool_input")
    text = given.get("message") if isinstance(given, dict) else None
    return text if isinstance(text, str) else ""


def verdict_in(text: str) -> dict | None:
    """The last JSON object of the text that is a verdict; a judge may write around it."""
    decoder, found, at = json.JSONDecoder(), None, text.find("{")
    while at != -1:
        try:
            data, end = decoder.raw_decode(text, at)
        except (ValueError, RecursionError):
            end = at + 1
        else:
            if isinstance(data, dict) and "task" in data and "verdict" in data:
                found = data
        at = text.find("{", end)
    return found


def record(root: Path, agent: str, payload: dict, text: str, now: str) -> None:
    """Keep a judge's verdict. A judge whose answer holds none is kept without it, so that its run
    is not taken for one with no judge. The first end of any other ForjIA subagent is kept too: it
    shows that this program runs the hook."""
    role = role_of(payload)
    row = {"at": now, "agent": agent, "id": str(payload.get("agent_id") or "")}
    answer = verdict_in(text) if role in JUDGES else None
    if answer is not None:
        _append(root, {"kind": "answer", **row, "judge": JUDGES[role], "answer": answer})
    elif role in JUDGES:
        _append(root, {"kind": "unread", **row, "judge": JUDGES[role]})
    elif role.startswith(ROLE) and not _known(root, agent):
        _append(root, {"kind": "seen", **row})


def records_verdict(command) -> bool:
    return isinstance(command, str) and bool(VERDICT.search(command.replace("\\\n", " ")))


def seen(root: Path, agent: str) -> bool:
    """Whether this program shows its judges. A hook already seen at work is proof; Claude Code
    runs what its settings hold, and Codex only what the person trusted, which no file says."""
    return _known(root, agent) or (agent == "claude-code" and agent_hooks.sees_judges(
        registry.load()[agent], root))


def asked(root: Path, agent: str, now: str) -> None:
    _append(root, {"kind": "asked", "at": now, "agent": agent})


def _known(root: Path, agent: str) -> bool:
    try:
        lines = (root / ANSWERS).read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return any(f'"agent": "{agent}"' in line for line in lines)


def _append(root: Path, row: dict) -> None:
    path = root / ANSWERS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
