"""Tests for skills/game-sheet-template/scripts/check_sheet.py."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills/game-sheet-template"
SCRIPT = SKILL / "scripts/check_sheet.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_worked_example_is_complete():
    code, report = run(DESIGN / "example-sheet.md")
    assert code == 0, report


def test_template_is_not_complete():
    code, report = run(SKILL / "assets/game-sheet.md")
    assert code == 1
    assert any("template text" in p for p in report["problems"])


def test_repo_and_debt_links(tmp_path):
    sheet = tmp_path / "sheet.md"
    shutil.copy(DESIGN / "example-sheet.md", sheet)
    (tmp_path / "debt.md").write_text("| ID | What |\n|---|---|\n| D-004 | Soak |\n")
    code, report = run(sheet, "--repo", tmp_path, "--debt", tmp_path / "debt.md")
    text = " ".join(report["problems"])
    assert code == 1
    assert "test_corrupt_saves.gd not found" in text
    assert "D-005 not in the debt list" in text
    assert "D-004" not in text


def test_pillar_count_and_unlinked_guarantee(tmp_path):
    sheet = tmp_path / "sheet.md"
    sheet.write_text("## What and for whom\nA game.\n\n## Pillars\n1. **Fun**: yes\n\n"
                     "## Guarantees\n| Guarantee | Tests |\n|---|---|\n| No crash | soon |\n")
    code, report = run(sheet, "--scope", "jam")
    text = " ".join(report["problems"])
    assert code == 1
    assert "need 2 to 4" in text
    assert "link test files" in text
    assert "missing section" not in text


def test_missing_file_exit_2(tmp_path):
    assert run(tmp_path / "none.md")[0] == 2
