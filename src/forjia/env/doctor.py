"""`forjia doctor`: does everything forjia depends on respond?"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from forjia import __version__, yamlio
from forjia.env import tools
from forjia.env.known_tools import BY_NAME
from forjia.envelope import Envelope, checked
from forjia.install import manifest
from forjia.locations import GAME_FILE, find_project, skills_dir
from forjia.skills.discovery import list_skill_dirs


def _skills_check(problems: list[str]) -> dict:
    folder = skills_dir()
    if not folder or not folder.is_dir():
        problems.append("No skills folder found; run `forjia install` from the repository.")
        return {"skills_dir": None, "skills": 0}
    return {"skills_dir": str(folder), "skills": len(list_skill_dirs(folder))}


def _install_check(problems: list[str], warnings: list[str]) -> dict:
    entries = manifest.read()
    links = [e for e in entries if e["kind"] == "skill"]
    broken = [e["path"] for e in links if not Path(e["path"]).exists()]
    if not entries:
        warnings.append("Nothing installed yet: run `forjia install`.")
    if broken:
        problems.append(
            f"{len(broken)} installed skill link(s) are broken; re-run `forjia install`."
        )
    mcp = sorted({e["agent"] for e in entries if e["kind"].startswith("mcp")})
    return {"installed_skill_links": len(links), "broken": broken[:10], "mcp_registered": mcp}


def _project_tools(problems: list[str]) -> dict:
    root = find_project()
    if not root:
        return {"project": None}
    game = yamlio.load(root / GAME_FILE) or {}
    names = [(game.get("engine") or {}).get("name")]
    names += [t.get("name") for t in (game.get("tools") or {}).values() if isinstance(t, dict)]
    status = {}
    for name in filter(None, names):
        if name not in BY_NAME:
            status[name] = "not checked by forjia"
            continue
        status[name] = tools.locate(name) or "missing"
        if status[name] == "missing":
            problems.append(f"{name} (from game.yaml) was not found; see `forjia setup plan`.")
    return {"project": str(root), "tools": status}


def doctor() -> Envelope:
    problems: list[str] = []
    warnings: list[str] = []
    data = {"forjia": __version__}
    data |= _skills_check(problems)
    data |= _install_check(problems, warnings)
    data |= _project_tools(problems)
    data["extras"] = {name: importlib.util.find_spec(module) is not None
                      for name, module in (("images", "PIL"), ("land", "numpy"), ("mcp", "mcp"))}
    if not data["extras"]["mcp"]:
        warnings.append("MCP SDK missing: `uv tool install --force 'forjia[mcp,images,land]'` "
                        "(or from the repository) to enable `forjia mcp`.")
    return checked(problems, "forjia is ready.", f"forjia found {len(problems)} problem(s).", data,
                   warnings, next="forjia env detect" if problems else "forjia skills list")
