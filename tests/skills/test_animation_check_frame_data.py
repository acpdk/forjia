import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "animation"
SCRIPT = SKILL / "scripts" / "check_frame_data.py"
HEADER = "action,actor,fps,startup,active,recovery,control_return,answered_by\n"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_table_passes():
    code, out = run(SKILL / "assets" / "frame-data.csv")
    assert code == 0, out
    assert out["data"]["actions"][0]["startup_ms"] == 100


def test_problems_are_found(tmp_path):
    path = tmp_path / "fd.csv"
    path.write_text(HEADER
                    + "dodge,player,60,6,10,8,24,\n"
                    + "jab,player,60,4,2,10,3,\n"
                    + "swipe,npc,30,3,2,10,15,dodge\n"
                    + "bite,npc,30,20,2,10,32,roll\n"
                    + "x,monster,60,1,1,1,2,\n", encoding="utf-8")
    code, out = run(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "jab: control_return 3" in text
    assert "swipe: telegraph 100 ms is not longer than dodge startup 100 ms" in text
    assert "'roll' is not a player action" in text
    assert "actor must be" in text


def test_non_numeric_exits_2(tmp_path):
    path = tmp_path / "fd.csv"
    path.write_text(HEADER + "a,player,60,x,1,1,2,\n", encoding="utf-8")
    assert run(path)[0] == 2
