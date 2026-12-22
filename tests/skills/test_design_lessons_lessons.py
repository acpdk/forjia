"""Tests for skills/design-lessons/scripts/lessons.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import run_script_with_limits

SKILL = Path(__file__).resolve().parents[2] / "skills/design-lessons"
SCRIPT = SKILL / "scripts/lessons.py"
CATALOGUE = SKILL / "assets/lessons.json"
DATA = json.loads(CATALOGUE.read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def run_json(*args):
    code, out = run(*args, "--json")
    return code, json.loads(out)


def write(tmp_path, name, value, encoding="utf-8"):
    path = tmp_path / name
    text = value if isinstance(value, str) else json.dumps(value)
    path.write_text(text, encoding=encoding)
    return path


def check_catalogue(tmp_path, data):
    path = write(tmp_path, "lessons.json", data)
    return run_json("--catalogue", path, "check")


def first(data, kind):
    return next(e for e in data["lessons"] if e["kind"] == kind)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


# --- the shipped catalogue ---------------------------------------------------------------

def test_catalogue_passes_check():
    code, result = run_json("check")
    assert code == 0, result
    data = result["data"]
    assert 40 <= data["lessons"] <= 100
    assert data["patterns"] > 0 and data["anti_patterns"] > 0
    assert all(count > 0 for count in data["areas"].values()), data["areas"]


def test_check_plain_output():
    code, out = run("check")
    assert code == 0
    assert out.startswith("Catalogue passes")


def test_every_entry_has_a_source_and_kind_fields():
    for entry in DATA["lessons"]:
        assert entry["source"]["citation"]
        if entry["kind"] == "anti-pattern":
            assert entry["triggers"] and entry["why_it_fails"] and entry["how_to_avoid"]
        else:
            assert entry["when_to_use"] and entry["how_to_apply"]


# --- find --------------------------------------------------------------------------------

def test_find_by_area():
    code, result = run_json("find", "--area", "monetisation")
    assert code == 0
    found = result["data"]["lessons"]
    assert found and all(e["area"] == "monetisation" for e in found)


def test_find_by_kind_and_genre_includes_any():
    code, result = run_json("find", "--kind", "anti-pattern", "--genre", "puzzle")
    assert code == 0
    found = result["data"]["lessons"]
    assert found
    for entry in found:
        assert entry["kind"] == "anti-pattern"
        assert "puzzle" in entry["genres"] or "any" in entry["genres"]


def test_find_by_text_needs_all_words():
    code, result = run_json("find", "--text", "Portal chamber")
    assert code == 0
    ids = {e["id"] for e in result["data"]["lessons"]}
    assert "safe-room-then-twist" in ids
    code, result = run_json("find", "--text", "portal zzzznotaword")
    assert result["data"]["lessons"] == []


def test_find_verified_only():
    code, result = run_json("find", "--verified-only")
    assert code == 0
    assert all(e["verified"] is True for e in result["data"]["lessons"])
    assert len(result["data"]["lessons"]) < len(DATA["lessons"])


def test_find_plain_output_shows_example_game():
    code, out = run("find", "--area", "onboarding")
    assert code == 0
    assert "Super Mario Bros. (1985)" in out


def test_find_unknown_area_is_bad_input():
    code, _ = run("find", "--area", "vibes")
    assert code == 2


# --- review ------------------------------------------------------------------------------

def owed(tmp_path, **design):
    path = write(tmp_path, "design.json", {"genres": ["puzzle"], **design})
    return run_json("review", path)[1]["data"]["owed"]


def answered(ids, **changes):
    return {**{lid: f"room {n} shows how this game keeps clear of it" for n, lid
               in enumerate(ids)}, **changes}


def review(tmp_path, *args, **design):
    return run_json("review", write(tmp_path, "design.json", {"genres": ["puzzle"], **design}),
                    *args)


def test_every_known_error_of_the_game_needs_an_answer(tmp_path):
    ids = owed(tmp_path)
    by_id = {e["id"]: e for e in DATA["lessons"]}
    assert {by_id[i]["area"] for i in ids} >= {"art", "audio", "animation", "camera", "controls"}
    assert all(by_id[i]["kind"] == "anti-pattern" for i in ids)
    assert "crunch-as-a-plan" not in ids  # an error of the team, not of the game
    code, result = review(tmp_path)
    assert code == 1 and len(result["data"]["problems"]) == len(ids)
    assert "signs:" in problems_of(result) and "way out" in problems_of(result)
    code, result = review(tmp_path, answers=answered(ids))
    assert code == 0, result


def test_a_genre_brings_its_own_errors_and_any_brings_them_all(tmp_path):
    assert "untelegraphed-damage" not in owed(tmp_path)
    assert "untelegraphed-damage" in owed(tmp_path, genres=["puzzle", "action"])
    game_errors = [e["id"] for e in DATA["lessons"]
                   if e["kind"] == "anti-pattern" and e["area"] != "production"]
    assert owed(tmp_path, genres=["any"]) == game_errors


def test_answers_that_say_nothing_are_refused(tmp_path):
    ids = owed(tmp_path)
    one, two = ids[:2]
    move = next(e["how_to_avoid"] for e in DATA["lessons"] if e["id"] == one)
    for changes, said in (({one: "avoided"}, "what this game does"),
                          ({one: move}, "what this game does"),
                          ({one: "the same words for two errors", two:
                            "The same words  for two errors"}, "the same answer as"),
                          ({one: {"accepted": " "}}, "without a reason"),
                          ({"ghost": "an answer to no known error at all"}, "not an id")):
        code, result = review(tmp_path, answers=answered(ids, **changes))
        assert code == 1 and said in problems_of(result), changes


def test_an_error_kept_on_purpose_is_a_warning(tmp_path):
    ids = owed(tmp_path)
    kept = {"saves-that-lose-progress": {"accepted": "one save per night is the tension"}}
    code, result = review(tmp_path, answers=answered(ids, **kept))
    assert code == 0 and any("one save per night" in w for w in result["warnings"])
    assert list(result["data"]["accepted"]) == ["saves-that-lose-progress"]


def test_only_areas_a_game_can_lack_are_left_out(tmp_path):
    ids = owed(tmp_path, not_in_game={"monetisation": "sold once"})
    assert "paid-loot-boxes" not in ids and "paid-loot-boxes" in owed(tmp_path)
    for absent in ({"camera": "none"}, {"monetisation": ""}):
        code, result = review(tmp_path, not_in_game=absent, answers=answered(owed(tmp_path)))
        assert code == 1 and "can be left out" in problems_of(result)


def test_the_core_loop_card_answers_count(tmp_path):
    ids = owed(tmp_path)
    write(tmp_path, "core-loop.json", {"anti_patterns": {ids[0]: "answered in the loop card"}})
    code, result = review(tmp_path, answers=answered(ids[1:]))
    assert code == 0, result


def test_areas_limit_the_review(tmp_path):
    code, result = review(tmp_path, "--areas", "level-design,pacing")
    assert code == 1
    assert result["data"]["owed"] == ["invisible-walls-without-cues", "flat-intensity"]
    assert "crunch-as-a-plan" in review(tmp_path, "--areas", "production")[1]["data"]["owed"]
    assert review(tmp_path, "--areas", "vibes")[0] == 2


@pytest.mark.parametrize("design", [
    "not json {",
    json.dumps({"features": ["loot-box"]}),
    json.dumps({"genres": []}),
    json.dumps({"genres": ["vibes"]}),
    json.dumps({"genres": ["any"], "answers": ["x"]}),
    json.dumps(42),
    "[" * 100000 + "]" * 100000,
    json.dumps({"genres": ["any"], "n": 0}).replace("0", "9" * 5000),
])
def test_review_bad_design_is_exit_2(tmp_path, design):
    code, result = run_json("review", write(tmp_path, "design.json", design))
    assert code == 2
    assert result["ok"] is False


def test_review_missing_file(tmp_path):
    code, _ = run("review", tmp_path / "missing.json")
    assert code == 2


# --- check rules on temporary catalogues -------------------------------------------------

def mutate(change):
    data = copy.deepcopy(DATA)
    change(data)
    return data


CASES = [
    ("duplicate id", lambda d: d["lessons"].append(copy.deepcopy(d["lessons"][0])),
     "duplicate id"),
    ("bad id", lambda d: d["lessons"][0].update(id="Not Kebab"), "kebab-case"),
    ("bad kind", lambda d: d["lessons"][0].update(kind="tip"), "'kind'"),
    ("bad area", lambda d: d["lessons"][0].update(area="vibes"), "'area'"),
    ("missing summary", lambda d: d["lessons"][0].pop("summary"), "'summary'"),
    ("empty title", lambda d: d["lessons"][0].update(title="  "), "'title'"),
    ("missing source", lambda d: d["lessons"][0].pop("source"), "'source'"),
    ("empty citation", lambda d: d["lessons"][0].update(source={"citation": ""}), "'source'"),
    ("http url", lambda d: d["lessons"][0]["source"].update(url="http://x.org"), "https"),
    ("verified string", lambda d: d["lessons"][0].update(verified="yes"), "'verified'"),
    ("year too old", lambda d: d["lessons"][0]["examples"][0].update(year=1899), "year"),
    ("year future", lambda d: d["lessons"][0]["examples"][0].update(year=2099), "year"),
    ("year bool", lambda d: d["lessons"][0]["examples"][0].update(year=True), "year"),
    ("year string", lambda d: d["lessons"][0]["examples"][0].update(year="1985"), "year"),
    ("huge year", lambda d: d["lessons"][0]["examples"][0].update(year=10 ** 30), "year"),
    ("no examples", lambda d: d["lessons"][0].update(examples=[]), "'examples'"),
    ("bad genre", lambda d: d["lessons"][0].update(genres=["mmorpg-ish"]), "genre"),
    ("no genres", lambda d: d["lessons"][0].update(genres=[]), "'genres'"),
    ("anti-pattern without triggers",
     lambda d: first(d, "anti-pattern").pop("triggers"), "'triggers'"),
    ("pattern with triggers",
     lambda d: first(d, "pattern").update(triggers=["x"]), "only anti-patterns"),
    ("pattern without how_to_apply",
     lambda d: first(d, "pattern").pop("how_to_apply"), "'how_to_apply'"),
    ("anti-pattern without why_it_fails",
     lambda d: first(d, "anti-pattern").pop("why_it_fails"), "'why_it_fails'"),
    ("entry not an object", lambda d: d["lessons"].append("oops"), "must be an object"),
    ("empty catalogue", lambda d: d.update(lessons=[]), "no lessons"),
]


@pytest.mark.parametrize("label,change,expected", CASES, ids=[c[0] for c in CASES])
def test_check_rule_fails(tmp_path, label, change, expected):
    code, result = check_catalogue(tmp_path, mutate(change))
    assert code == 1, label
    assert expected in problems_of(result), (label, result["data"]["problems"])


def test_find_refuses_invalid_catalogue(tmp_path):
    data = mutate(lambda d: d["lessons"][0].update(kind="tip"))
    path = write(tmp_path, "lessons.json", data)
    code, _ = run("--catalogue", path, "find")
    assert code == 2


# --- input handling ----------------------------------------------------------------------

def test_catalogue_with_bom(tmp_path):
    path = write(tmp_path, "lessons.json", json.dumps(DATA), encoding="utf-8-sig")
    code, result = run_json("--catalogue", path, "check")
    assert code == 0, result


def test_design_with_bom(tmp_path):
    path = write(tmp_path, "design.json", json.dumps({"genres": ["any"]}), encoding="utf-8-sig")
    code, _ = run_json("review", path)
    assert code == 1


@pytest.mark.parametrize("content", [
    "not json",
    json.dumps([1, 2]),
    json.dumps({"lessons": "nope"}),
    "{" * 100000,
])
def test_bad_catalogue_is_exit_2(tmp_path, content):
    path = write(tmp_path, "lessons.json", content)
    code, result = run_json("--catalogue", path, "check")
    assert code == 2
    assert result["ok"] is False


def test_oversized_catalogue_is_exit_2(tmp_path, capsys):
    path = write(tmp_path, "lessons.json", " " * 2_000 + "{}")
    code, _ = run_script_with_limits(SCRIPT, ["--catalogue", path, "check"], capsys,
                                     MAX_BYTES=1_000)
    assert code == 2


def test_not_utf8_is_exit_2(tmp_path):
    path = tmp_path / "lessons.json"
    path.write_bytes(b'{"lessons": ["\xff\xfe"]}')
    code, _ = run("--catalogue", path, "check")
    assert code == 2


def test_missing_catalogue_is_exit_2(tmp_path):
    code, _ = run("--catalogue", tmp_path / "none.json", "check")
    assert code == 2
