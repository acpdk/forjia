import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "cutscene-script"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts" / "check_script.py"
LINES = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "line-table.csv"


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *map(str, extra), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_script_passes_against_the_line_table():
    code, out = run(CRAFT / "scene.fountain", "--lines", LINES)
    assert code == 0, out
    assert out["data"]["scenes"] == 2 and out["data"]["lines"] == 3


def test_problems_are_found(tmp_path):
    long_line = " ".join(["word"] * 400)
    script = tmp_path / "act.fountain"
    script.write_text(
        "INT. CABIN - NIGHT\n\n"
        "[[skip: no]]\n"
        "[[control: none]]\n\n"
        "HARBOUR MASTER\n"
        "Three days and no crossing. [[line: ferry.intro.001]]\n\n"
        "KEEPER\n"
        f"{long_line}\n\n"
        "KEEPER\n"
        "Again. [[line: missing.one]]\n\n"
        "KEEPER\n"
        "Twice. [[line: missing.one]]\n",
        encoding="utf-8")
    code, out = run(script, "--lines", LINES)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("no [[goal", "skip: no needs a reason", "text differs", "has no [[line",
                     "not in the line table", "duplicate line id", "without player control",
                     "ends with control: none"):
        assert expected in text, expected


def test_interactive_beat_resets_the_stretch(tmp_path):
    words = " ".join(["word"] * 200)
    script = tmp_path / "act.fountain"
    script.write_text(
        "EXT. PIER - DUSK\n\n[[goal: talk]]\n[[skip: yes]]\n[[control: none]]\n\n"
        f"KEEPER\n{words} [[line: a.1]]\n\n[[interactive: the player answers]]\n\n"
        f"KEEPER\n{words} [[line: a.2]]\n\n[[control: full]]\n", encoding="utf-8")
    code, out = run(script)
    assert code == 0, out
    assert out["data"]["longest_no_control_s"] == 80


def test_no_scene_is_bad_input(tmp_path):
    script = tmp_path / "empty.fountain"
    script.write_text("Title: nothing\n", encoding="utf-8")
    assert run(script)[0] == 2


def test_wrapped_dialogue_is_one_line_and_block_notes_apply(tmp_path):
    script = tmp_path / "act.fountain"
    script.write_text(
        "INT. CABIN - NIGHT\n\n[[goal: g]]\n[[skip: yes]]\n\n"
        "HARBOUR MASTER\nThree days and not one crossing.\n"
        "Boats don't sit still for no reason. [[line: ferry.intro.001]]\n[[control: none]]\n\n"
        "[[hold: 3s]]\n[[control: full]]\n", encoding="utf-8")
    code, out = run(script, "--lines", LINES)
    assert code == 0, out
    assert out["data"]["lines"] == 1 and out["data"]["longest_no_control_s"] == 3


def test_a_hold_is_the_whole_length_of_its_action(tmp_path):
    head = "INT. ROOM - DAY\n\n[[goal: x]]\n[[skip: yes]]\n[[control: none]]\n\n"
    script = tmp_path / "act.fountain"
    for body, seconds in (("A door opens.\n\n[[hold: 5s]]", 5), ("A door opens. [[hold: 5s]]", 5),
                          ("A door opens.\n\nIt shuts.", 4)):
        script.write_text(f"{head}{body}\n\n[[control: full]]\n", encoding="utf-8")
        code, out = run(script)
        assert code == 0 and out["data"]["no_control_s"] == seconds, (body, out)


def test_lines_may_stay_in_the_table_of_the_dialogue(tmp_path):
    script, tables = tmp_path / "act.fountain", []
    for name in ("one", "two"):
        tables += ["--lines", tmp_path / f"{name}.csv"]
        tables[-1].write_text(f"id,speaker,text\n{name}.a,HERO,Go {name}.\n", encoding="utf-8")
    script.write_text("INT. ROOM - DAY\n\n[[goal: x]]\n[[skip: yes]]\n\nHERO\nGo one. "
                      "[[line: one.a]]\n\nHERO\nGo two. [[line: two.a]]\n", encoding="utf-8")
    assert run(script, *tables)[0] == 0
    assert run(script, *tables[:2])[0] == 1
    assert run(script, *tables, *tables[:2])[0] == 2  # one id in two tables
