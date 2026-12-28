"""`forjia review visual`: captures, scores, caps and who may judge."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forjia.review.visual import RUBRIC


def _image(path: Path, colour, size=(320, 180), band=None):
    Image = pytest.importorskip("PIL.Image")
    image = Image.new("RGB", size, colour)
    if band:
        for x in range(size[0] // 2):
            for y in range(size[1]):
                image.putpixel((x, y), band)
    image.save(path)
    return path


SIGNED = {"author": "game-artist", "reviewer": "game-reviewer"}


def test_visual_review_measures_against_concept_and_keeps_verdicts(tmp_path, forjia):
    pytest.importorskip("PIL.Image")
    shots, concept = tmp_path / "shots", tmp_path / "concept"
    shots.mkdir()
    concept.mkdir()
    _image(concept / "level-01.png", (90, 70, 50), band=(150, 120, 90))
    _image(shots / "level-01-start.png", (255, 255, 255))
    out = tmp_path / "visual"
    code, envelope = forjia("review", "visual", shots, "--concept", concept, "--out", out)
    flags = envelope["data"]["flags"][str(shots / "level-01-start.png")]
    assert code == 1 and any("blown highlights" in f for f in flags)
    assert any("brighter than the concept" in f for f in flags)
    review = out / "review.json"
    code, envelope = forjia("review", "visual-verdict", review)
    problems = envelope["data"]["problems"]
    assert code == 1 and "'author' must name" in problems[0]
    assert "'reviewer' must name" in problems[1] and "no pose verdict" in problems[2]
    document = {**json.loads(review.read_text(encoding="utf-8")), **SIGNED}
    document["captures"][0]["verdicts"] = {
        "pose": {"result": "n/a", "note": "no character in the shot"},
        "proportions": {"result": "n/a", "note": "no character in the shot"},
        "lighting": {"result": "fail", "where": "whole frame", "note": "sky blown out"},
        "style": {"result": "pass"},
        "world": {"result": "pass", "note": "well, cart and washing line in the square"},
        "effects": {"result": "pass", "note": "dust where the hero lands"}}
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 1 and "lighting fails at whole frame" in envelope["data"]["problems"][0]
    document["captures"][0]["verdicts"]["lighting"] = {"result": "pass"}
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 1 and "no reason" in envelope["data"]["problems"][0]
    document["captures"][0]["verdicts"]["lighting"]["note"] = "snow level: white is intended"
    review.write_text(json.dumps(document), encoding="utf-8")
    assert forjia("review", "visual-verdict", review)[0] == 0
    code, envelope = forjia("review", "visual", shots, "--concept", concept, "--out", out)
    assert envelope["data"]["kept_verdicts"] == 1
    assert (out / "sheet-level-01-start.jpg").is_file()
    # A new picture is judged again, with the last round's verdicts at hand but never counted.
    for shade in (250, 245):
        _image(shots / "level-01-start.png", (shade, 255, 255))
        envelope = forjia("review", "visual", shots, "--concept", concept, "--out", out)[1]
        entry = json.loads(review.read_text(encoding="utf-8"))["captures"][0]
        assert not any(entry["verdicts"].values()) and "level-01-start.png" in str(
            envelope["warnings"])
        assert entry["before"]["verdicts"]["world"]["result"] == "pass"
    assert forjia("review", "visual-verdict", review)[0] == 1


def test_a_portrait_capture_keeps_its_height_and_a_sheet_is_never_a_capture(tmp_path, forjia):
    image_module = pytest.importorskip("PIL.Image")
    out = tmp_path / ".forjia/visual/screens"
    out.mkdir(parents=True)
    image_module.new("RGB", (1080, 2400), (90, 70, 50)).save(out / "phone.png")
    image_module.new("RGB", (1920, 1080), (90, 70, 50)).save(out / "wide.png")
    for _ in range(2):  # the second time, the folder holds the sheets of the first
        envelope = forjia("review", "visual", out, "--out", out)[1]
        review = json.loads((out / "review.json").read_text(encoding="utf-8"))
        assert len(review["captures"]) == 2, envelope
    with image_module.open(out / "sheet-phone.jpg") as sheet:
        assert sheet.height >= 960
    with image_module.open(out / "sheet-wide.jpg") as sheet:
        assert sheet.size == (640, 380)


def test_a_visual_review_is_committed_without_paths_of_the_computer(tmp_path, forjia, monkeypatch):
    pytest.importorskip("PIL.Image")
    (tmp_path / "game.yaml").write_text("game: {}\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for folder in ("shots", "concept"):
        (tmp_path / folder).mkdir()
        _image(tmp_path / folder / "view.png", (90, 70, 50), band=(150, 120, 90))
    asked = ("review", "visual", tmp_path / "shots", "--concept", tmp_path / "concept",
             "--target", "low-poly", "--references", tmp_path / "concept")
    forjia(*asked)
    review = tmp_path / ".forjia/visual/review.json"
    text = review.read_text(encoding="utf-8")
    assert str(tmp_path) not in text and "/shots" not in text
    entry = json.loads(text)["captures"][0]
    assert (entry["capture"], entry["concept"], entry["sheet"]) == (
        "shots/view.png", "concept/view.png", ".forjia/visual/sheet-view.jpg")
    # A review of an older version named the capture by its whole path: its verdicts are kept.
    review.write_text(text.replace('"shots/', f'"{(tmp_path / "shots").as_posix()}/').replace(
        '"pose": null', '"pose": {"result": "pass"}'), encoding="utf-8")
    assert forjia(*asked)[1]["data"]["kept_verdicts"] == 1


def test_an_empty_place_or_a_game_without_effects_cannot_pass_in_silence(tmp_path, forjia):
    review = tmp_path / "review.json"

    def verdict(world, effects):
        verdicts = {item: {"result": "pass"} for item in RUBRIC}
        verdicts |= {"world": world, "effects": effects}
        review.write_text(json.dumps({**SIGNED, "captures": [
            {"capture": "lap.png", "verdicts": verdicts}]}), encoding="utf-8")
        return forjia("review", "visual-verdict", review)

    seen = {"result": "pass", "note": "stand, hay bales and a tractor"}
    smoke = {"result": "pass", "note": "tyre smoke while sliding"}
    assert verdict(seen, smoke)[0] == 0
    code, envelope = verdict({"result": "pass"}, {"result": "pass", "note": " "})
    problems = "\n".join(envelope["data"]["problems"])
    assert code == 1 and "world passed without evidence" in problems
    assert "effects passed without evidence" in problems
    empty = {"result": "fail", "where": "both verges", "note": "trees only"}
    code, envelope = verdict(empty, smoke)
    assert code == 1 and "world fails at both verges" in envelope["data"]["problems"][0]
    code, envelope = verdict(seen, {"result": "n/a", "note": "effects task not run yet"})
    assert code == 0 and "no capture shows an effect" in envelope["warnings"][0]


def test_visual_target_scores_need_gaps_and_respect_measured_caps(tmp_path, forjia):
    pytest.importorskip("PIL.Image")
    shots = tmp_path / "shots"
    shots.mkdir()
    _image(shots / "ruins.png", (90, 90, 90), band=(110, 110, 110))
    out = tmp_path / "visual"
    code, envelope = forjia("review", "visual", shots, "--out", out, "--target", "aaa")
    review = out / "review.json"
    document = {**json.loads(review.read_text(encoding="utf-8")), **SIGNED}
    entry = document["captures"][0]
    assert set(entry["target"]["scores"]) == set(document["target"]["dimensions"])
    assert entry["target"]["measured"]["edge_share"] < 0.18
    entry["verdicts"] = {item: {"result": "n/a", "note": "test frame"}
                         for item in RUBRIC}
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 1 and any("no detail score" in p for p in envelope["data"]["problems"])
    scores = {dim: {"score": 1, "evidence": "flat grey frame", "gap": "everything"}
              for dim in document["target"]["dimensions"]}
    scores["detail"] = {"score": 4, "evidence": "claimed dense"}
    scores["sky"] = {"score": 2, "evidence": "plain sky"}
    entry["target"]["scores"] = scores
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    problems = envelope["data"]["problems"]
    assert code == 1 and any("detail scored 4" in p for p in problems)
    assert any("sky score 2 needs the gap" in p for p in problems)
    scores["detail"] = {"score": 1, "evidence": "two flat bands", "gap": "props, debris, wear"}
    scores["sky"]["gap"] = "no clouds"
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 0 and envelope["data"]["target"]["percent"] == 28
    code, envelope = forjia("review", "visual", shots, "--out", out, "--target", "aaa")
    kept = json.loads(review.read_text(encoding="utf-8"))["captures"][0]["target"]["scores"]
    assert kept["detail"]["score"] == 1


def test_every_style_family_is_a_target_with_its_own_caps(tmp_path, forjia):
    pytest.importorskip("PIL.Image")
    shots = tmp_path / "shots"
    shots.mkdir()
    Image = pytest.importorskip("PIL.Image")
    sprite = Image.new("RGB", (64, 64), (200, 60, 60))
    for x in range(64):
        for y in range(64):
            if (x // 4 + y // 4) % 2:
                sprite.putpixel((x, y), (60, 60, 200))
    sprite.save(shots / "smooth.png")
    out = tmp_path / "visual"
    code, envelope = forjia("review", "visual", shots, "--out", out, "--target", "pixel-art")
    review = out / "review.json"
    document = {**json.loads(review.read_text(encoding="utf-8")), **SIGNED}
    entry = document["captures"][0]
    assert set(entry["target"]["scores"]) == {"grid", "palette", "clusters", "readability",
                                              "animation", "depth"}
    assert entry["target"]["measured"]["colours"] == 2
    assert entry["target"]["measured"]["grid_scale"] == 4
    entry["verdicts"] = {item: {"result": "n/a", "note": "test frame"}
                         for item in RUBRIC}
    scores = {dim: {"score": 3, "evidence": "a two-colour checker", "gap": "everything"}
              for dim in document["target"]["dimensions"]}
    entry["target"]["scores"] = scores
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 0, envelope["data"]
    assert envelope["data"]["target"]["percent"] == 75
    code, envelope = forjia("review", "visual", shots, "--out", out, "--target", "noir")
    document = {**json.loads(review.read_text(encoding="utf-8")), **SIGNED}
    entry = document["captures"][0]
    entry["verdicts"] = {item: {"result": "n/a", "note": "test frame"}
                         for item in RUBRIC}
    entry["target"]["scores"] = {dim: {"score": 3, "evidence": "red and blue halves",
                                       "gap": "no grain"}
                                 for dim in document["target"]["dimensions"]}
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    problems = envelope["data"]["problems"]
    assert code == 1 and any("accent scored 3" in p and "over the 0.12" in p
                             for p in problems)


def test_the_persons_references_replace_the_default_caps(tmp_path, forjia):
    pytest.importorskip("PIL.Image")
    shots, refs = tmp_path / "shots", tmp_path / "refs"
    shots.mkdir()
    refs.mkdir()
    _image(shots / "level.png", (40, 40, 40), band=(140, 140, 140))
    _image(refs / "wanted.png", (60, 60, 60), band=(140, 140, 140))
    out = tmp_path / "visual"
    code, envelope = forjia("review", "visual", shots, "--out", out, "--target", "silhouette",
                            "--references", refs)
    review = out / "review.json"
    document = {**json.loads(review.read_text(encoding="utf-8")), **SIGNED}
    assert document["target"]["references"]["images"] == 1
    entry = document["captures"][0]
    assert entry["target"]["measured"]["value_spread"] < 0.59
    entry["verdicts"] = {item: {"result": "n/a", "note": "test frame"}
                         for item in RUBRIC}
    entry["target"]["scores"] = {dim: {"score": 3, "evidence": "two grey halves",
                                       "gap": "no light"}
                                 for dim in document["target"]["dimensions"]}
    review.write_text(json.dumps(document), encoding="utf-8")
    code, envelope = forjia("review", "visual-verdict", review)
    assert code == 0, envelope["data"]
    code, envelope = forjia("review", "visual", shots, "--out", out, "--references", refs)
    assert code == 2


def test_the_author_of_the_art_never_scores_it(tmp_path, forjia):
    pytest.importorskip("PIL.Image")
    shot, out = _image(tmp_path / "a.png", (90, 90, 90)), tmp_path / "visual"
    review = out / "review.json"
    forjia("review", "visual", shot, "--out", out)
    document = json.loads(review.read_text(encoding="utf-8"))
    document["captures"][0]["verdicts"] = {item: {"result": "n/a", "note": "test frame"}
                                           for item in RUBRIC}

    def signed(author, reviewer):
        review.write_text(json.dumps({**document, "author": author, "reviewer": reviewer}),
                          encoding="utf-8")
        return forjia("review", "visual-verdict", review)

    code, envelope = signed("Game-Artist", "game-artist ")
    assert code == 1 and "two different agents" in envelope["data"]["problems"][0]
    assert signed("game-artist", "game-reviewer")[0] == 0
    # Unchanged captures keep their signature; a new one needs the reviewer to sign again.
    forjia("review", "visual", shot, "--out", out)
    assert forjia("review", "visual-verdict", review)[0] == 0
    forjia("review", "visual", shot, _image(tmp_path / "b.png", (80, 90, 90)), "--out", out)
    again = json.loads(review.read_text(encoding="utf-8"))
    assert (again["author"], again["reviewer"]) == ("game-artist", "")
