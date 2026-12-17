"""Which AI agents are present and which MCP servers they have configured."""

from __future__ import annotations

from pathlib import Path

from forjia.install import config_files as cf
from forjia.install.registry import Agent, expand, load


def _servers(agent: Agent, project: Path) -> list[str] | None:
    """Server names in the agent's user-scope config, or None when it cannot be read."""
    spec = agent.mcp_spec("user")
    if not spec:
        return None
    read = spec.get("read", spec)
    path = expand(read["file"], project)
    if not path.is_file():
        return []
    try:
        if read["format"] == "toml":
            prefix = read["table"].rsplit(".", 1)[0]
            return cf.toml_table_names(path.read_text(encoding="utf-8"), prefix)
        data = cf.read_json(path)
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    key = read["key"] if spec.get("format") == "command" else read["key"][:-1]
    servers = cf.json_get(data, key)
    return sorted(servers) if isinstance(servers, dict) else []


def detect(project: Path | None = None) -> list[dict]:
    project = project or Path.cwd()
    found = []
    for agent in load().values():
        if not agent.detect or not agent.is_present():
            continue
        found.append({
            "id": agent.id,
            "label": agent.label,
            "skills_dir": str(agent.skills_dir("user", project)),
            "mcp_servers": _servers(agent, project),
        })
    return found
