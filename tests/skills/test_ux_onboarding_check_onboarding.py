"""Tests for skills/ux-onboarding/scripts/check_onboarding.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/ux-onboarding"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures/craft"
SCRIPT = SKILL / "scripts/check_onboarding.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_template_passes():
    code, out = run(CRAFT / "onboarding-plan.csv", "--json")
    assert code == 0, out


def test_front_loaded_text_tutorial(tmp_path):
    path = tmp_path / "plan.csv"
    path.write_text(
        "mechanic,core,segment,method,safe_first_use,reinforced_segment,prompt_text\n"
        "move,yes,1,doing,yes,2,\n"
        "jump,yes,1,text,no,,Press Space to jump over the gaps that appear in front of you now\n"
        "craft,yes,1,video,yes,1,\n", encoding="utf-8")
    code, out = run(path, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    assert code == 1
    assert "segment 1 introduces 3 mechanics" in problems
    assert "jump: core mechanic taught only by text" in problems
    assert "jump: first use is not safe" in problems
    assert "craft: never reinforced" in problems
    assert "hard-codes an input" in problems
    assert any("words" in w for w in envelope["warnings"])


def test_bad_input(tmp_path):
    path = tmp_path / "plan.csv"
    path.write_text("mechanic,segment\nmove,1\n", encoding="utf-8")
    assert run(path)[0] == 2
