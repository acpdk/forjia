"""Tests for skills/release-checklist/scripts/check_release.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/release-checklist"
SCRIPT = SKILL / "scripts/check_release.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_template_has_open_items_and_scope_filters():
    _, jam = run(SKILL / "assets/release-checklist.md", "--scope", "jam")
    code, aaa = run(SKILL / "assets/release-checklist.md", "--scope", "aaa")
    assert code == 1
    assert jam["items"] < aaa["items"]
    assert not any("certification" in line.lower() for line in jam["open"])
    assert any("certification" in line.lower() for line in aaa["open"])


def test_done_and_not_applicable(tmp_path):
    path = tmp_path / "release.md"
    path.write_text("## Builds\n- [x] Build exists\n- [~] Web build N/A: desktop only game\n"
                    "- [ ] Cert run {aa}\n")
    build = tmp_path / "game.exe"
    build.write_bytes(b"")
    code, report = run(path, "--scope", "indie", "--require", build)
    assert code == 0, report


def test_not_applicable_needs_reason_and_files(tmp_path):
    path = tmp_path / "release.md"
    path.write_text("## Legal\n- [~] Privacy policy\n")
    code, report = run(path, "--scope", "jam", "--require", tmp_path / "missing.zip")
    assert code == 1
    assert len(report["open"]) == 2


def test_bad_input(tmp_path):
    path = tmp_path / "empty.md"
    path.write_text("# nothing\n")
    assert run(path, "--scope", "indie")[0] == 2
    assert run(tmp_path / "missing.md", "--scope", "indie")[0] == 2
