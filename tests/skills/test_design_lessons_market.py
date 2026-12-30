"""Tests for skills/design-lessons/scripts/market.py and the market file it reads."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/design-lessons"
DATA = json.loads((SKILL / "assets/market.json").read_text(encoding="utf-8"))


def run(*args):
    done = subprocess.run([sys.executable, str(SKILL / "scripts/market.py"), *map(str, args),
                           "--json"], capture_output=True, text=True, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)


def test_every_game_has_its_figure_and_its_source():
    code, out = run("check")
    assert code == 0, out
    assert {g["outcome"] for g in DATA["games"]} == {"hit", "miss"}


def test_the_principles_name_no_game():
    code, out = run("principles")
    told = json.dumps(out["data"]["principles"]).lower()
    assert code == 0 and len(out["data"]["principles"]) >= 12
    assert not [g["game"] for g in DATA["games"] if g["game"].lower() in told]
    assert all(f["source"]["url"].startswith("https://") for f in out["data"]["facts"])


def test_games_can_be_asked_by_outcome_and_new_part():
    code, out = run("games", "--outcome", "hit", "--new-in", "look")
    assert code == 0 and out["data"]["games"]
    assert all(g["outcome"] == "hit" and "look" in g["new_in"] for g in out["data"]["games"])


@pytest.mark.parametrize("change, problem", [
    ({"source": {"citation": "I remember it"}}, "'source' needs"),
    ({"figures": ""}, "'figures'"),
    ({"new": ["a", "b", "c"]}, "one or two things"),
    ({"new": [], "new_in": []}, "one or two things"),
    ({"new_in": ["marketing"]}, "'new_in'"),
    ({"outcome": "cult"}, "'outcome'"),
    ({"principle": "Do it like Balatro."}, "names the game"),
    ({"known": []}, "'known'")])
def test_an_unsourced_or_unclear_game_is_refused(tmp_path, change, problem):
    data = copy.deepcopy(DATA)
    data["games"][0].update(change)
    path = tmp_path / "market.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("--file", path, "check")
    assert code == 1 and problem in "\n".join(out["data"]["problems"])


def test_a_broken_market_file_is_bad_input(tmp_path):
    path = tmp_path / "market.json"
    path.write_text('{"games": [1], "facts": [], "stores": []}', encoding="utf-8")
    assert run("--file", path, "check")[0] == 2


def test_store_figures_are_read_one_topic_at_a_time():
    code, out = run("stores", "--about", "languages")
    rows = out["data"]["stores"]
    assert code == 0 and rows and {row["about"] for row in rows} == {"languages"}
    assert len(run("stores")[1]["data"]["stores"]) == len(DATA["stores"]) > len(rows)
    assert "stores" not in run("principles")[1]["data"]  # ideas are not born from store figures


@pytest.mark.parametrize("change, problem", [
    ({"source": {"citation": "I read it"}}, "'source' needs"),
    ({"as_of": "last year"}, "'as_of'"),
    ({"about": "genre"}, "'about'"),
    ({"use": ""}, "'text' and 'use'"),
    ({"id": DATA["stores"][1]["id"]}, "an 'id' of its own")])
def test_a_store_figure_without_source_month_or_topic_is_refused(tmp_path, change, problem):
    data = copy.deepcopy(DATA)
    data["stores"][0].update(change)
    path = tmp_path / "market.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("--file", path, "check")
    assert code == 1 and problem in "\n".join(out["data"]["problems"])
