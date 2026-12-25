"""Tests for skills/game-soul/scripts/check_soul.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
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

## Music

- Instruments: harmonium, nylon guitar, fog horn, pencil percussion
- Key and mode: D dorian
- Tempo: 70-96
- Motif: four notes, the rhythm of a name written in pencil

## Cohesion

| Domain | Rule | From the seed |
|---|---|---|
| art | graphite outlines with one ink colour per scene | the logbook pages |
| scenery | every room has a window toward the sea | the keeper's watch |
| ui | icons drawn as pencil marks in margins | the margin notes |
| music | every cue quotes the four-note name motif | the names written down |
| sfx | effects recorded from paper, wood and brass only | the lighthouse desk |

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
    return json.loads((DESIGN / "obvious.json").read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")
    return path


def test_example_obvious_file_passes():
    code, out = run("obvious", DESIGN / "obvious.json")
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
    assert "mechanic: 'obvious': list at least 5" in found
    assert "palette: 'seed_link'" in found
    assert "missing key decisions: title" in found


@pytest.mark.parametrize("story", [True, False])
def test_a_game_with_a_story_decides_its_ending(tmp_path, monkeypatch, story):
    (tmp_path / ".forjia").mkdir()
    write(tmp_path / ".forjia/brief.json", {"content": {"narrative": story}})
    monkeypatch.chdir(tmp_path)
    data = obvious()
    data["decisions"] = [d for d in data["decisions"] if d["decision"] != "ending"]
    file = write(tmp_path / "obvious.json", data)
    code, out = run("obvious", file)
    assert code == (1 if story else 0), out
    if story:
        assert out["data"]["problems"] == ["missing key decisions: ending"]
        data["decisions"].append({**data["decisions"][0], "decision": "ending"})
        assert run("obvious", write(file, data))[0] == 0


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


def test_the_notes_of_a_line_table_may_say_anything_plainly(tmp_path):
    bible = write(tmp_path / "bible.md", BIBLE)
    table = "id,speaker,text,meaning,context\na.1,x,{},It was all a dream,NPC 1\n"
    path = write(tmp_path / "lines.csv", table.format("Fine."))
    code, out = run("text", "--bible", bible, path)
    assert code == 0, out["data"]["hits"]
    write(path, table.format("It was all a dream"))
    code, out = run("text", "--bible", bible, path)
    assert code == 1 and [h["line"] for h in out["data"]["hits"]] == [2]


def test_a_voice_sheet_may_name_the_words_nobody_says(tmp_path):
    said = "| Words they would not use | It was all a dream |\n"
    assert run("text", write(tmp_path / "bo.md", "# Voice sheet: bo\n" + said))[0] == 0
    assert run("text", write(tmp_path / "other.md", said))[0] == 1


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


def test_bible_needs_one_score_and_cohesion_rules(tmp_path):
    bible = BIBLE.replace("- Motif: four notes, the rhythm of a name written in pencil\n", "")
    bible = bible.replace("| sfx | effects recorded from paper, wood and brass only | "
                          "the lighthouse desk |\n", "")
    bible = bible.replace("| ui | icons drawn as pencil marks in margins |",
                          "| menus | icons drawn as pencil marks in margins |")
    code, out = run("bible", write(tmp_path / "bible.md", bible))
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "'Motif: ...' line" in found
    assert "domain 'menus'" in found
    assert "needs at least one rule for ui, sfx" in found
    code, out = run("bible", write(tmp_path / "ok.md", BIBLE))
    assert out["data"]["cohesion_rules"] == ["art-1", "music-1", "scenery-1", "sfx-1", "ui-1"]


def cohesion(tmp_path):
    for name in ("title.png", "level-01.png", "mus_title.ogg", "sfx.wav"):
        (tmp_path / name).write_bytes(b"x")
    return {"artifacts": [
        {"id": "title", "domains": ["art", "ui"], "files": ["title.png"]},
        {"id": "level-01", "domains": ["scenery", "art"], "files": ["level-01.png"]},
        {"id": "music", "domains": ["music"], "files": ["mus_title.ogg"]},
        {"id": "effects", "domains": ["sfx"], "files": ["sfx.wav"]}],
        "verdicts": [{"artifact": a, "rule": r, "fits": True, "evidence": "seen in the capture"}
                     for a, r in (("title", "art-1"), ("title", "ui-1"), ("level-01", "art-1"),
                                  ("level-01", "scenery-1"), ("music", "music-1"),
                                  ("effects", "sfx-1"))]}


def test_cohesion_review_passes_when_every_artifact_follows_its_rules(tmp_path):
    bible = write(tmp_path / "bible.md", BIBLE)
    levels = write(tmp_path / "progression.json", {"levels": [{"id": "level-01"}]})
    data = cohesion(tmp_path)
    code, out = run("cohesion", write(tmp_path / "c.json", data), "--bible", bible,
                    "--levels", levels, "--root", tmp_path)
    assert code == 0, out


def test_cohesion_review_finds_outliers_gaps_and_unjudged_levels(tmp_path):
    bible = write(tmp_path / "bible.md", BIBLE)
    levels = write(tmp_path / "progression.json", {"levels": [{"id": "level-01"},
                                                              {"id": "level-02"}]})
    data = cohesion(tmp_path)
    data["verdicts"][4] = {"artifact": "music", "rule": "music-1", "fits": False,
                           "evidence": "the boss cue drops the motif for an epic choir"}
    data["verdicts"].pop(1)
    data["artifacts"].pop(3)
    data["verdicts"].pop()
    data["artifacts"][0]["files"].append("missing.png")
    code, out = run("cohesion", write(tmp_path / "c.json", data), "--bible", bible,
                    "--levels", levels, "--root", tmp_path)
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "music breaks music-1" in found and "epic choir" in found
    assert "title: no verdict for ui-1" in found
    assert "no artifact judged for the 'sfx' rules" in found
    assert "level level-02: needs an artifact" in found
    assert "missing.png does not exist" in found
    assert run("cohesion", tmp_path / "c.json", "--bible", tmp_path / "none.md")[0] == 2


def project(folder, bible):
    (folder / ".forjia/soul").mkdir(parents=True)
    (folder / "docs").mkdir()
    (folder / "game.yaml").write_text("game:\n  name: x\n", encoding="utf-8")
    path = folder / "docs/style-bible.md"
    path.write_text(bible, encoding="utf-8")
    return path


def test_a_reference_every_model_gives_needs_a_reason(tmp_path):
    bible = BIBLE.replace("Andrew Wyeth, Christina's World", "El Principito, Saint-Exupéry")
    path = project(tmp_path / "game", bible)
    code, out = run("bible", path)
    assert code == 1 and "models give it for any game" in out["data"]["problems"][0]
    path.write_text(bible.replace("## Allowed on purpose\n", "## Allowed on purpose\n\n"
                                  "the-little-prince: the person's father read it aloud"),
                    encoding="utf-8")
    assert run("bible", path)[0] == 0


def test_an_idea_of_another_game_of_the_person_is_refused(tmp_path):
    one, two = (project(tmp_path / name, BIBLE) for name in ("one", "two"))
    code, out = run("bible", two)
    assert code == 1 and len(out["data"]["problems"]) == 4
    assert "already in the game 'one'" in out["data"]["problems"][0]
    (tmp_path / "one/game.yaml").unlink()  # a folder that is no game is not compared
    assert run("bible", two)[0] == 0
    assert run("bible", one)[0] == 0


def test_a_choice_of_another_game_is_refused_unless_it_is_on_purpose(tmp_path):
    data = json.loads((DESIGN / "obvious.json").read_text(encoding="utf-8"))
    for name in ("one", "two"):
        project(tmp_path / name, BIBLE)
        write(tmp_path / name / ".forjia/soul/obvious.json", data)
    path = tmp_path / "two/.forjia/soul/obvious.json"
    code, out = run("obvious", path)
    assert code == 1 and "is the one of the game 'one'" in out["data"]["problems"][0]
    for row in data["decisions"]:
        row["repeated_on_purpose"] = "the second part of the same story"
    assert run("obvious", write(path, data))[0] == 0


def test_a_track_is_measured_never_described_as_heard(tmp_path):
    (tmp_path / "title.ogg").write_bytes(b"ogg")
    (tmp_path / "shot.png").write_bytes(b"png")
    shot = {"artifact": "shot.png", "kind": "image", "blind_description": "a pencil harbour",
            "verdict": "pass"}
    track = {"artifact": "title.ogg", "kind": "audio", "blind_description": "a warm harmonium",
             "verdict": "pass"}
    data = {"neighbours": ["A", "B", "C"], "items": [shot, track]}
    code, out = run("screenshots", write(tmp_path / "s.json", data), "--root", tmp_path)
    assert code == 1 and "an agent cannot hear" in out["data"]["problems"][0]
    track["measured"] = "-18 LUFS, D dorian, 72 BPM, harmonium and drum in the score"
    assert run("screenshots", write(tmp_path / "s.json", data), "--root", tmp_path)[0] == 0


def test_what_the_person_asked_for_is_never_a_repeated_idea(tmp_path):
    path = project(tmp_path / "game", BIBLE.replace("Andrew Wyeth, Christina's World",
                                                    "El Principito, Saint-Exupéry"))
    brief = tmp_path / "game/.forjia/brief.json"
    write(brief, {"notes": "A game inspired by The Little Prince."})
    assert run("bible", path)[0] == 0
    # the agent's own choices are not the person's words
    for other in ({"references": ["The Little Prince"], "pitch": "The Little Prince in space"},
                  {"soul": {"seed": "The Little Prince", "seed_source": "agent"}}):
        write(brief, other)
        assert run("bible", path)[0] == 1


def test_a_second_part_may_take_from_the_first(tmp_path):
    data = json.loads((DESIGN / "obvious.json").read_text(encoding="utf-8"))
    for name in ("el-farol", "two"):
        project(tmp_path / name, BIBLE)
        write(tmp_path / name / ".forjia/soul/obvious.json", data)
    files = [("bible", tmp_path / "two/docs/style-bible.md"),
             ("obvious", tmp_path / "two/.forjia/soul/obvious.json")]
    assert [run(*f)[0] for f in files] == [1, 1]
    write(tmp_path / "two/.forjia/brief.json",
          {"settled": {"genre": {"from": "said", "words": "la segunda parte de El Farol"}}})
    assert [run(*f)[0] for f in files] == [0, 0]


@pytest.mark.parametrize("change, problem", [
    ({"same": True}, "in other words"), ({"same": None}, "must be true or false"),
    ({"option": "something else"}, "must copy the obvious option"),
    ({"difference": "it is different"}, "must say in a sentence")])
def test_an_obvious_idea_in_other_words_is_refused(tmp_path, change, problem):
    data = json.loads((DESIGN / "obvious.json").read_text(encoding="utf-8"))
    data["decisions"][0]["nearest"].update(change)
    path = tmp_path / "obvious.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("obvious", path)
    assert code == 1 and problem in json.dumps(out["data"]["problems"])


def test_the_author_of_a_choice_never_judges_it(tmp_path):
    data = obvious()
    path = write(tmp_path / "obvious.json", {**data, "judge": data["author"].upper()})
    code, out = run("obvious", path)
    assert code == 1 and "two different agents" in out["data"]["problems"][0]
    write(path, {k: v for k, v in data.items() if k != "author"})
    assert "'author' must name" in run("obvious", path)[1]["data"]["problems"][0]
    for row in data["decisions"]:
        row["fresh"] = row["fresh"][:4]
    assert "'fresh': list at least 5" in run("obvious", write(path, data))[1]["data"]["problems"][0]


def test_the_worker_passes_its_own_check_before_the_judge(tmp_path):
    data = obvious()
    data["judge"] = ""
    for row in data["decisions"]:
        row.update(fresh=[], nearest={"option": "", "same": None, "difference": ""})
    path = write(tmp_path / "obvious.json", data)
    code, out = run("obvious", path)
    assert code == 0 and "not judged yet" in out["warnings"][0]
    code, out = run("obvious", path, "--judged")
    assert code == 1 and "'judge' must name" in out["data"]["problems"][0]


def test_json_goes_before_or_after_the_subcommand():
    for args in (["--json", "obvious", DESIGN / "obvious.json"],
                 ["obvious", DESIGN / "obvious.json", "--json"]):
        done = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0 and json.loads(done.stdout)["ok"], done.stderr
