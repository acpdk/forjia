"""Tests for skills/game-soul/scripts/check_soul.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/game-soul"
SCRIPT = SKILL / "scripts/check_soul.py"

BIBLE = """# Style bible: attendance

<!-- Copy to docs/style-bible.md. Check: python <skills>/game-soul/scripts/check_soul.py -->

## Seed

My grandfather kept a logbook with the names of boats that never came back.

## Core emotion

Quiet grief that turns into care; it peaks when the last name is written.

## Odd rule

The lamp only burns while you write in the logbook.

## Tone

- is: patient, like a long night shift
- is: dry humour between neighbours
- is not: heroic; nobody saves the world

## Palette

- `#4a4e57` graphite: the pencil in the margins
- `#6b3fa0` school-ink violet: the names
- `#3f7d4e` lamp-shade green: the reading lamp
- `#e8dfc8` paper: the logbook pages

## Writing voice

- Short sentences, present tense.
- Nobody says "destiny".
- Each keeper repeats one phrase from their trade.

> Wind from the north again. Wrote Santa Clara twice, to be sure.

## Sound

- A harmonium recorded in an empty room.
- Pencil scratching as rhythm.
- Never a choir.

## References outside games

| Reference | Medium | What we take |
|---|---|---|
| Andrew Wyeth, Christina's World | painting | wide empty ground and one figure |
| Agnès Varda, The Gleaners and I | film | small lives told with care |
| Arvo Pärt, Spiegel im Spiegel | music | slow repetition |
| Boat-building with clinker planks | craft | overlapping, visible joins |

## Neighbours

- A famous lighthouse horror game: its green fog
- A famous cosy island game: its pastel palette
- A famous sailing adventure: its cel-shaded sea

## Seed trace

| System | From the seed |
|---|---|
| Core loop | writing names keeps the boats' lights burning |
| Protagonist | a keeper of lists, like the grandfather |
| Art | the logbook's graphite and ink colours |
| Sound and music | the hum of the lamp he read under |
| Writing | margins notes in short dry lines |

## Allowed on purpose

Hurry-Urgency: the storm warning on the radio is a real broadcast phrase

## Banned

- no sea monster
kraken
"""


def run(*args, cwd=None):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    return result.returncode, json.loads(result.stdout)


def obvious():
    return json.loads((SKILL / "assets/obvious.json").read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")
    return path


def test_example_obvious_file_passes():
    code, out = run("obvious", SKILL / "assets/obvious.json")
    assert code == 0, out


def test_choice_on_the_obvious_list_fails(tmp_path):
    data = obvious()
    data["decisions"][1]["choice"] = "A young orphan"
    data["decisions"][2]["obvious"] = data["decisions"][2]["obvious"][:4]
    data["decisions"][3]["seed_link"] = "colours"
    data["decisions"] = [d for d in data["decisions"] if d["decision"] != "title"]
    code, out = run("obvious", write(tmp_path / "obvious.json", data))
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "protagonist: the choice 'A young orphan'" in found
    assert "mechanic: list at least 5" in found
    assert "palette: 'seed_link'" in found
    assert "missing key decisions: title" in found


def test_filled_bible_passes_and_template_fails(tmp_path):
    code, out = run("bible", write(tmp_path / "bible.md", BIBLE))
    assert code == 0, out
    assert out["data"]["banned"] == ["sea monster", "kraken"]
    assert out["data"]["allowed"] == {"hurry-urgency":
                                      "the storm warning on the radio is a real broadcast phrase"}
    code, out = run("bible", SKILL / "assets/style-bible.md")
    assert code == 1
    assert any("placeholder" in p for p in out["data"]["problems"])


def test_bible_rejects_game_references_and_a_grey_palette(tmp_path):
    bible = BIBLE.replace("| painting |", "| video game |")
    for hex_value in ("#6b3fa0", "#3f7d4e", "#e8dfc8"):
        bible = bible.replace(hex_value, "#5a5550")
    code, out = run("bible", write(tmp_path / "bible.md", bible))
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "is a game" in found
    assert "grey" in found


def test_text_scan_finds_cliches_and_respects_the_bible(tmp_path):
    folder = tmp_path / "dialogue"
    folder.mkdir()
    write(folder / "intro.json", json.dumps({"lines": [
        "Greetings, traveler. Elara will tell you of the prophecy.",
        "Before it's too late, write the names.",
        "Beware the sea monster.",
        "Todo fue un sueño.",
        "Wrote Santa Clara twice."]}, ensure_ascii=False, indent=1))
    write(folder / "notes.gd", "var enemy1 = 'NPC 1'")
    bible = write(tmp_path / "bible.md", BIBLE)
    (folder / "picture.txt").write_bytes(b"\x89PNG\x00\xff\xfe")
    code, out = run("text", "--bible", bible, folder)
    assert code == 1
    found = {h["cliche"] for h in out["data"]["hits"]}
    assert found == {"npc-greeting", "ai-default-names", "chosen-one", "banned", "all-a-dream"}
    assert out["data"]["files"] == 1
    assert any("not UTF-8" in w for w in out["warnings"])
    assert run("text", folder, tmp_path / "missing")[0] == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    code, out = run("text", empty)
    assert code == 0 and out["data"]["files"] == 0


def test_ordinary_text_is_not_a_cliche(tmp_path):
    path = write(tmp_path / "lines.json", json.dumps([
        "Hit them to attack the gate.", "Tap twice to continue.", "After the war we moved.",
        "Tras la guerra volvimos.", "Echoes of the bell.", "enemy2 waits by the door.",
        "<input placeholder=\"name\">", "Todo está listo."], ensure_ascii=False))
    code, out = run("text", path)
    assert code == 0, out["data"]["hits"]
    write(path, json.dumps(["Press A to jump.", "Pulsa X para saltar.", "Guard 2 says hi."],
                           indent=1))
    found = [h["cliche"] for h in run("text", path)[1]["data"]["hits"]]
    assert found == ["tutorial-prompt", "tutorial-prompt", "placeholder-names"]


def test_clean_text_passes(tmp_path):
    path = write(tmp_path / "story.md", "Wind from the north again. Wrote Santa Clara twice.\n")
    code, out = run("text", path)
    assert code == 0, out


def test_lookalike_fails_the_screenshot_test(tmp_path):
    (tmp_path / "captures").mkdir()
    (tmp_path / "captures/level-01.png").write_bytes(b"png")
    good = {"neighbours": ["Game A", "Game B", "Game C"],
            "items": [{"artifact": "captures/level-01.png", "kind": "image",
                       "blind_description": "A violet pencil harbour at dusk.",
                       "confused_with": None, "verdict": "pass"}]}
    path = write(tmp_path / "shots.json", good)
    code, out = run("screenshots", path, "--root", tmp_path)
    assert code == 0, out
    bad = copy.deepcopy(good)
    bad["items"][0].update(confused_with="Game B", verdict="pass")
    bad["items"].append({"artifact": "captures/missing.png", "kind": "image",
                         "blind_description": "", "verdict": "fail"})
    bad["neighbours"] = ["Game A"]
    code, out = run("screenshots", write(tmp_path / "bad.json", bad), "--root", tmp_path)
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "mistaken for Game B" in found
    assert "does not exist" in found
    assert "blind_description" in found
    assert "'neighbours'" in found


def test_long_artifact_path_is_a_problem_not_a_crash(tmp_path):
    data = {"neighbours": ["A", "B", "C"],
            "items": [{"artifact": "x" * 5000, "kind": "image", "blind_description": "d",
                       "confused_with": None, "verdict": "pass"}]}
    code, out = run("screenshots", write(tmp_path / "s.json", data), "--root", tmp_path)
    assert code == 1
    assert "does not exist" in "\n".join(out["data"]["problems"])


def test_bad_input_exit_2(tmp_path):
    assert run("obvious", tmp_path / "none.json")[0] == 2
    assert run("screenshots", write(tmp_path / "x.json", "{not json"))[0] == 2
