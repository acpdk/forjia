"""Reading the project, its bot runs and the checks of the skills installed next to this one."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
RUNS = ".forjia/bot-runs"
RUN_PLAN = ".forjia/plan.json"
MENUS = "docs/menu-flow.json"


class InputError(Exception):
    pass


def sibling(skill: str, name: str):
    """Load a check script from a skill installed next to this one."""
    script = SKILLS / skill / "scripts" / f"{name}.py"
    if not script.is_file():
        raise InputError(f"the delivery gate needs the {skill} skill installed next to "
                         f"release-checklist: {script} is missing")
    if str(script.parent) not in sys.path:  # it imports modules of its own folder
        sys.path.append(str(script.parent))
    spec = importlib.util.spec_from_file_location(f"gate_{name}", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def results(runs: list[Path]) -> list[dict]:
    found = []
    for base in runs:
        files = [base] if base.is_file() else sorted(base.rglob("result.json"))
        for file in files:
            try:
                data = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict):
                found.append({**data, "_file": str(file)})
    return found
