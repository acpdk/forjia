import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "vfx"
SCRIPT = SKILL / "scripts" / "check_vfx_sheet.py"
HEADER = ("effect,role,owner,anticipation_ms,impact_ms,dissipation_ms,max_particles,"
          "max_instances,colour_key\n")


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *extra, "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_sheet_passes_within_budget():
    code, out = run(SKILL / "assets" / "vfx-sheet.csv", "--budget", "2000")
    assert code == 0, out
    assert out["data"]["peak_particles"] == 1220


def test_problems_are_found(tmp_path):
    path = tmp_path / "vfx.csv"
    path.write_text(HEADER
                    + "slam,telegraph,enemy,0,0,0,100,2,enemy-red\n"
                    + "hit,hit,player,0,0,100,50,1,player-cyan\n"
                    + "sparks,ambient,world,0,0,0,500,2,enemy-red\n", encoding="utf-8")
    code, out = run(path, "--budget", "1000")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("no anticipation", "needs impact_ms", "gameplay colour 'enemy-red'",
                     "exceed the budget"):
        assert expected in text, expected


def test_bad_number_exits_2(tmp_path):
    path = tmp_path / "vfx.csv"
    path.write_text(HEADER + "a,hit,player,x,0,0,1,1,c\n", encoding="utf-8")
    assert run(path)[0] == 2
