"""The agent registry (agents.json): where each agent reads skills, MCP servers and its
always-loaded instructions file."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from forjia.env.system import os_name
from forjia.envelope import BadInput

REGISTRY_FILE = Path(__file__).with_name("agents.json")
FALLBACK_AGENT = "agents"
SCOPES = ("user", "project")


@dataclass(frozen=True)
class Agent:
    id: str
    label: str
    detect: tuple[str, ...]
    skills: dict
    mcp: dict
    role_agents: dict
    instructions: dict = field(default_factory=dict)
    hooks: dict = field(default_factory=dict)

    def skills_dir(self, scope: str, project: Path) -> Path | None:
        raw = self.skills.get(scope)
        return expand(raw, project) if raw else None

    def skills_verified(self) -> bool:
        return bool(self.skills.get("verified", False))

    def role_agents_dir(self, scope: str, project: Path) -> Path | None:
        raw = self.role_agents.get(scope)
        return expand(raw, project) if raw else None

    def mcp_spec(self, scope: str) -> dict | None:
        return self.mcp.get(scope)

    def is_present(self) -> bool:
        return any(expand(path, Path.cwd()).exists() for path in self.detect)


@lru_cache(maxsize=1)
def load() -> dict[str, Agent]:
    data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    return {
        agent_id: Agent(agent_id, entry["label"], tuple(entry["detect"]), entry["skills"],
                        entry["mcp"], entry.get("role_agents", {}),
                        entry.get("instructions", {}), entry.get("hooks", {}))
        for agent_id, entry in data["agents"].items()
    }


def expand(raw: str | dict, project: Path) -> Path:
    """Resolve ~, {appdata} and per-OS variants; relative paths are under the project root."""
    if isinstance(raw, dict):
        raw = raw[os_name()]
    appdata = os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming"))
    text = raw.replace("{appdata}", appdata)
    if text.startswith("~"):
        return Path.home() / text[2:] if len(text) > 1 else Path.home()
    path = Path(text)
    return path if path.is_absolute() else project / path


def resolve(selection: str) -> list[Agent]:
    """'auto' means every detected agent (or the generic folder); otherwise a comma list."""
    agents = load()
    if selection == "auto":
        found = [agent for agent in agents.values() if agent.is_present()]
        return found or [agents[FALLBACK_AGENT]]
    chosen = []
    for agent_id in (part.strip() for part in selection.split(",") if part.strip()):
        if agent_id not in agents:
            raise BadInput(f"Unknown agent '{agent_id}'.", {"known": sorted(agents)})
        chosen.append(agents[agent_id])
    return chosen
