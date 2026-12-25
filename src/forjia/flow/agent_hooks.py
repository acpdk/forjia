"""Write and remove the `forjia flow hook` commands in each agent's hook configuration.

`forjia install` calls install() for every agent with a `hooks` entry in agents.json; `forjia
uninstall` calls uninstall() with the manifest entry. Only commands that contain MARK are ever
touched, so the person's own hooks stay as they are. Sources for each format:

- Claude Code: settings.json `hooks.<Event>[].hooks[]` with `type: command`, timeout in seconds
  (https://code.claude.com/docs/en/hooks).
- Codex: hooks.json, the same shape; user and project hooks run only after the person trusts
  them once with `/hooks` (https://learn.chatgpt.com/docs/hooks).
- Gemini CLI: settings.json `hooks`, the same shape, timeout in milliseconds
  (https://geminicli.com/docs/hooks/reference/).
- Cursor: hooks.json with `version: 1` and `hooks.<event>[]` of `{command}`
  (https://cursor.com/docs/hooks).
Checked 2026-12-21.
"""

from __future__ import annotations

from pathlib import Path

from forjia.install import config_files
from forjia.install.registry import Agent, expand

KIND = "flow-hooks"
MARK = " flow hook --agent "
TIMEOUT_S = 300  # the stop check may run the delivery gate over every bot run
CLAUDE_TOOLS = "Write|Edit|MultiEdit|NotebookEdit|Bash|SubagentHandback"
GEMINI_TOOLS = "write_file|replace|edit.*|run_shell_command"

JUDGE_EVENT = "SubagentStop"  # tells who judged a task (judges.py)

# event -> matcher (None: every tool or no matcher) for each format
EVENTS = {
    "claude-code": {"Stop": None, "PreToolUse": CLAUDE_TOOLS, "UserPromptSubmit": None,
                    "SessionStart": None, JUDGE_EVENT: None},
    "codex": {"Stop": None, "PreToolUse": None, "UserPromptSubmit": None,
              "SessionStart": None, JUDGE_EVENT: None},
    "gemini-cli": {"AfterAgent": None, "BeforeTool": GEMINI_TOOLS, "BeforeAgent": None,
                   "SessionStart": None},
    "cursor": {"stop": None, "preToolUse": None, "beforeShellExecution": None},
}


def command(forjia: str, agent: str, event: str) -> str:
    exe = f'"{forjia}"' if " " in forjia else forjia  # double quotes work in sh and cmd
    return f"{exe}{MARK}{agent} --event {event}"


def ours(entry) -> bool:
    if not isinstance(entry, dict):
        return False
    if MARK in str(entry.get("command", "")):
        return True
    return any(isinstance(h, dict) and MARK in str(h.get("command", ""))
               for h in entry.get("hooks", []) if isinstance(entry.get("hooks"), list))


def entries(fmt: str, forjia: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for event, matcher in EVENTS[fmt].items():
        cmd = command(forjia, fmt, event)
        if fmt == "cursor":
            out[event] = [{"command": cmd}]
            continue
        timeout = TIMEOUT_S * 1000 if fmt == "gemini-cli" else TIMEOUT_S
        hook = {"type": "command", "command": cmd, "timeout": timeout}
        if fmt == "gemini-cli":
            hook["name"] = "forjia-flow"
        group: dict = {"hooks": [hook]}
        if matcher:
            group["matcher"] = matcher
        out[event] = [group]
    return out


def sees_judges(agent: Agent, project: Path) -> bool:
    """Whether this agent has the hook that records the judges' answers: an install from before
    it existed has only the others."""
    for raw in (agent.hooks.get("user"), agent.hooks.get("project")):
        try:
            data = config_files.read_json(expand(raw, project)) if raw else {}
        except (OSError, ValueError):
            continue
        hooks = data.get("hooks") if isinstance(data, dict) else None
        groups = hooks.get(JUDGE_EVENT) if isinstance(hooks, dict) else None
        if isinstance(groups, list) and any(ours(group) for group in groups):
            return True
    return False


def merged(data: dict, fmt: str, forjia: str) -> dict:
    """data with forjia's hooks replaced by fresh ones; every other hook kept in order."""
    data = without(data)
    hooks = data.setdefault("hooks", {})
    if fmt == "cursor":
        data.setdefault("version", 1)
    for event, groups in entries(fmt, forjia).items():
        current = hooks.get(event) if isinstance(hooks.get(event), list) else []
        hooks[event] = [*current, *groups]
    return data


def without(data: dict) -> dict:
    """data with every forjia hook removed, and the lists and keys left empty by that removed."""
    data = dict(data)
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return data
    kept = {}
    for event, groups in hooks.items():
        if not isinstance(groups, list):
            kept[event] = groups
            continue
        left = [g for g in groups if not ours(g)]
        if left or not any(ours(g) for g in groups):
            kept[event] = left
    if kept:
        data["hooks"] = kept
    else:
        data.pop("hooks")
    return data


def install(agent: Agent, scope: str, project: Path, forjia: str,
            dry_run: bool) -> tuple[dict | None, list[str]]:
    spec = agent.hooks
    raw = spec.get(scope)
    if not raw:
        return None, []
    path = expand(raw, project)
    try:
        old = config_files.read_json(path)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return None, [f"{agent.id}: cannot read {path} ({exc}); the ForjIA flow hooks were not "
                      "added. Fix the file and run `forjia install` again."]
    new = merged(old, spec["format"], forjia)
    entry = {"kind": KIND, "agent": agent.id, "scope": scope, "file": str(path),
             "created_file": not path.exists()}
    if new != old and not dry_run:
        saved = config_files.backup(path)
        if saved:
            entry["backup"] = str(saved)
        config_files.write_json(path, new)
    warnings = []
    if spec["format"] == "codex":
        warnings.append("codex: run `/hooks` once in Codex and trust the forjia flow hooks; "
                        "Codex skips hooks nobody trusted.")
    return entry, warnings


def uninstall(entry: dict, dry_run: bool) -> list[str]:
    path = Path(entry["file"])
    if not path.is_file():
        return []
    try:
        old = config_files.read_json(path)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return [f"cannot read {path} ({exc}); remove the `forjia flow hook` lines by hand."]
    new = without(old)
    if new == old or dry_run:
        return []
    if entry.get("created_file") and set(new) <= {"version"}:
        path.unlink()
    elif not _restore_backup_if_same(path, entry.get("backup"), new):
        config_files.write_json(path, new)
    return []


def _restore_backup_if_same(path: Path, backup: str | None, data: dict) -> bool:
    """Put the original bytes back (formatting included) when the content matches."""
    if not backup or not Path(backup).is_file():
        return False
    try:
        same = config_files.read_json(Path(backup)) == data
    except (OSError, ValueError, UnicodeDecodeError):
        return False
    if same:
        path.write_bytes(Path(backup).read_bytes())
    return same
