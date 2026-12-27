"""`forjia setup apply`: perform the safe actions of the plan and return the rest as steps.

Uses the network (package managers). Without --yes it only reports what it would do.
"""

from __future__ import annotations

import shlex
from pathlib import Path

from forjia.env.system import os_name
from forjia.env.tools import locate, require
from forjia.envelope import BadInput, Envelope, ToolMissing, checked
from forjia.locations import find_project
from forjia.proc import run
from forjia.setup import fetch, repo_files
from forjia.setup.plan import DOWNLOADS, build_plan

INSTALL_TIMEOUT_S = 1800


def _split(command: str) -> list[str]:
    return shlex.split(command, posix=os_name() != "windows")


def _write_repo_file(action: dict) -> str | None:
    target = Path(action["file"])
    if target.exists():
        return None
    try:
        target.write_text(repo_files.compose(action["templates"]), encoding="utf-8")
    except BadInput as exc:
        return str(exc)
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
            locate.cache_clear()  # the next actions may run this tool
            return None
        if action["kind"] == "plugin" and "action" in action:
            _plugin_action(action)
            return None
    except (OSError, ValueError, KeyError, ToolMissing) as exc:
        return f"{action['tool']}: {exc}"
    cwd = find_project() if action["kind"] == "plugin" else None
    for command in action.get("commands", []):
        argv = _split(command)
        if argv[0] == "bun":  # it may be the one forjia unpacked, which is not on PATH
            argv[0] = locate("bun") or "bun"
        result = run(argv, timeout=INSTALL_TIMEOUT_S, cwd=cwd)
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
