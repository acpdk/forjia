"""Tests for skills/ui-hud-design/scripts/check_hud.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/ui-hud-design"
SCRIPT = SKILL / "scripts/check_hud.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_template_passes_on_console():
    code, out = run(SKILL / "assets/hud-spec.csv", "--platform", "console", "--json")
    assert code == 0, out
    contrast = {e["element"]: e["contrast"] for e in json.loads(out)["data"]["elements"]}
    assert contrast["subtitle"] == 21.0


def test_problems(tmp_path):
    path = tmp_path / "hud.csv"
    path.write_text(
        "element,priority,kind,fg,bg,size_px_1080p,colour_only,safe_area,scales_to_200\n"
        "timer,critical,text,#777777,#666666,20,no,no,no\n"
        "danger,secondary,icon,#ff0000,#000000,,yes,yes,\n", encoding="utf-8")
    code, out = run(path, "--platform", "console", "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    for text in ("timer: contrast", "under 26 px", "does not scale to 200", "outside the safe",
                 "danger: meaning carried by colour alone"):
        assert text in problems
    code, out = run(path, "--platform", "pc", "--json")
    assert "under 18 px" not in out


def test_bad_colour(tmp_path):
    path = tmp_path / "hud.csv"
    path.write_text("element,priority,kind,fg,bg\nx,critical,text,red,#000000\n")
    assert run(path)[0] == 2


def test_text_scaling_follows_the_scope(tmp_path):
    path = tmp_path / "hud.csv"
    path.write_text(
        "element,priority,kind,fg,bg,size_px_1080p,colour_only,safe_area,scales_to_200\n"
        "timer,critical,text,#ffffff,#000000,40,no,yes,no\n", encoding="utf-8")
    code, out = run(path, "--scope", "jam", "--json")
    assert code == 0 and "does not scale to 200" in " ".join(json.loads(out)["warnings"])
    assert run(path, "--scope", "indie", "--json")[0] == run(path, "--json")[0] == 1
