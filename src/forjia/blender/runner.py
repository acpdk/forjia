"""Run a Python script inside Blender without a UI and return its FORJIA_RESULT line."""

from __future__ import annotations

import json
from pathlib import Path

from forjia.access import policy
from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.logfile import write_log
from forjia.proc import run

RESULT_PREFIX = "FORJIA_RESULT "
SCRIPTS_DIR = Path(__file__).resolve().parent / "scripts"
DEFAULT_TIMEOUT_S = 600


def resolve_script(script: str) -> Path:
    """A bundled script by name (mesh_report) or a path to any script."""
    bundled = SCRIPTS_DIR / (script if script.endswith(".py") else f"{script}.py")
    if bundled.is_file():
        return bundled
    path = Path(script)
    if path.is_file():
        return path
    names = sorted(p.stem for p in SCRIPTS_DIR.glob("*.py") if not p.stem.startswith("forjia_"))
    raise BadInput(f"Script not found: {script}", {"bundled": names})


def trusted_script(script: str) -> str:
    """For the MCP server: only bundled scripts and scripts shipped inside a skill.

    An MCP tool call can be auto-approved by a client where a shell command is not, so running
    any file with Blender's unrestricted Python stays a CLI-only action.
    """
    from forjia.skills.discovery import skills_dir

    path = resolve_script(script).resolve()
    roots = [SCRIPTS_DIR.resolve()]
    found = skills_dir()
    if found:
        roots.append(found.resolve())
    if not any(path.is_relative_to(root) for root in roots):
        raise BadInput(f"Over MCP, blender_run runs only bundled or skill scripts; run {script} "
                       "with `forjia blender run` in a terminal instead.")
    return str(path)


def parse_result(output: str) -> dict | None:
    for line in reversed(output.splitlines()):
        if line.startswith(RESULT_PREFIX):
            return json.loads(line[len(RESULT_PREFIX):])
    return None


def blender_command(script: Path, blend: str | None, args: list[str],
                    factory: bool = True) -> list[str]:
    blender = require("blender", "run Blender scripts")
    command = [blender, "--background"]
    if factory:
        command.append("--factory-startup")
    if blend:
        command.append(blend)
    return [*command, "--python-exit-code", "1", "--python", str(script), "--", *args]


def run_script(script: str, blend: str | None = None, args: list[str] | None = None,
               timeout: float = DEFAULT_TIMEOUT_S, factory: bool = True) -> Envelope:
    if blend and not Path(blend).is_file():
        raise BadInput(f"Blend file not found: {blend}")
    policy.require("blender", Path(blend).resolve().parent if blend else None)
    path = resolve_script(script)
    command = blender_command(path, blend, args or [], factory)
    result = run(command, timeout=timeout, env={"FORJIA_BLENDER": str(SCRIPTS_DIR)})
    log = write_log(f"blender-{path.stem}", result.output)
    payload = parse_result(result.stdout)
    if result.timed_out:
        return failed(f"Blender timed out after {timeout} s running {path.name}.", {"log": log})
    if payload is None:
        return failed(f"{path.name} did not print a FORJIA_RESULT line (exit {result.returncode}).",
                      {"log": log, "tail": result.output[-1500:]})
    warnings = list(payload.pop("warnings", []))
    if not result.ok or payload.get("ok") is False:
        return failed(payload.pop("summary", f"{path.name} reported a failure."),
                      {**payload, "log": log}, warnings)
    summary = payload.pop("summary", f"{path.name} finished.")
    return ok(summary, {**payload, "log": log}, warnings)
