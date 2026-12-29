"""`forjia run SKILL/SCRIPT.py ARGS`: run a skill's own script from the game's folder.

`python <path of the skill>/scripts/x.py` needs three things that change from computer to computer:
the name of the interpreter (`python`, `python3`, `py`), where the skills are, and Pillow for the
scripts that read pictures. forjia already knows all three. The script keeps its own output and
exit code, so its page says the same whoever starts it.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from forjia.access import policy
from forjia.envelope import EXIT_FAILED, BadInput, ForjiaError, emit
from forjia.skills.discovery import SKILL_FILE, require_skills_dir

USAGE = "forjia run SKILL/SCRIPT.py [ARGS]"


def is_part(script: Path) -> bool:
    """A module other scripts of its folder import: run by itself it checks nothing and exits 0."""
    if "__main__" in script.read_text(encoding="utf-8"):
        return False
    imported = re.compile(rf"^\s*(?:from|import) {re.escape(script.stem)}\b", re.MULTILINE)
    return any(imported.search(other.read_text(encoding="utf-8"))
               for other in script.parent.glob("*.py") if other != script)


def find_script(name: str, path: str | None = None) -> Path:
    """`feature-qa/qa_cases.py`, or the long form `<skills>/feature-qa/scripts/qa_cases.py`."""
    root = require_skills_dir(path)
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".")]
    if len(parts) >= 3 and parts[-2] == "scripts":
        parts = [parts[-3], parts[-1]]
    if len(parts) != 2 or ".." in parts:
        raise BadInput(f"'{name}' is not a skill script.", next=USAGE)
    skill, script = parts
    folder = root / skill
    if not (folder / SKILL_FILE).is_file():
        raise BadInput(f"Unknown skill '{skill}'.", next="forjia skills list --engines all")
    target = folder / "scripts" / (script if script.endswith(".py") else f"{script}.py")
    if not target.is_file() or is_part(target):
        names = sorted(p.name for p in (folder / "scripts").glob("*.py") if not is_part(p))
        raise BadInput(f"{skill} has no script {script}.", {"scripts": names}, next=USAGE)
    return target


def run_script(name: str, args: list[str]) -> int:
    """The script's exit code; its output goes straight to ours."""
    from forjia.assets import bank  # it reads this module

    try:
        script = find_script(name)
    except BadInput as exc:
        return emit(exc.envelope())
    try:
        given = bank.environment() if script.parent.parent.name == "free-assets" else {}
        if given:
            policy.require("network")
    except ForjiaError as exc:
        return emit(exc.envelope())
    code = subprocess.run([sys.executable, str(script), *args], check=False,
                          env={**os.environ, **given}).returncode
    return code if code >= 0 else EXIT_FAILED  # ended by a signal
