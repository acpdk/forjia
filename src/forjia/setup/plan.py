"""`forjia setup plan`: the installs, plugins, settings and repository files a project needs."""

from __future__ import annotations

from pathlib import Path

from forjia import yamlio
from forjia.env.browser import find_chromium
from forjia.env.known_tools import BY_NAME
from forjia.env.system import arch, os_name
from forjia.env.tools import locate, package_managers
from forjia.envelope import BadInput, Envelope, ok
from forjia.locations import data_path, find_project
from forjia.proc import run
from forjia.project.game_file import load_game_or_empty
from forjia.setup import repo_files

TOOLS_FILE = "env/tools.yaml"
ENGINE_TOOLS = {"godot": "godot", "unity": "unity-hub", "unreal": "unreal", "o3de": "o3de",
                "threejs": "bun", "forjia": "cargo",
                "cryengine": "cryengine"}
TEMPLATE_ENGINES = ("godot", "unity", "unreal", "o3de", "threejs", "forjia")
BASE_TOOLS = ("git", "git-lfs")
DOWNLOADS = ("archive", "github", "binary")  # put in ~/.forjia/tools/<tool>/ by forjia itself


def tools_data() -> dict:
    path = data_path(TOOLS_FILE)
    if not path:
        raise BadInput(f"{TOOLS_FILE} is missing from the forjia installation.")
    return yamlio.load(path)


def wanted_tools(game: dict, extra: list[str]) -> list[str]:
    engine = (game.get("engine") or {})
    names = list(BASE_TOOLS)
    if engine.get("name") in ENGINE_TOOLS:
        csharp = engine.get("name") == "godot" and engine.get("language") in ("csharp", "c#")
        names.append("godot-mono" if csharp else ENGINE_TOOLS[engine["name"]])
    names += [t.get("name") for t in (game.get("tools") or {}).values() if isinstance(t, dict)]
    return list(dict.fromkeys(n for n in [*names, *extra] if n))


def _install_action(name: str, entry: dict, managers: list[str], user_level: set) -> dict:
    by_os = (entry.get("install") or {}).get(os_name(), "manual")
    options = dict(by_os) if isinstance(by_os, dict) else {}
    if "binary" in options:  # one program per processor; none for this one means by hand
        options["binary"] = options["binary"].get(arch())
        options = {k: v for k, v in options.items() if v}
    if isinstance((options.get("github") or {}).get("asset"), dict):  # one archive per processor
        asset = options["github"]["asset"].get(arch())
        options["github"] = {**options["github"], "asset": asset}
        options = {k: v for k, v in options.items() if k != "github" or asset}
    manager = next((m for m in managers if m in options), None)
    if manager is None and options.keys() & DOWNLOADS:
        kind = next(k for k in DOWNLOADS if k in options)
        return {"kind": "install", "tool": name, "manager": kind, "source": options[kind],
                "safe": True}
    if manager is None:
        return {"kind": "install", "tool": name, "safe": False,
                "steps": [f"Download and install from {entry.get('download')}"]}
    return {"kind": "install", "tool": name, "manager": manager, "commands": options[manager],
            "safe": manager in user_level and not any("sudo" in c for c in options[manager])}


def _lfs_active() -> bool:
    """`git lfs install` writes the filters of Git's configuration; they stay after it."""
    return run(["git", "config", "--get", "filter.lfs.process"], timeout=20).ok


# Commands that need no second run, with the check that says they are done.
DONE = {"git lfs install": _lfs_active, "bun x playwright install chromium": find_chromium}


def _pending(commands: list[str]) -> bool:
    return not all(c in DONE and DONE[c]() for c in commands)


def _plugin_applies(plugin: dict, engine: str | None, dims: str | None,
                    access: list[str]) -> bool:
    if dims and dims not in plugin.get("dims", [dims]):
        return False
    if "commands" in plugin and not _pending(plugin["commands"]):
        return False
    when = plugin.get("when", "always")
    if when == "mcp":
        return "mcp" in access
    if when.startswith("engine:"):
        return when.split(":", 1)[1] == engine
    return True


def _repo_actions(engine: str | None, root: Path) -> list[dict]:
    if engine not in TEMPLATE_ENGINES:
        return []
    actions = []
    for kind, target in (("gitattributes", ".gitattributes"), ("gitignore", ".gitignore")):
        if not (root / target).exists():
            actions.append({"kind": "repo-file", "file": str(root / target), "safe": True,
                            "templates": repo_files.templates(kind, engine)})
    return actions


def build_plan(extra: list[str] | None = None) -> dict:
    game = load_game_or_empty()
    data = tools_data()
    engine = (game.get("engine") or {}).get("name")
    dims = (game.get("game") or {}).get("dims")
    access = list((game.get("engine") or {}).get("access") or [])
    managers, user_level = package_managers(), set(data.get("user_level_managers", []))
    actions, unknown = [], []
    for name in wanted_tools(game, extra or []):
        entry = data["tools"].get(name)
        if entry is None:
            unknown.append(name)
            continue
        if not (name in BY_NAME and locate(name)):
            actions += [{"kind": "prerequisite", "tool": name, "safe": False, "steps": [step]}
                        for step in entry.get("prerequisites", [])]
            actions.append(_install_action(name, entry, managers, user_level))
        for after in filter(lambda c: _pending([c]), entry.get("after", [])):
            actions.append({"kind": "command", "tool": name, "commands": [after], "safe": True})
        for plugin in entry.get("plugins", []):
            if _plugin_applies(plugin, engine, dims, access):
                automatic = "action" in plugin or "commands" in plugin
                actions.append({"kind": "plugin", "tool": name, "safe": automatic, **plugin})
        actions += [{"kind": "setting", "tool": name, "safe": False, "steps": [s]}
                    for s in entry.get("settings", [])]
    actions += _repo_actions(engine, find_project() or Path.cwd())
    return {"os": os_name(), "package_managers": managers, "actions": actions, "unknown": unknown}


def plan(extra: list[str] | None = None) -> Envelope:
    result = build_plan(extra)
    safe = sum(1 for a in result["actions"] if a["safe"])
    warnings = [f"'{n}' is not in {TOOLS_FILE}; set it up by hand." for n in result["unknown"]]
    return ok(f"{len(result['actions'])} setup action(s): {safe} automatic, "
              f"{len(result['actions']) - safe} for the user.", result, warnings,
              next="forjia setup apply --yes")
