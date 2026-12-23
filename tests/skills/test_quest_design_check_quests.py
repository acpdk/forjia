import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "quest-design"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts" / "check_quests.py"


def run(path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_sheet_passes():
    code, out = run(CRAFT / "quest-sheet.json")
    assert code == 0, out


def test_problems_are_found(tmp_path):
    sheet = {"themes": ["trust"], "quests": [
        {"id": "a", "kind": "main", "title": "A", "giver": "G", "journal": "j",
         "reward": "r", "requires": ["b"], "objectives": [{"text": "x" * 90, "marker": True}]},
        {"id": "b", "kind": "side", "title": "B", "giver": "G", "journal": "j",
         "reward": "", "requires": ["a"], "objectives": []},
        {"id": "b", "kind": "weird", "title": "C", "giver": "G", "journal": "j",
         "reward": "r", "theme": "greed", "requires": ["zzz"],
         "objectives": [{"text": "Go"}]}]}
    path = tmp_path / "q.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    code, out = run(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("duplicate quest id 'b'", "missing reward", "no objectives",
                     "objective 1 is 90 chars", "side quest does not say", "kind must be",
                     "theme 'greed' is not", "unknown quest 'zzz'"):
        assert expected in text, expected


def test_prerequisite_cycle(tmp_path):
    quest = {"kind": "main", "title": "T", "giver": "G", "journal": "j", "reward": "r",
             "objectives": [{"text": "Go", "marker": True}]}
    sheet = {"quests": [{**quest, "id": "a", "requires": ["b"]},
                        {**quest, "id": "b", "requires": ["a"]}]}
    path = tmp_path / "q.json"
    path.write_text(json.dumps(sheet), encoding="utf-8")
    code, out = run(path)
    assert code == 1
    assert any("prerequisite cycle" in p for p in out["data"]["problems"])


def test_bad_input_exits_2(tmp_path):
    path = tmp_path / "q.json"
    path.write_text("[]", encoding="utf-8")
    assert run(path)[0] == 2
