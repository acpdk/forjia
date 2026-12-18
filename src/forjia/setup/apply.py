"""`forjia setup apply`: perform the safe actions of the plan and return the rest as steps.

Uses the network (package managers). Without --yes it only reports what it would do.
"""

from __future__ import annotations

import shlex
from pathlib import Path

from forjia.env.system import os_name
from forjia.env.tools import require
from forjia.envelope import Envelope, ToolMissing, checked
from forjia.locations import data_path, find_project
from forjia.proc import run
from forjia.setup import fetch
from forjia.setup.plan import DOWNLOADS, build_plan

INSTALL_TIMEOUT_S = 1800


def _split(command: str) -> list[str]:
    return shlex.split(command, posix=os_name() != "windows")


def _write_repo_file(action: dict) -> str | None:
    target = Path(action["file"])
    if target.exists():
        return None
    parts = []
    for template in action["templates"]:
        source = data_path(template)
        if source is None:
            return f"template {template} is missing"
        parts.append(source.read_text(encoding="utf-8").rstrip("\n"))
    target.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return None


def _godot_version() -> str:
    result = run([require("godot", "export templates"), "--version"], timeout=60)
    return result.output


def _plugin_action(action: dict) -> None:
    spec, project = action["action"], find_project() or Path.cwd()
    if spec["kind"] == "godot-addon":
        fetch.godot_addon(project, spec["repo"], spec["addon"])
    elif spec["kind"] == "godot-export-templates":
        fetch.godot_export_templates(_godot_version())
    elif spec["kind"] == "unreal-plugin":
        fetch.unreal_plugin(project, spec["plugin"])
    else:
        raise ValueError(f"unknown setup action {spec['kind']!r}")


def _perform(action: dict) -> str | None:
    """Run one safe action; return an error message or None."""
    if action["kind"] == "repo-file":
        return _write_repo_file(action)
    try:
        if action.get("manager") in DOWNLOADS:
            fetch.install_tool(action["tool"], action["source"])
            return None
        if action["kind"] == "plugin" and "action" in action:
            _plugin_action(action)
            return None
    except (OSError, ValueError, KeyError, ToolMissing) as exc:
        return f"{action['tool']}: {exc}"
    cwd = find_project() if action["kind"] == "plugin" else None
    for command in action.get("commands", []):
        result = run(_split(command), timeout=INSTALL_TIMEOUT_S, cwd=cwd)
        if not result.ok:
            return f"'{command}' failed: {result.output.strip()[-300:]}"
    return None


def apply(yes: bool = False, extra: list[str] | None = None, dry_run: bool = False) -> Envelope:
    plan = build_plan(extra)
    done, problems, steps = [], [], []
    for action in plan["actions"]:
        if not action["safe"]:
            steps.append(action)
            continue
        if not yes or dry_run:
            steps.append({**action, "note": "automatic with --yes"})
            continue
        error = _perform(action)
        (problems.append(error) if error else done.append(action))
    summary = (f"Applied {len(done)} action(s); {len(steps)} step(s) remain for the user."
               if yes and not dry_run else
               f"Nothing changed (pass --yes): {len(steps)} action(s) listed.")
    return checked(problems, summary, f"{len(problems)} setup action(s) failed.",
                   {"applied": done, "steps": steps}, next="forjia doctor")
