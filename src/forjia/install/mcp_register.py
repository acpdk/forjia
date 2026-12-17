"""Register and unregister the forjia MCP server in each agent's configuration."""

from __future__ import annotations

import logging
import shlex
import shutil
import sys
from pathlib import Path

from forjia.install import config_files as cf
from forjia.install.registry import Agent, expand
from forjia.proc import run, which

CLI_TIMEOUT_S = 30
SERVER_NAME = "forjia"
log = logging.getLogger("forjia")


def forjia_command() -> str:
    """Absolute path of forjia when known, so GUI agents without the shell PATH can start it."""
    found = shutil.which(SERVER_NAME)
    if found:
        return found
    argv0 = Path(sys.argv[0])
    return str(argv0.absolute()) if argv0.stem == SERVER_NAME and argv0.exists() else SERVER_NAME


def _fill(value, forjia: str):
    if isinstance(value, str):
        return value.replace("{forjia}", forjia)
    if isinstance(value, list):
        return [_fill(v, forjia) for v in value]
    if isinstance(value, dict):
        return {k: _fill(v, forjia) for k, v in value.items()}
    return value


def register(agent: Agent, scope: str, project: Path, forjia: str,
             dry_run: bool) -> tuple[dict | None, list[str]]:
    """Return (manifest entry or None, warnings)."""
    spec = agent.mcp_spec(scope)
    if not spec:
        return None, [f"{agent.id}: no {scope}-scope MCP configuration known; skipped."]
    warnings = [] if spec.get("verified") else [
        f"{agent.id}: the {scope} MCP config location is unverified; check that the agent "
        "lists the forjia server."]
    handler = {"json": _register_json, "toml": _register_toml, "command": _register_command}
    entry, more = handler[spec["format"]](agent, spec, project, _fill(spec, forjia), dry_run)
    if entry:
        entry["scope"] = scope
    return entry, warnings + more


def _register_json(agent, spec, project, filled, dry_run):
    path = expand(spec["file"], project)
    try:
        data = cf.read_json(path)
    except ValueError as exc:
        snippet = {spec["key"][-1]: filled["entry"]}
        return None, [f"{agent.id}: {path} is not plain JSON ({exc}); add this under "
                      f"'{'.'.join(spec['key'][:-1])}' by hand: {snippet}"]
    previous = cf.json_get(data, spec["key"])
    entry = {"kind": "mcp-json", "agent": agent.id, "file": str(path), "key": spec["key"],
             "previous": previous, "created_file": not path.exists()}
    if previous == filled["entry"]:
        return entry, []
    if dry_run:
        return entry, []
    backup = cf.backup(path)
    entry["created_parents"] = cf.json_set(data, spec["key"], filled["entry"])
    entry["backup"] = str(backup) if backup else None
    cf.write_json(path, data)
    return entry, []


def _register_toml(agent, spec, project, filled, dry_run):
    path = expand(spec["file"], project)
    try:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    except UnicodeDecodeError:
        return None, [f"{agent.id}: {path} is not UTF-8; add [{spec['table']}] with "
                      f"{filled['entry']} by hand."]
    lines = text.splitlines()
    span = cf.table_span(lines, spec["table"])
    previous = "\n".join(lines[span[0]:span[1]]) if span else None
    entry = {"kind": "mcp-toml", "agent": agent.id, "file": str(path), "table": spec["table"],
             "previous": previous, "created_file": not path.exists()}
    new_text = cf.toml_upsert(text, spec["table"], filled["entry"])
    if new_text == text or dry_run:
        return entry, []
    backup = cf.backup(path)
    entry["backup"] = str(backup) if backup else None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new_text, encoding="utf-8")
    return entry, []


def _register_command(agent, spec, project, filled, dry_run):
    command = filled["add"]
    printable = shlex.join(command)
    if not which(command[0]):
        return None, [f"{agent.id}: '{command[0]}' is not on PATH; run this later: {printable}"]
    entry = {"kind": "mcp-command", "agent": agent.id, "file": f"command:{agent.id}",
             "remove": filled["remove"]}
    if _already_listed(spec, project):
        # Registered before this install (by the user or an earlier run that is not ours to
        # undo): leave it, and do not record it so uninstall will not remove it.
        return None, [f"{agent.id}: a forjia MCP server is already registered; left as it is."]
    if dry_run:
        return entry, []
    result = run(command, timeout=CLI_TIMEOUT_S)
    if not result.ok:
        return None, [f"{agent.id}: '{printable}' failed: {result.output.strip()[:300]}"]
    return entry, []


def _already_listed(spec: dict, project: Path) -> bool:
    read = spec.get("read")
    if not read:
        return False
    try:
        data = cf.read_json(expand(read["file"], project))
    except ValueError:
        return False
    servers = cf.json_get(data, read["key"]) or {}
    return SERVER_NAME in servers


def unregister(entry: dict, dry_run: bool) -> list[str]:
    """Undo one manifest entry; return warnings."""
    handler = {"mcp-json": _undo_json, "mcp-toml": _undo_toml, "mcp-command": _undo_command}
    return handler[entry["kind"]](entry, dry_run)


def _undo_json(entry, dry_run):
    path = Path(entry["file"])
    if not path.exists():
        return []
    try:
        data = cf.read_json(path)
    except ValueError as exc:
        return [f"{path} is no longer plain JSON ({exc}); remove the forjia entry by hand."]
    if dry_run:
        return []
    if entry.get("previous") is not None:
        cf.json_set(data, entry["key"], entry["previous"])
    else:
        cf.json_delete(data, entry["key"], entry.get("created_parents", []))
    if entry.get("created_file") and not data:
        path.unlink()
        return []
    if not _restore_backup_if_same(path, entry.get("backup"), data):
        cf.write_json(path, data)
    return []


def _restore_backup_if_same(path: Path, backup: str | None, data: dict) -> bool:
    """Put the original bytes back (formatting included) when the content matches."""
    if not backup or not Path(backup).is_file():
        return False
    try:
        same = cf.read_json(Path(backup)) == data
    except ValueError:
        return False
    if same:
        path.write_bytes(Path(backup).read_bytes())
    return same


def _undo_toml(entry, dry_run):
    path = Path(entry["file"])
    if not path.exists() or dry_run:
        return []
    text = cf.toml_remove(path.read_text(encoding="utf-8"), entry["table"])
    if entry.get("previous"):
        text = (text.rstrip("\n") + "\n\n" if text.strip() else "") + entry["previous"] + "\n"
    if entry.get("created_file") and not text.strip():
        path.unlink()
        return []
    path.write_text(text, encoding="utf-8")
    return []


def _undo_command(entry, dry_run):
    command = entry["remove"]
    if not which(command[0]):
        return [f"'{command[0]}' is not on PATH; run this to finish: {shlex.join(command)}"]
    if dry_run:
        return []
    result = run(command, timeout=CLI_TIMEOUT_S)
    return [] if result.ok else [f"'{shlex.join(command)}' failed: {result.output.strip()[:300]}"]
