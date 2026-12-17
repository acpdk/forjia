"""Tests for skills/localization/scripts/check_strings.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/localization"
SCRIPT = SKILL / "scripts/check_strings.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def test_template_passes():
    code, out = run(SKILL / "assets/strings.csv", "--json")
    assert code == 0, out


def test_problems(tmp_path):
    path = tmp_path / "strings.csv"
    path.write_text(
        "key,context,max_chars,en,de\n"
        "a,,,You found ,Du hast gefunden \n"
        "a,,,Hello {name},Hallo\n"
        "b,,10,Score: {n},Punktestand insgesamt: {n}\n"
        "c,,,Sword of,\n"
        "d,,,,\n", encoding="utf-8")
    code, out = run(path, "--json", "--require-complete")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    warnings = "\n".join(envelope["warnings"])
    assert code == 1
    assert "a: duplicate key" in problems
    assert "starts or ends with a space" in problems
    assert "placeholders differ" in problems
    assert "max_chars 10" in problems
    assert "d: no en text" in problems
    assert "de: 1 string(s) not translated" in problems
    assert "looks like a fragment" in warnings
    assert "may grow" in warnings


def test_pseudo_keeps_placeholders():
    code, out = run(SKILL / "assets/strings.csv", "--pseudo")
    assert code == 0
    assert "{count}" in out and "Åmmö" in out


def test_bad_input(tmp_path):
    path = tmp_path / "strings.csv"
    path.write_text("id,text\n1,x\n")
    assert run(path)[0] == 2
