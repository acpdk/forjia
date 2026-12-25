import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "worldbuilding-and-story"
SCRIPT = SKILL / "scripts" / "check_bible.py"

FILLED = """# Story bible

## Premise

When the event happens, the hero must act or lose the thing they want.

## Story in plain words

The hero wants one thing. Somebody else wants it too. In the end the hero decides who keeps it.

## Theme

- Is the first value worth its price?

## Ludonarrative map

| Story says | Mechanic shows | Risk | Resolution |
|---|---|---|---|
| The first value costs | The first resource runs low | none | |
"""


def run(path, *extra):
    result = subprocess.run([sys.executable, str(SCRIPT), str(path), *extra, "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def test_template_fails_until_filled():
    code, out = run(SKILL / "assets" / "story-bible.md", "--scope", "jam")
    assert code == 1
    assert any("TODO" in p for p in out["data"]["problems"])


def test_filled_jam_bible_passes(tmp_path):
    path = tmp_path / "bible.md"
    path.write_text(FILLED, encoding="utf-8")
    code, out = run(path, "--scope", "jam")
    assert code == 0, out


def test_scope_from_game_yaml_and_ludonarrative_rules(tmp_path):
    (tmp_path / "game.yaml").write_text("game:\n  scope: indie\n", encoding="utf-8")
    text = FILLED.replace("| none | |", "| breaks if it is infinite | |")
    text = text.replace("The first resource runs low", "")
    path = tmp_path / "bible.md"
    path.write_text(text, encoding="utf-8")
    code, out = run(path)
    problems = "\n".join(out["data"]["problems"])
    assert code == 1
    assert out["data"]["scope"] == "indie"
    assert "missing section '## World rules'" in problems
    assert "no mechanic expresses" in problems
    assert "has no resolution" in problems


def test_missing_file_exits_2(tmp_path):
    assert run(tmp_path / "none.md")[0] == 2


def test_a_story_nobody_could_tell_a_friend_is_refused(tmp_path):
    path = tmp_path / "bible.md"
    told = FILLED.split("## Story in plain words\n\n")[1].split("\n")[0]
    for text, said in ((FILLED.replace(told, "The hero wants one thing."), "has 1 sentence(s)"),
                       (FILLED.replace(told, f"{told} " * 4), "has 12 sentence(s)"),
                       (FILLED.replace("## Story in plain words", "## Other"), "missing section")):
        path.write_text(text, encoding="utf-8")
        code, out = run(path, "--scope", "jam")
        assert code == 1 and said in "\n".join(out["data"]["problems"]), out
