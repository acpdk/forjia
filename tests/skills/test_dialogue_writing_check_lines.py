import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "dialogue-writing"
CRAFT = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts" / "check_lines.py"


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *extra, "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_bundled_table_passes():
    code, out = run(CRAFT / "line-table.csv")
    assert code == 0, out


def test_problems_are_found(tmp_path):
    long_text = " ".join(["word"] * 40)
    path = tmp_path / "lines.csv"
    path.write_text(
        "id,speaker,text,context,duration_s\n"
        f"a.1,npc,{long_text},,\n"
        "a.1,npc,You found %d coins,,\n"
        "Bad-Id,,GUARD: Halt!,,\n"
        "a.2,npc,One two three four five six seven eight nine ten,,1\n",
        encoding="utf-8")
    code, out = run(path)
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    for expected in ("subtitle lines", "duplicate id", "positional placeholder",
                     "id must be lowercase", "missing speaker", "speaker name written",
                     "wpm"):
        assert expected in text, expected


def test_missing_column_exits_2(tmp_path):
    path = tmp_path / "lines.csv"
    path.write_text("id,text\na,b\n", encoding="utf-8")
    assert run(path)[0] == 2


def test_thin_bark_sets_are_found(tmp_path):
    path = tmp_path / "lines.csv"
    path.write_text("id,speaker,text\nbark.guard.hurt.01,guard,Ow!\n"
                    "bark.guard.hurt.02,guard,Argh!\n", encoding="utf-8")
    code, out = run(path)
    assert code == 1
    assert any("bark set has 2 variant" in p for p in out["data"]["problems"])
