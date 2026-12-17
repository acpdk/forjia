"""Tests for skills/multiplayer-design/scripts/check_net_design.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/multiplayer-design"
SCRIPT = SKILL / "scripts/check_net_design.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_template_passes():
    code, out = run(SKILL / "assets/net-systems.csv", "--json")
    assert code == 0, out


def test_problems(tmp_path):
    path = tmp_path / "net.csv"
    path.write_text(
        "system,authority,competitive,latency_sensitive,hiding,client_trusted,mitigation\n"
        "movement,client,yes,yes,none,position,\n"
        "score,host,yes,no,none,none,\n"
        "doors,cloud,no,no,magic,none,\n", encoding="utf-8")
    code, out = run(path, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    assert code == 1
    assert "movement: latency-sensitive but hides no delay" in problems
    assert "trusted with 'position'" in problems
    assert "client authority and no mitigation" in problems
    assert "authority 'cloud'" in problems
    assert "unknown hiding" in problems
    assert any("host authority" in w for w in envelope["warnings"])


def test_bad_input(tmp_path):
    path = tmp_path / "net.csv"
    path.write_text("system\nx\n")
    assert run(path)[0] == 2
