"""Godot paths and process helpers shared by the Godot backend modules."""

from __future__ import annotations

import json
from pathlib import Path

from forjia.engines.base import log_issues
from forjia.envelope import BadInput
from forjia.logfile import write_log
from forjia.proc import ProcResult, run

PROJECT_FILE = "project.godot"
GD_DIR = Path(__file__).resolve().parent / "gd"
RESULT_PREFIX = "FORJIA_RESULT "
IMPORT_TIMEOUT_S = 600
UNKNOWN_ARG_MARKERS = ("Unknown argument", "Invalid argument", "unrecognized")


def to_res(project: Path, path: Path) -> str:
    return "res://" + path.resolve().relative_to(project.resolve()).as_posix()


def from_res(project: Path, res: str) -> Path:
    if not res.startswith("res://"):
        raise BadInput(f"Expected a res:// path, got {res}")
    target = (project / res[len("res://"):]).resolve()
    if not target.is_relative_to(project.resolve()):
        raise BadInput(f"{res} points outside the project.")
    return target


def run_godot(binary: str, project: Path, args: list[str], timeout: float,
              label: str) -> tuple[ProcResult, dict, str]:
    """Run Godot on a project; return (result, issues, log path)."""
    result = run([binary, "--path", str(project), *args], timeout=timeout)
    log = write_log(f"godot-{label}", result.output)
    return result, log_issues(result.output), log


def import_project(binary: str, project: Path) -> tuple[ProcResult, dict, str]:
    """Import all resources headless: `--import` (4.3+), else `--editor --quit`."""
    result, issues, log = run_godot(binary, project, ["--headless", "--import"],
                                    IMPORT_TIMEOUT_S, "import")
    if result.returncode != 0 and any(m in result.output for m in UNKNOWN_ARG_MARKERS):
        result, issues, log = run_godot(binary, project, ["--headless", "--editor", "--quit"],
                                        IMPORT_TIMEOUT_S, "import")
    return result, issues, log


def parse_result(output: str) -> dict | None:
    for line in reversed(output.splitlines()):
        if line.startswith(RESULT_PREFIX):
            return json.loads(line[len(RESULT_PREFIX):])
    return None
