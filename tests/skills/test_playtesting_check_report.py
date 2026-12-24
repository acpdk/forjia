"""Tests for skills/playtesting/scripts/check_report.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/playtesting"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts/check_report.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_template_passes_and_ranks():
    code, out = run(FIXTURES / "issue-log.csv", "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["ranked"][0]["id"] == "3"


def test_problems_and_warnings(tmp_path):
    path = tmp_path / "issues.csv"
    path.write_text(
        "id,issue,area,evidence,affected,participants,severity,status\n"
        "1,Level is boring,hub,,1,3,2,open\n"
        "2,Stuck behind crate,dock,p1 04:10,2,3,4,\n"
        "3,Menu font,ui,p2 quote,4,3,1,open\n"
        "4,Typo,ui,p2 quote,1,3,1,wont-fix\n", encoding="utf-8")
    code, out = run(path, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    warnings = "\n".join(envelope["warnings"])
    assert code == 1
    assert "issue 1: no evidence" in problems
    assert "issue 2: blocker without a status" in problems
    assert "issue 3: affected 4 of 3" in problems
    assert "issue 4: wont-fix needs a reason" in problems
    assert "reads like an opinion" in warnings
    assert "only 3 participant" in warnings


def test_bad_input(tmp_path):
    path = tmp_path / "issues.csv"
    path.write_text("id,issue\n1,x\n")
    assert run(path)[0] == 2
