import json
import subprocess
import sys
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "fighting-game" / "scripts"
          / "frame_advantage.py")
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "moves.json"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def moves(tmp_path, items, combo_limit=False):
    path = tmp_path / "moves.json"
    path.write_text(json.dumps({"combo_limit": combo_limit, "moves": items}), encoding="utf-8")
    return path


def test_sample_passes():
    code, report = run(SAMPLE)
    assert code == 0, report
    rows = {r["name"]: r for r in report["data"]["moves"]}
    assert rows["jab"]["on_hit"] == 4 and rows["jab"]["on_block"] == 1
    assert rows["mid kick"]["on_block"] == -2 and not rows["mid kick"]["punishable"]
    assert rows["heavy punch"]["punishable"] and rows["rising uppercut"]["punishable"]
    assert not rows["throw"]["punishable"]
    assert report["data"]["fastest_startup"] == 3


def test_infinite_combo_without_limit(tmp_path):
    jab = {"name": "jab", "startup": 4, "active": 2, "recovery": 7, "hitstun": 12,
           "blockstun": 9}
    code, report = run(moves(tmp_path, [jab]))
    assert code == 1
    assert "infinite combo" in report["data"]["problems"][0]
    assert run(moves(tmp_path, [jab], combo_limit=True))[0] == 0


def test_endless_blockstring_and_warnings(tmp_path):
    items = [{"name": "rapid", "startup": 5, "active": 1, "recovery": 4, "hitstun": 0,
              "blockstun": 9},
             {"name": "heavy", "startup": 15, "active": 3, "recovery": 20, "hitstun": 25,
              "blockstun": 18}]
    code, report = run(moves(tmp_path, items, combo_limit=True))
    assert code == 1
    assert "endless blockstring" in report["data"]["problems"][0]
    items[0]["blockstun"] = 7
    items[0]["startup"] = 10
    code, report = run(moves(tmp_path, items, combo_limit=True))
    assert code == 0
    assert report["warnings"] == []


def test_no_safe_move_warns(tmp_path):
    items = [{"name": "slow", "startup": 10, "active": 3, "recovery": 30, "hitstun": 20,
              "blockstun": 10}]
    code, report = run(moves(tmp_path, items))
    assert code == 0
    assert "no move is safe" in report["warnings"][0]


def test_bad_input_exit_2(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert run(moves(tmp_path, []))[0] == 2
    assert run(moves(tmp_path, [{"name": "x", "startup": 0, "active": 1, "recovery": 1}]))[0] == 2
