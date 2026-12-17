"""Tests for skills/accessibility/scripts/check_checklist.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/accessibility"
SCRIPT = SKILL / "scripts/check_checklist.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_empty_template_fails_basic():
    code, out = run(SKILL / "assets/accessibility-checklist.md", "--json")
    assert code == 1
    assert json.loads(out)["data"]["counts"]["basic"]["open"] > 20


def test_tiers_evidence_and_reasons(tmp_path):
    (tmp_path / "captures").mkdir()
    (tmp_path / "captures" / "remap.png").write_bytes(b"png")
    path = tmp_path / "list.md"
    path.write_text(
        "- [x] [basic] Remapping evidence: captures/remap.png\n"
        "- [n/a] [basic] Speech input never required reason: no speech input\n"
        "- [ ] [intermediate] Hold to toggle\n", encoding="utf-8")
    assert run(path, "--root", tmp_path)[0] == 0
    code, out = run(path, "--tier", "intermediate", "--json")
    assert code == 1
    assert "Hold to toggle" in out


def test_missing_evidence_reason_and_file(tmp_path):
    path = tmp_path / "list.md"
    path.write_text(
        "- [x] [basic] Subtitles\n"
        "- [n/a] [basic] Touch targets\n"
        "- [x] [basic] Contrast evidence: captures/none.png\n", encoding="utf-8")
    code, out = run(path, "--root", tmp_path, "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "done without evidence: Subtitles" in problems
    assert "n/a without reason: Touch targets" in problems
    assert "evidence file not found" in problems


def test_bad_input(tmp_path):
    path = tmp_path / "list.md"
    path.write_text("# nothing\n")
    assert run(path)[0] == 2
