"""The verdict of each level that `forjia flow status` gives to a program that shows the game."""

import json
import os

import pytest

from flow_games import fake_stages, game
from forjia.flow.checks import LEVELS, RUNS


@pytest.fixture
def folder(tmp_path, monkeypatch):
    fake_stages(monkeypatch, {"played": ["level-02: never run"]})
    return game(tmp_path / "g")


def progression(folder, *ids, **starts):
    path = folder / LEVELS
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"id": i, **({"start": starts[i]} if i in starts else {})} for i in ids]
    path.write_text(json.dumps({"levels": rows}), encoding="utf-8")


def played(folder, name, level, at, **result):
    path = folder / RUNS / name / "result.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"level": level, "policy": "scripted", "outcome": "win",
                                "passed": True, "seconds": 5, **result}), encoding="utf-8")
    os.utime(path, (at, at))


def levels(forjia, folder):
    _, envelope = forjia("flow", "status", "--all", "--root", folder)
    return envelope["data"]["levels"], envelope["warnings"]


def test_each_level_has_the_verdict_of_the_played_stage(forjia, folder):
    progression(folder, "won", "lost", "random", "never", "elsewhere", "errors",
                elsewhere="scenes/a.json")
    lose = {"outcome": "lose", "passed": False, "reason": "died"}
    played(folder, "a", "won", 100)
    played(folder, "b", "won", 200, policy="random", **lose)  # newer, and proves nothing
    played(folder, "c", "lost", 100)
    played(folder, "d", "lost", 200, **lose)
    played(folder, "e", "random", 100, policy="random", **lose)
    played(folder, "f", "elsewhere", 100, start="scenes/b.json")
    played(folder, "g", "errors", 100, log_errors=["boom"])
    rows, _ = levels(forjia, folder)
    assert {r["id"]: r["state"] for r in rows} == {
        "won": "passed", "lost": "failed", "random": "unplayed", "never": "unplayed",
        "elsewhere": "failed", "errors": "failed"}
    by_id = {r["id"]: r for r in rows}
    assert by_id["won"]["result"] == f"{RUNS}/a/result.json" and by_id["won"]["seconds"] == 5
    assert "died" in by_id["lost"]["reason"] and "boom" in by_id["errors"]["reason"]
    assert by_id["never"]["result"] is None


@pytest.mark.parametrize("broken", [f"{RUNS}/a/result.json", LEVELS])
def test_a_file_that_cannot_be_read_hides_only_the_levels(forjia, folder, broken):
    progression(folder, "won")
    played(folder, "a", "won", 100)
    (folder / broken).write_text('{"level": ', encoding="utf-8")
    rows, warnings = levels(forjia, folder)
    assert rows is None and any("levels are not known" in w for w in warnings)


def test_a_game_without_levels_says_none(forjia, folder):
    assert levels(forjia, folder)[0] == []


def test_a_run_that_goes_away_while_it_is_read_keeps_the_stages(forjia, folder):
    progression(folder, "won")
    (folder / RUNS / "a/result.json").mkdir(parents=True)
    rows, warnings = levels(forjia, folder)
    assert rows is None and any("cannot be read" in w for w in warnings)


def test_a_run_of_several_routes_is_found_in_its_batch(forjia, folder):
    progression(folder, "won")
    played(folder, "batch-1/won", "won", 100)
    assert levels(forjia, folder)[0][0]["state"] == "passed"
