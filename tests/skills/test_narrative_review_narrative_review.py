import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "narrative-review"
SCRIPT = SKILL / "scripts" / "narrative_review.py"
LINES = Path(__file__).resolve().parents[1] / "fixtures" / "craft" / "line-table.csv"
DIMENSIONS = ("sense", "language", "voice", "subtext", "exposition", "brevity", "flow", "barks",
              "choices", "ludonarrative", "environment", "systems_text", "tone")


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def scored(review, score=3, **override):
    data = json.loads(review.read_text(encoding="utf-8"))
    for dim in DIMENSIONS:
        data["scores"][dim] = {"score": override.get(dim, score),
                               "evidence": "scene.first.001", "gap": "one more pass"}
    data["comparison"] = {"judge": "judge", "different": {}}
    review.write_text(json.dumps(data), encoding="utf-8")


def answer(page, reader="reader", **lines):
    """A reader's answer to every number of an exported page; `lines` changes some of them, by
    label with an underscore (`l1_2`)."""
    text = page.read_text(encoding="utf-8").split("```\n", 1)[1]
    labels = re.findall(r"^- `(\w+\.\d+)`", text, re.MULTILINE)
    told = {label: {"says": f"plain words for {label}", "refers_to": "nothing", "follows": True,
                    "correction": "", "aloud": ""} for label in labels}
    for key, change in lines.items():
        told[key.removeprefix("l").replace("_", ".")].update(change)
    return {"reader": reader, "language": "English",
            "scenes": {n: "what goes on" for n in re.findall(r"^## Scene (\d+)", text, re.M)},
            "lines": told}


def exported(tmp_path, *tables, writer="writer", language="en"):
    page = tmp_path / "cold-read.md"
    code, env = run("export", *(tables or [LINES]), "--writer", writer, "--language", language,
                    "--out", page)
    return page, code, env


def recorded(page, given):
    file = page.with_name("answer.json")
    file.write_text(json.dumps(given), encoding="utf-8")
    return run("record", page, "--file", file)


def read_cold(tmp_path, *tables):
    page, code, env = exported(tmp_path, *tables)
    assert code == 0, env
    assert recorded(page, answer(page))[0] == 0
    return page


def written(tmp_path, rows, scenes, header="id,speaker,text,meaning"):
    """A line table and its scenes in a folder of their own."""
    folder = tmp_path / "dialogue"
    folder.mkdir(exist_ok=True)
    (folder / "lines.csv").write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    (folder / "scenes.csv").write_text(
        "\n".join(["scene,order,on_screen,known,purpose", *scenes]) + "\n", encoding="utf-8")
    return folder


# ---------------------------------------------------------------- the cold read


def test_the_page_of_the_cold_read_holds_only_what_the_player_meets(tmp_path):
    folder = written(tmp_path, ["b.x.001,anna_id,Second scene.,MEANT-1,,CONTEXT-1,Anna",
                                "a.x.001,bo,First scene.,MEANT-2,,CONTEXT-2,",
                                "a.x.002,player,Pick this.,MEANT-3,,CONTEXT-3,",
                                "a.x.003,bo,The reply.,MEANT-4,a.x.002,CONTEXT-4,"],
                     ["b,2,ONSCREEN-B,KNOWN-1,PURPOSE-1", "a.x,1,ONSCREEN-A,KNOWN-2,PURPOSE-2"],
                     header="id,speaker,text,meaning,after,context,name")
    page, code, env = exported(tmp_path, folder)
    assert code == 0, env
    text = page.read_text(encoding="utf-8")
    for hidden in ("MEANT", "CONTEXT", "KNOWN", "PURPOSE", "b.x", "a.x", "anna_id"):
        assert hidden not in text, hidden
    order = [text.index(w) for w in ("ONSCREEN-A", "bo: First scene.", "player: Pick this.",
                                     "(only when the player picked 1.2) bo: The reply.",
                                     "ONSCREEN-B", "Anna: Second scene.")]
    assert order == sorted(order)
    assert "in this language: en" in text and "open no file" in text
    state = page.with_name("cold-read.json").read_text(encoding="utf-8")
    assert not any(w in state for w in ("MEANT", "CONTEXT", "KNOWN", "PURPOSE"))


def test_a_table_in_a_subfolder_is_read_and_one_with_another_header_is_named(tmp_path):
    scenes = ["a,1,Two people at a gate.,Nothing yet.,Bo asks for the key."]
    folder = written(tmp_path, ["a.1,bo,Have you got the key?,Bo wants the key"], scenes)
    written(folder, ["b.1,al,It is under the stone.,Al says where the key is"],
            [scenes[0].replace("a,1", "b,2", 1)])
    page, code, env = exported(tmp_path, folder)
    assert code == 0 and env["data"]["lines"] == 2, env
    assert "under the stone" in page.read_text(encoding="utf-8")
    other = folder / "dialogue" / "town.csv"
    other.write_text("key,line\nc.1,Nobody checks this.\n", encoding="utf-8")
    code, env = exported(tmp_path, folder)[1:]
    assert code != 0 and "dialogue/dialogue/town.csv" in json.dumps(env)


def test_a_scene_nobody_set_and_a_line_nobody_explained_are_not_exported(tmp_path):
    long = "word " * 40
    folder = written(tmp_path, ["a.1,bo,One.,", "a.2,bo,These are the same words.,"
                                "These are the same words", "b.1,bo,Two.,<the meaning>",
                                "c.1,bo,Three.,fine"],
                     [f"a,,{long},,p", "b,,Bo alone.,nothing,<what happens>"])
    page, code, env = exported(tmp_path, folder)
    text = "\n".join(env["data"]["problems"])
    assert code == 1 and not page.exists()
    for expected in ("a.1: no 'meaning'", "a.2: 'meaning' repeats", "b.1: no 'meaning'",
                     "scene a: no 'known'", "scene a: on_screen is over", "scene b: no 'purpose'",
                     "scene c: no row in scenes.csv"):
        assert expected in text, expected


def test_a_folder_that_does_not_exist_yet_is_left_out_and_a_missing_table_is_not(tmp_path):
    folder = written(tmp_path, ["a.1,bo,One.,first"], ["a,,Bo alone.,nothing,Bo counts"])
    _, code, env = exported(tmp_path, folder, tmp_path / "cinematics")
    assert code == 0 and "does not exist yet" in env["warnings"][0]
    assert exported(tmp_path, folder, tmp_path / "ghost.csv")[1] == 2
    assert exported(tmp_path, tmp_path / "cinematics")[1] == 2


def test_an_answer_counts_only_when_it_is_whole_and_from_somebody_else(tmp_path):
    page, _, _ = exported(tmp_path, writer="game-designer, helper")
    assert run("read", page)[1]["data"]["state"] == "unread"
    half = answer(page)
    del half["lines"]["1.2"], half["scenes"]["1"]
    text = "\n".join(recorded(page, half)[1]["data"]["problems"])
    assert "scene 1: not answered" in text and "line 1.2" in text
    own = recorded(page, answer(page, "Game-Designer"))[1]["data"]["problems"]
    assert "wrote the text" in own[0]
    copy = answer(page, l1_1={"says": "This is the first line of the test scene."})
    assert "repeats the line" in recorded(page, copy)[1]["data"]["problems"][0]
    assert run("read", page)[1]["data"]["state"] == "unread"  # nothing of them was kept
    assert recorded(page, answer(page))[0] == 0
    code, env = run("read", page)
    assert code == 0 and env["data"]["state"] == "clean" and env["data"]["reader"] == "reader"


def test_what_the_reader_did_not_follow_goes_back_by_the_id_of_the_line(tmp_path):
    page, _, _ = exported(tmp_path)
    given = answer(page, l1_1={"refers_to": "Unclear: the scene"}, l1_2={"follows": False},
                   l1_3={"correction": "This line answers the one above."},
                   l2_1={"says": "unclear"})
    given["scenes"]["2"] = "unclear: who is there"
    code, env = recorded(page, given)
    text = "\n".join(env["data"]["open"])
    assert code == 0 and len(env["data"]["open"]) == 5
    for expected in ("scene.first.001: refers_to Unclear", "scene.first.002: does not follow",
                     "scene.first.003: language fault; correct: This line answers",
                     "bark.speaker_b.test_one.01: says unclear", "scene bark.speaker_b: unclear"):
        assert expected in text, expected
    code, env = run("read", page)
    assert code == 1 and env["data"]["state"] == "open"


def test_changed_words_need_a_new_reader_and_the_same_words_do_not(tmp_path):
    folder = written(tmp_path, ["a.1,bo,One.,first"], ["a,,Bo alone.,nothing,Bo counts"])
    page = read_cold(tmp_path, folder)
    exported(tmp_path, folder)
    assert run("read", page)[1]["data"]["state"] == "clean"
    written(tmp_path, ["a.1,bo,Other words.,first"], ["a,,Bo alone.,nothing,Bo counts"])
    assert run("read", page)[1]["data"]["state"] == "stale"
    assert recorded(page, answer(page))[0] == 1
    exported(tmp_path, folder)
    env = run("read", page)[1]
    assert env["data"]["state"] == "unread" and env["data"]["readings"] == 1


def test_a_correction_the_writer_answers_is_left_to_the_judge(tmp_path):
    folder = written(tmp_path, ["a.1,bo,One.,first,the brief asks for this variety"],
                     ["a,,Bo alone.,nothing,Bo counts"], header="id,speaker,text,meaning,keep")
    page, _, _ = exported(tmp_path, folder)
    assert recorded(page, answer(page, l1_1={"correction": "One!"}))[1]["data"]["open"] == []
    run("prepare", folder, "--out", tmp_path / "review.json")
    beside = (tmp_path / "comparison.md").read_text(encoding="utf-8")
    assert "One! (kept: the brief asks for this variety)" in beside


def lines_of(count, speakers=("bo",), scene="a"):
    return [f"{scene}.{n},{speakers[n % len(speakers)]},Line {n} of {scene}.,first"
            for n in range(1, count + 1)]


def test_lines_nobody_would_say_go_back_when_they_are_many_and_are_told_when_few(tmp_path):
    folder = written(tmp_path, lines_of(20), ["a,,Bo alone.,nothing,Bo counts"])
    page, _, _ = exported(tmp_path, folder)
    silent = answer(page)
    for given in silent["lines"].values():
        del given["aloud"]
    assert "no line has 'aloud'" in recorded(page, silent)[1]["data"]["problems"][0]
    few = {f"l1_{n}": {"aloud": f"Said {n}."} for n in (1, 2)}
    same = {"l1_9": {"aloud": "line 9 of a"}}  # its own words: nothing to say in another way
    code, env = recorded(page, answer(page, **few, **same))
    assert code == 0 and env["data"]["open"] == []
    assert env["warnings"] == [f"a.{n}: nobody would say it so; aloud: Said {n}." for n in (1, 2)]
    code, env = run("read", page)
    assert code == 0 and len(env["warnings"]) == 2
    run("prepare", folder, "--out", tmp_path / "review.json")
    assert "| Said 1. |" in (tmp_path / "comparison.md").read_text(encoding="utf-8")
    recorded(page, answer(page, **few, l1_3={"aloud": "Said 3."}))
    code, env = run("read", page)
    assert code == 1 and len(env["data"]["problems"]) == 3 and env["warnings"] == []


def test_a_reason_to_talk_like_a_book_is_left_to_the_judge(tmp_path):
    rows = [f"a.{n},bo,Line {n}.,first,Bo talks like this" for n in (1, 2, 3)]
    folder = written(tmp_path, rows, ["a,,Bo alone.,nothing,Bo counts"],
                     header="id,speaker,text,meaning,keep")
    page, _, _ = exported(tmp_path, folder)
    given = answer(page, **{f"l1_{n}": {"aloud": f"Said {n}."} for n in (1, 2, 3)})
    assert recorded(page, given)[1]["data"]["open"] == []


def test_a_reply_may_wait_for_a_choice_of_an_earlier_scene(tmp_path):
    scenes = ["a,1,Bo.,nothing,Bo asks", "b,2,Bo again.,nothing,Bo remembers"]
    rows = ["a.1,bo,line,One.,first,", "a.2,player,choice,Pick.,second,",
            "b.1,bo,line,Back.,third,a.2", "b.2,bo,line,Two.,fourth,"]
    header = "id,speaker,kind,text,meaning,after"
    page, code, env = exported(tmp_path, written(tmp_path, rows, scenes, header))
    assert code == 0, env
    assert "`2.1` (only when the player picked 1.2) bo: Back." in page.read_text(encoding="utf-8")
    rows[2], rows[3] = "b.1,bo,line,Back.,third,a.1", "b.2,bo,line,Two.,fourth,z.9"
    rows[0] = "a.1,bo,line,One.,first,b.2"
    code, env = exported(tmp_path, written(tmp_path, rows, scenes, header))[1:]
    assert code == 1 and [p.split(",")[0] for p in env["data"]["problems"]] == [
        "a.1: 'after' names b.2", "b.1: 'after' names a.1", "b.2: 'after' names z.9"]


def test_one_scene_is_read_with_the_names_hidden(tmp_path):
    folder = written(tmp_path, [*lines_of(2, ("bo", "di")), *lines_of(6, ("bo", "di", "new"), "b")],
                     ["a,1,Bo and Di.,nothing,They meet", "b,2,Three people.,nothing,They talk"])
    page, _, env = exported(tmp_path, folder)
    text = page.read_text(encoding="utf-8")
    assert env["data"]["names_hidden"] == "b"
    assert "`1.1` di: " in text and "`2.1` [hidden]: " in text
    assert "`2.2` new: " in text  # nobody has heard this one yet
    assert text.count("Add `\"who\"`") == 1
    out = tmp_path / "review.json"
    assert "'who' not answered" in recorded(page, answer(page))[1]["data"]["problems"][0]
    who = {"1": "di", "3": "Bo", "4": "di", "6": "bo"}
    told = {f"l2_{n}": {"who": name} for n, name in who.items()}
    env = recorded(page, answer(page, **told))[1]
    assert env["warnings"] == ["names hidden: 4 of 4 lines given to who says them"]
    assert run("prepare", folder, "--out", out)[1]["data"]["flags"] == {}
    told["l2_1"], told["l2_3"] = {"who": "bo"}, {"who": "di"}
    code, env = recorded(page, answer(page, **told))
    assert code == 0 and env["data"]["open"] == []  # understood all the same
    flags = run("prepare", folder, "--out", out)[1]["data"]["flags"]
    assert "2 of 4 lines" in flags["voice"][0] and "b.1 (taken for bo)" in flags["voice"][0]
    scored(out, score=3)
    assert "voice: score 3 is above the cap 2" in run("verdict", out)[1]["data"]["problems"][0]
    assert "2 of 4 lines" in (tmp_path / "comparison.md").read_text(encoding="utf-8")


def test_no_name_is_hidden_before_two_people_were_heard(tmp_path):
    page, _, env = exported(tmp_path)
    assert env["data"]["names_hidden"] == "" and "hidden" not in page.read_text(encoding="utf-8")


def test_verdict_refuses_without_a_complete_cold_read(tmp_path):
    out = tmp_path / "review.json"
    code, env = run("prepare", LINES, "--out", out)
    assert code == 0 and "no cold read" in " ".join(env["warnings"])
    scored(out, score=4)
    code, env = run("verdict", out)
    assert code == 1 and "no cold read" in env["data"]["problems"][0]
    page, _, _ = exported(tmp_path)
    assert "nobody has read" in run("verdict", out)[1]["data"]["problems"][0]
    recorded(page, answer(page, l1_2={"says": "unclear: this"}))
    code, env = run("verdict", out)
    assert code == 1
    assert env["data"]["problems"] == ["cold read: scene.first.002: says unclear: this"]
    recorded(page, answer(page))
    assert run("verdict", out)[0] == 0


def test_verdict_needs_a_judge_who_compared_the_meaning(tmp_path):
    out, page = tmp_path / "review.json", read_cold(tmp_path)
    run("prepare", LINES, "--out", out)
    beside = (tmp_path / "comparison.md").read_text(encoding="utf-8")
    assert "A speaks first | plain words for 1.1" in beside  # meant beside understood
    scored(out, score=4)
    data = json.loads(out.read_text(encoding="utf-8"))
    for judge, different, said in (
            ("", {}, "sign 'judge'"), ("Reader", {}, "a third one judges"),
            ("writer", {}, "a third one judges"), ("judge", [], "must be an object"),
            ("judge", {"scene.first.001": "B speaks"}, "understood in another way than meant")):
        data["comparison"] = {"judge": judge, "different": different}
        out.write_text(json.dumps(data), encoding="utf-8")
        code, env = run("verdict", out)
        assert code == 1 and said in "\n".join(env["data"]["problems"]), said
    assert page.is_file()


def test_verdict_refuses_a_cold_read_of_other_tables_and_text_changed_since(tmp_path):
    folder = written(tmp_path, ["a.1,bo,One.,first"], ["a,,Bo alone.,nothing,Bo counts"])
    out = tmp_path / "review.json"
    read_cold(tmp_path, LINES)
    run("prepare", folder, "--out", out)
    scored(out, score=4)
    assert "nobody has read" in run("verdict", out)[1]["data"]["problems"][0]
    written(tmp_path, ["a.1,bo,One.,another meaning"], ["a,,Bo alone.,nothing,Bo counts"])
    assert "changed since `prepare`" in run("verdict", out)[1]["data"]["problems"][0]


@pytest.mark.parametrize("dim", ["sense", "language"])
def test_sense_and_language_pass_only_at_three_whatever_the_floor(tmp_path, dim):
    out = tmp_path / "review.json"
    read_cold(tmp_path)
    run("prepare", LINES, "--out", out)
    scored(out, score=4, **{dim: 2})
    code, env = run("verdict", out, "--floor", 0)
    assert code == 1 and f"{dim}: score 2 is under the floor 3" in env["data"]["problems"][0]
    scored(out, score=1, sense=3, language=3)
    assert run("verdict", out, "--floor", 1)[0] == 0
    scored(out, score=4, **{dim: "n/a"})
    assert f"{dim}: always scored" in run("verdict", out)[1]["data"]["problems"][0]


def test_no_measure_reads_the_words_of_one_language():
    """A pattern of English phrases missed other languages and taught writers to hide facts."""
    for script in (SKILL / "scripts").glob("*.py"):
        text = script.read_text(encoding="utf-8")
        assert "EXPOSITION_RE" not in text and "ON_THE_NOSE" not in text


# ---------------------------------------------------------------- measures and scores


def test_bundled_table_prepares_without_flags(tmp_path):
    out = tmp_path / "review.json"
    code, env = run("prepare", LINES, "--out", out)
    assert code == 0, env
    assert env["data"]["flags"] == {}
    review = json.loads(out.read_text(encoding="utf-8"))
    assert set(review["scores"]) == set(DIMENSIONS)


def test_flags_cap_scores(tmp_path):
    table = tmp_path / "lines.csv"
    rows = ["id,speaker,text,kind", *(f"a.{i},first,{'word ' * 30},line" for i in range(5)),
            "bark.first.seen.01,first,One word.,bark", "c.1.a,player,Yes.,choice",
            "c.1.b,player,An answer with many more words than the other one has.,choice"]
    table.write_text("\n".join(rows) + "\n", encoding="utf-8")
    out = tmp_path / "review.json"
    code, env = run("prepare", table, "--out", out)
    assert code == 0
    assert set(env["data"]["flags"]) == {"brevity", "flow", "barks", "choices"}
    scored(out, score=3)
    code, env = run("verdict", out)
    assert code == 1
    assert any("above the cap" in p for p in env["data"]["problems"])


def test_speakers_with_one_sentence_length_are_a_hint_and_never_a_cap(tmp_path):
    table, out = tmp_path / "lines.csv", tmp_path / "review.json"
    table.write_text("id,speaker,text\n" + "".join(
        f"a.{i},{'one' if i % 2 else 'two'},Three words here.\n" for i in range(12)),
        encoding="utf-8")
    code, env = run("prepare", table, "--out", out)
    assert code == 0 and "same sentence length" in " ".join(env["warnings"])
    assert env["data"]["flags"] == {}


def test_verdict_passes_and_reports_gaps(tmp_path):
    out = tmp_path / "review.json"
    read_cold(tmp_path)
    run("prepare", LINES, "--out", out)
    scored(out, score=3, voice=2)
    code, env = run("verdict", out)
    assert code == 0, env
    assert env["data"]["widest_gaps"][0]["dimension"] == "voice"
    assert 0 < env["data"]["percent"] < 100


def test_verdict_rejects_missing_evidence_floor_and_too_many_na(tmp_path):
    out = tmp_path / "review.json"
    read_cold(tmp_path)
    run("prepare", LINES, "--out", out)
    data = json.loads(out.read_text(encoding="utf-8"))
    for i, dim in enumerate(DIMENSIONS):
        data["scores"][dim] = {"score": "n/a" if 1 < i < 6 else 1, "evidence": "",
                               "gap": ""}
    out.write_text(json.dumps(data), encoding="utf-8")
    code, env = run("verdict", out)
    text = "\n".join(env["data"]["problems"])
    assert code == 1
    for expected in ("n/a needs the reason", "no evidence", "must name what is missing",
                     "under the floor", "at most 3"):
        assert expected in text, expected


def test_prepare_keeps_existing_scores(tmp_path):
    out = tmp_path / "review.json"
    run("prepare", LINES, "--out", out)
    scored(out, score=4)
    run("prepare", LINES, "--out", out)
    assert json.loads(out.read_text(encoding="utf-8"))["scores"]["voice"]["score"] == 4


def write_log(path, events):
    path.write_text("\n".join(json.dumps({"run": "r1", **e}) for e in events) + "\n",
                    encoding="utf-8")
    return path


def test_play_passes_on_a_clean_run(tmp_path):
    log = write_log(tmp_path / "run.jsonl", [
        {"t": 0, "event": "run_start"},
        {"t": 5, "event": "objective", "id": "o1", "state": "active", "text": "Open the test door"},
        {"t": 10, "event": "line", "id": "a.1"},
        {"t": 20, "event": "control", "player": False},
        {"t": 45, "event": "control", "player": True},
        {"t": 90, "event": "line", "id": "a.1"},
        {"t": 100, "event": "objective", "id": "o1", "state": "done"},
        {"t": 110, "event": "run_end", "result": "win"}])
    code, env = run("play", log)
    assert code == 0, env
    stats = next(iter(env["data"]["runs"].values()))
    assert stats["longest_no_control_s"] == 25


def test_play_finds_repeats_control_loss_and_missing_objectives(tmp_path):
    log = write_log(tmp_path / "run.jsonl", [
        {"t": 0, "event": "run_start"},
        {"t": 10, "event": "line", "id": "bark.guard.spotted.01"},
        {"t": 20, "event": "line", "id": "bark.guard.spotted.01"},
        {"t": 90, "event": "objective", "id": "o1", "state": "active", "text": ""},
        {"t": 100, "event": "control", "player": False},
        {"t": 300, "event": "control", "player": True},
        {"t": 310, "event": "run_end", "result": "win"}])
    code, env = run("play", log)
    text = "\n".join(env["data"]["problems"])
    assert code == 1
    for expected in ("repeated after", "without player control", "of the run without control",
                     "no active objective", "no text"):
        assert expected in text, expected


def test_play_without_line_events_fails_and_bad_log_is_exit_2(tmp_path):
    log = write_log(tmp_path / "run.jsonl", [{"t": 0, "event": "run_start"},
                                             {"t": 5, "event": "run_end"}])
    assert run("play", log)[0] == 1
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json\n", encoding="utf-8")
    assert run("play", bad)[0] == 2


def test_runs_in_different_folders_are_kept_apart(tmp_path):
    for name in ("run-a", "run-b"):
        (tmp_path / name).mkdir()
        write_log(tmp_path / name / "events.jsonl", [
            {"t": 0, "event": "run_start"},
            {"t": 1, "event": "objective", "id": "o1", "state": "active", "text": "Go"},
            {"t": 10, "event": "line", "id": "bark.guard.alert.01"},
            {"t": 20, "event": "run_end"}])
    code, env = run("play", tmp_path)
    assert code == 0, env
    assert len(env["data"]["runs"]) == 2


def test_caps_come_from_flags_not_from_the_file(tmp_path):
    table = tmp_path / "lines.csv"
    table.write_text("id,speaker,text\nbark.guard.spotted.01,guard,There!\n", encoding="utf-8")
    out = tmp_path / "review.json"
    run("prepare", table, "--out", out)
    scored(out, score=3)
    data = json.loads(out.read_text(encoding="utf-8"))
    data["caps"] = {"barks": "9"}
    out.write_text(json.dumps(data), encoding="utf-8")
    code, env = run("verdict", out)
    assert code == 1
    assert any(p.startswith("barks: score 3 is above the cap 2") for p in env["data"]["problems"])


def test_non_utf8_table_is_exit_2(tmp_path):
    table = tmp_path / "lines.csv"
    table.write_bytes(b"id,speaker,text\na.1,x,\xff\xfe\n")
    assert run("prepare", table, "--out", tmp_path / "r.json")[0] == 2


def test_scores_never_pass_to_changed_text(tmp_path):
    table, out = tmp_path / "lines.csv", tmp_path / "review.json"
    table.write_text(LINES.read_text(encoding="utf-8"), encoding="utf-8")
    run("prepare", table, "--out", out)
    scored(out, score=4)
    with table.open("a", encoding="utf-8") as more:
        more.write("extra.001" + "," * (LINES.read_text(encoding="utf-8")
                                       .splitlines()[0].count(",")) + "\n")
    run("prepare", table, "--out", out)
    assert json.loads(out.read_text(encoding="utf-8"))["scores"]["voice"]["score"] is None


def paced(tmp_path, *pace):
    return run("play", write_log(tmp_path / "run.jsonl", [
        {"t": 0, "event": "run_start"}, *pace,
        {"t": 5, "event": "objective", "id": "o1", "state": "active", "text": "Find the exit"},
        {"t": 10, "event": "line", "id": "a.1"}, {"t": 40, "event": "line", "id": "a.2"},
        {"t": 100, "event": "objective", "id": "o1", "state": "done"},
        {"t": 110, "event": "run_end", "result": "win"}]))


def test_the_reading_pace_of_the_bot_is_stated(tmp_path):
    code, env = paced(tmp_path, {"t": 0, "event": "pace", "wpm": 180})
    assert code == 0 and "180 words per minute" in env["summary"] and not env["warnings"]
    code, env = paced(tmp_path)
    assert code == 0 and "unknown pace" in env["summary"]
    assert "no reading pace" in env["warnings"][0]
    code, env = paced(tmp_path, {"t": 0, "event": "pace", "wpm": 900})
    assert code == 1 and "900 words per minute" in env["data"]["problems"][0]
