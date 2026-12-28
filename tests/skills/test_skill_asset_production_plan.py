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


def row(row_id, name, licence, state="final", source="external", notes=""):
    return f"{row_id},{name},sfx,external,{state},beta,,{source},{licence},Al,https://x.org,,{notes}\n"


def test_an_external_asset_with_no_real_permission_is_refused(tmp_path):
    path = tmp_path / "a.csv"
    words = ("unknown", "Royalty-free", "fair use", "All rights reserved", "free", "original")
    path.write_text(HEADER + "".join(row(f"A-{i}", f"S{i}", w) for i, w in enumerate(words)))
    code, report = run(path)
    assert code == 1
    assert len([p for p in report["problems"] if "gives no permission" in p]) == len(words)


def test_open_licences_need_no_proof(tmp_path):
    path = tmp_path / "a.csv"
    ids = ("CC0-1.0", "CC-BY-4.0", "CC-BY-SA-3.0", "CC-BY-NC-SA-4.0", "OFL-1.1", "MIT",
           "Apache-2.0")
    path.write_text(HEADER + "".join(row(f"A-{i}", f"S{i}", w) for i, w in enumerate(ids)))
    assert run(path)[0] == 0


def test_a_licence_that_is_not_open_needs_its_proof_once_the_file_is_in_the_project(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER + row("A-1", "S1", "store-licence") + row("A-2", "S2", "Pack EULA")
                    + row("A-3", "S3", "store-licence", state="brief"))
    code, report = run(path)
    assert code == 1
    assert [p[:3] for p in report["problems"]] == ["A-1", "A-2"]
    (tmp_path / "licences").mkdir()
    (tmp_path / "licences/A-1.pdf").write_bytes(b"receipt")
    (tmp_path / "licences/A-2.txt").write_bytes(b"")  # an empty file proves nothing
    code, report = run(path)
    assert [p[:3] for p in report["problems"]] == ["A-2"]


def test_a_file_that_no_row_covers_is_refused(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text(HEADER.rstrip("\n") + ",notes\n"
                    + row("A-1", "SFX_Step", "CC0-1.0")
                    + row("A-2", "hero", "original", source="original")
                    + row("A-3", "Rocks", "CC0-1.0", notes="free/rocks/a.png; packs/stone/")
                    + row("A-5", "Wood Planks", "CC0-1.0")
                    + row("A-4", "MUS_Old", "CC0-1.0", state="cut"))
    game = tmp_path / "game"
    covered = ("SFX_Step.wav", "sfx_step_02.ogg", "hero/idle.png", "a.png", "packs/stone/b.png",
               "wood_planks_diff_2k.png",
               "level.json", ".godot/cache.png")
    loose = ("SFX_Stepladder.wav", "logo.png", "MUS_Old.ogg", "limestone/c.png")
    for name in covered + loose:
        (game / name).parent.mkdir(parents=True, exist_ok=True)
        (game / name).write_bytes(b"x")
    code, report = run(path, "--every-file", game)
    assert code == 1
    found = {p.split(": ")[0].removeprefix(game.as_posix() + "/") for p in report["problems"]}
    assert found == set(loose)
    for name in loose:
        (game / name).unlink()
    assert run(path, "--every-file", game)[0] == 0
    assert run(path, "--every-file", tmp_path / "missing")[0] == 2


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
