"""The measures, the scores and the play log of the narrative review (test_cold_read.py has the cold
read)."""

import json

from story_reviews import DIMENSIONS, LINES, read_cold, run, scored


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
