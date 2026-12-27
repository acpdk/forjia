"""What a game spent in Claude Code, read from the transcripts it keeps on this computer.

Claude Code writes each session to `<config>/projects/<folder>/<session>.jsonl` and each subagent to
`<session>/subagents/agent-<id>.jsonl`, where `<folder>` is the working folder with every other
character than letters and digits as `-`, and deletes them after 30 days by default
(https://code.claude.com/docs/en/sessions, https://code.claude.com/docs/en/sub-agents, checked
2026-12-27). A reply takes several lines with the same message id and the same usage, so an id
counts once. Only the counts, the model, the times and the plan commands are taken: no text of the
conversation is kept.

A subagent belongs to the task whose work order it ran. The main session belongs to the task it
marked `doing` when it was the only one and no subagent made it; the rest is MAIN.
"""

from __future__ import annotations

import json
import os
import re
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

SOURCE = "claude-code"
MAIN = "(main session)"
OTHER = "(other agents)"
MAX_NAME = 200  # Claude Code cuts a longer folder name and adds a hash
USAGE = {"input": "input_tokens", "output": "output_tokens",
         "cache_read": "cache_read_input_tokens", "cache_write": "cache_creation_input_tokens"}
ORDER = re.compile(r"orchestrate\.py\"? order (?:\"[^\"]+\"|\S+) ([\w-]+)"
                   r"(?:[^\n`]*?--judge (\w+))?")
SET = re.compile(r"orchestrate\.py\"? set (?:\"[^\"]+\"|\S+) ([\w-]+) (\w+)")


def config_dir() -> Path:
    override = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(override) if override else Path.home() / ".claude"


def _folders(game: Path) -> list[tuple[Path, bool]]:
    """The transcript folders of sessions started in the game or above it, and whether every
    session of that folder is about this game."""
    projects = config_dir() / "projects"
    if not projects.is_dir():
        return []
    named = os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME")
    found = [(projects / named, False)] if named and os.environ.get("CLAUDE_CONFIG_DIR") else []
    for place in (game, *game.parents):
        name = re.sub(r"[^A-Za-z0-9]", "-", str(place))
        matches = projects.glob(f"{name[:MAX_NAME]}*") if len(name) > MAX_NAME else \
            [projects / name]
        found += [(m, place == game and len(name) <= MAX_NAME) for m in matches]
    return [(folder, own) for folder, own in found if folder.is_dir()]


def _lines(path: Path, game: Path, own: bool) -> Iterator[dict]:
    """The entries about this game: all, or from the first to the last that name its folder."""
    held: list[dict] = []
    begun = own
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            named = own or _about(line, game)
            begun = begun or named
            if not begun or not (named or '"usage"' in line):
                continue
            try:
                entry = json.loads(line)
            except ValueError:  # the last line of a session that is still being written
                continue
            if isinstance(entry, dict):
                held.append(entry)
            if named:
                yield from held
                held.clear()


def _about(line: str, game: Path) -> bool:
    return any(_names(line, mark) for mark in {json.dumps(str(game))[1:-1], game.as_posix()})


def _names(line: str, folder: str) -> bool:
    """The line holds this folder, not another whose name starts the same."""
    at = line.find(folder)
    while at != -1:
        after = line[at + len(folder):at + len(folder) + 1]
        if not (after.isalnum() or after in ("-", "_")):
            return True
        at = line.find(folder, at + 1)
    return False


def _said(entry: dict) -> str:
    """The commands an entry runs and, in a subagent's first message, its order."""
    message = entry.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return content
    texts = []
    for part in content if isinstance(content, list) else []:
        if not isinstance(part, dict):
            continue
        given = part.get("input")
        if part.get("type") == "tool_use" and isinstance(given, dict):
            texts.append(str(given.get("command") or ""))
        elif part.get("type") == "text" and message.get("role") == "user":
            texts.append(str(part.get("text") or ""))
    return "\n".join(texts)


def _spent(entry: dict) -> dict | None:
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict) or not message.get("id"):
        return None
    counts = {k: usage.get(name) for k, name in USAGE.items()}
    return {"id": message["id"], "model": message.get("model"), "at": entry.get("timestamp"),
            **{k: v if isinstance(v, int) else 0 for k, v in counts.items()}}


def _rows(session: str, replies: dict[str, tuple[dict, str, str | None]],
          phases: dict[str, str | None]) -> list[dict]:
    """One row per task, role and model."""
    totals: dict[tuple, dict] = defaultdict(lambda: dict.fromkeys(USAGE, 0) | {"at": ""})
    for spent, task, role in replies.values():
        total = totals[(task, role, spent["model"])]
        for key in USAGE:
            total[key] += spent[key]
        total["at"] = max(total["at"], spent["at"] or "")
    return [{"at": total.pop("at"), "task": task, "phase": phases.get(task), "role": role,
             "model": model, **total, "estimated": False, "source": SOURCE, "session": session}
            for (task, role, model), total in totals.items() if any(total[k] for k in USAGE)]


def _agent(path: Path, game: Path, own: bool, roles: dict) -> dict:
    """An agent works on one thing: a session about several games shares out whole agents."""
    task, role, replies = OTHER, None, {}
    if not own:
        with path.open(encoding="utf-8", errors="replace") as handle:
            if not any(_about(line, game) for line in handle):
                return {}
    for entry in _lines(path, game, True):
        if task == OTHER and (order := ORDER.search(_said(entry))) and order[1] in roles:
            task, role = order[1], order[2] or roles[order[1]]
        if spent := _spent(entry):
            replies[spent["id"]] = spent
    return {key: (spent, task, role) for key, spent in replies.items()}


def collect(game: Path, tasks: list[dict]) -> list[dict]:
    """The rows of `.forjia/tokens.jsonl` for every session about this game."""
    game = game.resolve()
    roles = {t["id"]: t.get("role") for t in tasks if t.get("id")}
    phases = {t["id"]: t.get("phase") for t in tasks if t.get("id")}
    rows = []
    for folder, own in _folders(game):
        for path in sorted(folder.glob("*.jsonl")):
            made_by_agents = set()
            for agent in sorted((folder / path.stem / "subagents").glob("agent-*.jsonl")):
                replies = _agent(agent, game, own, roles)
                made_by_agents |= {task for _, task, _ in replies.values()}
                rows += _rows(agent.stem, replies, phases)
            doing: set[str] = set()
            replies = {}
            for entry in _lines(path, game, own):
                if spent := _spent(entry):
                    alone = doing - made_by_agents
                    task = next(iter(alone)) if len(alone) == 1 else MAIN
                    replies[spent["id"]] = (spent, task, roles.get(task, "orchestrator"))
                for tid, status in SET.findall(_said(entry)):
                    if tid in roles:
                        (doing.add if status == "doing" else doing.discard)(tid)
            rows += _rows(path.stem, replies, phases)
    return rows
