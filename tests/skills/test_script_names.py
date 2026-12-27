"""Scripts of several skills are loaded in one process (the delivery gate, the orchestrator), where
two modules of the same name would replace each other without a word, and one of the standard
library would replace a module of ours."""

import ast
import sys
from collections import Counter
from pathlib import Path

import task_accept

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def imported(script: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
        elif isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
    return names


def test_a_module_that_scripts_import_has_a_name_of_its_own():
    folders = [sorted(folder.glob("*.py")) for folder in SKILLS.glob("*/scripts")]
    names = Counter(p.stem for scripts in folders for p in scripts)
    shared = {name for scripts in folders for script in scripts
              for name in imported(script) & {p.stem for p in scripts}}
    assert "delivery_files" in shared
    assert not shared & sys.stdlib_module_names
    assert not [name for name in sorted(shared) if names[name] > 1]


def test_a_part_of_a_script_never_passes_as_a_check(tmp_path):
    """Run by itself it prints nothing and exits 0."""
    problem, _ = task_accept.run_command(["feature-qa/qa_check.py", "docs/plan.json"], tmp_path)
    assert "checks nothing" in problem
