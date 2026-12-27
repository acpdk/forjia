"""The code gate: a task that writes code reaches review only when game-code-quality's size check
passes on the files the task owns, so a file is split while its author still has it in mind.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

CODE_SKILL = "game-code-quality"  # a task that loads it writes code, and this gate checks it
CHECK = Path(__file__).resolve().parents[2] / CODE_SKILL / "scripts" / "check_code_size.py"
BASELINE = ".forjia/code-size-baseline.json"
ACCEPT = (f"python <skills>/{CODE_SKILL}/scripts/check_code_size.py <owned paths> --baseline "
          f"{BASELINE} exits 0; the plan refuses `review` until it does")


def with_code_skill(skills: list[str]) -> list[str]:
    return skills if CODE_SKILL in skills else [CODE_SKILL, *skills]


def paths_to_check(task: dict, root: Path) -> list[str]:
    """The owned paths that exist. A task that owns nothing, or that joins the whole game
    (`"gate": "code"`), is checked on every file of the project."""
    if not task["owns"] or task.get("gate") == "code":
        return ["."]
    return [p for p in task["owns"] if (root / p).exists()]


def code_problems(task: dict, root: Path) -> list[str]:
    """Why the task's code is not ready for review; empty when it is, or when it writes none."""
    paths = paths_to_check(task, root) if CODE_SKILL in task["skills"] else []
    if not paths:
        return []
    if not CHECK.is_file():
        return [f"the {CODE_SKILL} skill is not installed next to this one: {CHECK} is missing"]
    result = subprocess.run([sys.executable, str(CHECK), "--json", "--baseline", BASELINE, "--",
                             *paths], cwd=root, capture_output=True, text=True, encoding="utf-8",
                            check=False)
    if result.returncode not in (0, 1):
        return [f"check_code_size.py could not run: "
                f"{(result.stderr or result.stdout).strip()}"]
    report = json.loads(result.stdout)["report"]
    return [f"{path}: {problem}" for path, row in report.items() for problem in row["problems"]]


def cause_missing(task: dict, note: str | None) -> bool:
    """Code sent back by a review returns with the root cause of what was wrong."""
    return CODE_SKILL in task["skills"] and task["attempts"] > 0 and not (note or "").strip()
