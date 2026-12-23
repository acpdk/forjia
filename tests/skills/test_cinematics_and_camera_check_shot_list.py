import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "cinematics-and-camera"
SCRIPT = SKILL / "scripts" / "check_shot_list.py"
HEADER = "scene,shot,duration_s,size,axis_side,player_control,skippable,handoff\n"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_list_passes():
    code, out = run(Path(__file__).resolve().parents[1] / "fixtures/craft/shot-list.csv")
    assert code == 0, out
    assert out["data"]["shots"] == 5


def test_problems_are_found(tmp_path):
    path = tmp_path / "shots.csv"
    path.write_text(HEADER
                    + "s1,1,2,ms,L,none,no,\n"
                    + "s1,2,0,huge,R,none,yes,\n", encoding="utf-8")
    code, out = run(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("must be skippable", "crosses the line", "duration_s",
                     "size must be", "hand-off"):
        assert expected in text, expected


def test_missing_columns_exit_2(tmp_path):
    path = tmp_path / "shots.csv"
    path.write_text("scene,shot\n", encoding="utf-8")
    assert run(path)[0] == 2
