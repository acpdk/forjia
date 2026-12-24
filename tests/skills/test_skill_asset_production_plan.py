"""Tests for skills/asset-production-plan/scripts/check_asset_list.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/asset-production-plan"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts/check_asset_list.py"
HEADER = "id,name,type,owner_tool,state,milestone,budget,source,licence,author,url,ai_tool\n"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_template_is_valid_and_credits_match():
    code, report = run(FIXTURES / "assets.csv", "--commercial",
                       "--notices", FIXTURES / "third-party-notices.md")
    assert code == 0, report
    assert report["assets"] == 5
    assert any("AI-generated" in w for w in report["warnings"])


def test_licence_problems(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER
                    + "A-1,MUS_X,music,external,final,beta,,external,,,,\n"
                    + "A-2,SFX_Y,sfx,external,final,beta,,external,CC-BY-4.0,,https://x.org,\n"
                    + "A-3,SFX_Z,sfx,external,final,beta,,external,CC-BY-NC-4.0,Al,https://x.org,\n"
                    + "A-4,T_W,texture,krita,final,beta,,ai-generated,original,,,\n"
                    + "A-4,T_V,texture,krita,done,someday,,stolen,,,,\n")
    code, report = run(path, "--commercial")
    text = " ".join(report["problems"])
    assert code == 1
    for needle in ("needs a licence", "needs the URL", "requires attribution",
                   "forbids commercial", "needs ai_tool", "duplicated", "state 'done'",
                   "milestone 'someday'", "source 'stolen'"):
        assert needle in text, needle


def test_milestone_targets_and_files(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER
                    + "A-1,SM_Rock,mesh,blender,integrated,prototype,,original,original,,,\n"
                    + "A-2,SM_Tree,mesh,blender,brief,beta,,original,original,,,\n")
    (tmp_path / "game").mkdir()
    code, report = run(path, "--milestone", "alpha", "--files", tmp_path / "game")
    text = " ".join(report["problems"])
    assert code == 1
    assert "A-1: due by prototype" in text
    assert "no file named SM_Rock" in text
    assert "A-2" not in text
    (tmp_path / "game" / "SM_Rock.glb").write_bytes(b"")
    code, report = run(path, "--files", tmp_path / "game")
    assert code == 0


def test_bad_input(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("id,name\nA-1,x\n")
    assert run(path)[0] == 2
    assert run(tmp_path / "missing.csv")[0] == 2
