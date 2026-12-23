import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "game-text"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts" / "check_game_text.py"


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *extra],
                            capture_output=True, text=True, check=False)
    return result.returncode, result.stdout


def check(path, *extra):
    code, out = run(path, *extra, "--json")
    return code, json.loads(out)


def test_bundled_table_passes():
    code, out = check(CRAFT / "game-text.csv")
    assert code == 0, out
    assert out["warnings"] == []


def test_problems_are_found(tmp_path):
    path = tmp_path / "text.csv"
    path.write_text(
        "id,kind,text,max_chars\n"
        "a.1,prompt,Press E to open the door.,\n"
        "a.2,tutorial,Hold [Space] to jump.,\n"
        "a.3,button,Continue the adventure right now please,\n"
        "a.3,objective,Find {} coins,\n"
        "Bad,menu_item,Quit,\n"
        "a.4,banner,Hello,\n"
        "a.5,prompt,Press A to jump.,\n"
        "a.6,item_name,Lamp,3\n", encoding="utf-8")
    code, out = check(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("hard-coded input 'Press E'", "hard-coded input 'Hold [Space]'",
                     "the button limit is 24", "duplicate id", "positional placeholder",
                     "id must be lowercase", "unknown kind", "hard-coded input 'Press A'",
                     "the item_name limit is 3"):
        assert expected in text, expected


def test_ordinary_words_are_not_input(tmp_path):
    path = tmp_path / "text.csv"
    path.write_text("id,kind,text\na.1,tutorial,{jump} to press a lever with your weight.\n"
                    "a.2,item_desc,A map. Worth a lot to someone.\n"
                    "a.3,item_flavor,The lock gives a soft click.\n"
                    "a.4,objective,Hit 2 enemies with the lantern\n"
                    "a.5,codex,Release control of the boat and drift.\n"
                    "a.6,tutorial,{push} to push the square stone.\n", encoding="utf-8")
    assert check(path)[0] == 0


def test_strings_export_for_localization():
    code, out = run(CRAFT / "game-text.csv", "--strings")
    lines = out.splitlines()
    assert code == 0
    assert lines[0] == "key,context,max_chars,en"
    assert lines[1].startswith("menu.main.continue,button")


def test_missing_column_exits_2(tmp_path):
    path = tmp_path / "text.csv"
    path.write_text("id,text\na,b\n", encoding="utf-8")
    assert check(path)[0] == 2


def test_device_words_in_instructions_are_found(tmp_path):
    path = tmp_path / "text.csv"
    path.write_text("id,kind,text\na.1,tutorial,Click on the door to open it.\n"
                    "a.2,prompt,Press the Square button to block.\na.3,prompt,Press Tab.\n",
                    encoding="utf-8")
    code, out = check(path)
    assert code == 1
    assert len(out["data"]["problems"]) == 3
