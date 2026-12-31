"""The playthrough bot: routes, the brain against a simulated game speaking the bridge
protocol, the completion check, bridge installs, and real Godot runs when it is
installed."""

from __future__ import annotations

import itertools
import json
import math
import os
import shutil
import socket
import subprocess
from pathlib import Path
from typing import ClassVar

import pytest

from forjia.env.tools import locate
from forjia.play import route as routes
from forjia.play.session import BridgeError, Session
from play_games import ROUTE, FakeGame, events, play

FIXTURE = Path(__file__).parent / "fixtures" / "godot_bot"


class FakeMenu(FakeGame):
    """A title menu with no player: Play and Settings; Settings has a volume slider and Back.
    `broken` makes Settings open nothing, the kind of bug a final QA must catch."""

    actions: ClassVar[list[str]] = ["ui_up", "ui_down", "ui_left", "ui_right", "ui_accept",
                                    "ui_cancel"]
    items: ClassVar[dict[str, list[str]]] = {"main_menu": ["play", "settings"],
                                             "settings": ["volume", "back"]}

    def __init__(self, address: str, broken: bool = False, **game):
        super().__init__(address, **game)
        self.broken = broken
        self.screen, self.focus, self.volume = "main_menu", 0, 5

    def step(self, hold: dict) -> None:
        fresh = set(hold) - self.pressed
        self.pressed = set(hold)
        items = self.items.get(self.screen, [])
        if "ui_down" in fresh:
            self.focus = min(self.focus + 1, len(items) - 1)
        elif "ui_up" in fresh:
            self.focus = max(self.focus - 1, 0)
        elif "ui_right" in fresh and items and items[self.focus] == "volume":
            self.volume = min(self.volume + 1, 10)
        elif "ui_cancel" in fresh and self.screen == "settings":
            self.screen, self.focus = "main_menu", 1
        elif "ui_accept" in fresh and items:
            chosen = items[self.focus]
            if chosen == "play":
                self.screen, self.focus = "gameplay", 0
            elif chosen == "settings" and not self.broken:
                self.screen, self.focus = "settings", 0
            elif chosen == "back":
                self.screen, self.focus = "main_menu", 1
        self.frame += 1

    def state(self) -> dict:
        items = self.items.get(self.screen, [])
        return {"ui.screen": self.screen, "ui.focus": items[self.focus] if items else "",
                "settings.volume": self.volume, "debug.cheats": False}


def test_valid_route_has_no_problems():
    assert routes.problems(ROUTE) == []


@pytest.mark.parametrize("change, expected", [
    ({"steps": [{"set": {"level.complete": True}}]}, "not allowed"),
    ({"steps": [{"teleport": [1, 2]}]}, "not allowed"),
    ({"steps": [{"fly": "x"}]}, "unknown operation"),
    ({"goal": None}, "goal is required"),
    ({"steps": [{"press": "jump"}]}, "not one of the route's controls"),
    ({"controls": {"move": ["a", "b"]}, "steps": [{"talk": "npc:x"}]}, "talk needs"),
    ({"steps": [{"hold": [["move_right", "jump"], 1]}]}, "controls of the route"),
    ({"steps": [{"hold": [[], 1]}]}, "controls of the route"),
    ({"policy": "single"}, "single-action route needs"),
    ({"steps": [{"go": "npc:x", "press": "interact"}]}, "exactly one operation"),
])
def test_route_problems(change, expected):
    route = {**ROUTE, **change}
    if change.get("goal", 0) is None:
        route.pop("goal")
    assert any(expected in p for p in routes.problems(route))


def test_validate_command(tmp_path, forjia):
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps(ROUTE), encoding="utf-8")
    bad.write_text(json.dumps({**ROUTE, "steps": [{"cheat": "god"}]}), encoding="utf-8")
    assert forjia("play", "validate", good)[0] == 0
    code, envelope = forjia("play", "validate", good, bad)
    assert code == 1 and envelope["data"]["routes"][str(bad)]


def test_scripted_route_wins_and_logs_the_bot_run_format(tmp_path):
    result = play(tmp_path, ROUTE)
    assert result["outcome"] == "win" and result["passed"], result
    assert result["captures"] and result["captures"][0].endswith("talked.png")
    log = events(result)
    assert log[0]["event"] == "run_start" and "interact" in log[0]["actions_available"]
    assert log[-1] == {**log[-1], "event": "run_end", "result": "win"}
    assert any(e["event"] == "calibrated" for e in log)


class TitleFirst(FakeGame):
    """The same level behind a title screen: nothing walks until `interact` closes it."""

    title = True

    def step(self, hold: dict) -> None:
        if self.title:
            self.title = "interact" not in hold
            hold = {}
        super().step(hold)


def test_a_route_leaves_the_title_before_the_bot_learns_to_walk(tmp_path):
    steps = [{"press": "interact"}, *ROUTE["steps"]]
    result = play(tmp_path, {**ROUTE, "steps": steps}, TitleFirst)
    assert result["outcome"] == "win", result
    kinds = [e["event"] for e in events(result)]
    assert kinds.count("calibrated") == 1 and kinds.index("step") < kinds.index("calibrated")


class TakenCoin(FakeGame):
    """A coin that the player takes from `taken_at` away, before the bot thinks it arrived."""

    def __init__(self, address: str, taken_at: float, **game):
        super().__init__(address, **game)
        self.taken_at, self.coin = taken_at, True

    def targets(self) -> dict:
        self.coin = self.coin and math.dist((self.x, self.y), (100, 100)) > self.taken_at
        return {"item:coin": [100, 100]} if self.coin else {}


@pytest.mark.parametrize("taken_at", [18, 60])
def test_what_goes_away_when_the_player_touches_it_was_reached(tmp_path, taken_at):
    route = {**ROUTE, "steps": [{"go": "item:coin"}, {"capture": "after"}]}
    result = play(tmp_path, route, TakenCoin, taken_at=taken_at)
    was_reached = taken_at < 24  # two reaches of the route
    assert any("after" in Path(c).name for c in result["captures"]) is was_reached, result
    assert ("not in forjia_targets()" in result["reason"]) is not was_reached


def test_rotated_controls_are_learned_by_calibration(tmp_path):
    result = play(tmp_path, ROUTE, rotate=90)
    assert result["outcome"] == "win", result


def test_hold_presses_several_controls_at_once(tmp_path):
    route = {**ROUTE, "goal": {"player.position": [60.0, 60.0]},
             "steps": [{"hold": [["move_right", "move_down"], 0.5]}]}
    assert play(tmp_path, route)["outcome"] == "win"


def test_a_sequence_never_lets_go_of_a_control_it_keeps(tmp_path):
    parts = [[["move_right"], 0.3], [["move_right", "move_down"], 0.3], [[], 0.1],
             [["move_down"], 0.2]]
    holds = []

    class Watched(FakeGame):
        def step(self, hold: dict) -> None:
            holds.append(tuple(sorted(hold)))
            super().step(hold)

    route = {**ROUTE, "controls": {"right": "move_right", "down": "move_down"},
             "goal": {"player.position": [72.0, 60.0]}, "goal_at": "end",
             "steps": [{"sequence": parts}]}
    result = play(tmp_path, route, Watched)
    assert result["outcome"] == "win", result
    assert [(held, len(list(run))) for held, run in itertools.groupby(holds)][1:5] == [
        (("move_right",), 18), (("move_down", "move_right"), 18), ((), 6), (("move_down",), 12)]


@pytest.mark.parametrize("parts", [[], [["move_right", 1, 2]], [[["jump"], 1]], [[[], 0]], "x"])
def test_a_sequence_is_a_list_of_known_controls_and_seconds(parts):
    assert any("sequence takes" in p
               for p in routes.problems({**ROUTE, "steps": [{"sequence": parts}]}))


def test_a_smooth_step_needs_the_frame_hook(tmp_path):
    result = play(tmp_path, {**ROUTE, "steps": [{"smooth": ["move_right", 0.5]}]})
    assert result["outcome"] == "stuck" and "no frame(dt) hook" in result["reason"]


class SlowGame(FakeGame):
    """The player's step comes `lag` frames after the control; `clock` changes by itself."""

    def __init__(self, address: str, lag: int = 0, **game):
        super().__init__(address, **game)
        self.queue = [{}] * lag

    def step(self, hold: dict) -> None:
        self.queue.append(hold)
        super().step(self.queue.pop(0))

    def state(self) -> dict:
        return {**super().state(), "clock": self.frame}


def response(tmp_path, arg, lag=0):
    route = {**ROUTE, "goal": {"dialogue.open": False}, "goal_at": "end",
             "steps": [{"response": arg}]}
    return play(tmp_path, route, SlowGame, lag=lag)


@pytest.mark.parametrize(("lag", "limit", "frames"), [(0, 1, 1), (2, 3, 3), (3, 3, None),
                                                      (3, 4, 4)])
def test_the_bot_counts_the_frames_a_control_takes_to_answer(tmp_path, lag, limit, frames):
    result = response(tmp_path, ["move_right", "player.position", limit], lag)
    assert result["passed"] is (frames is not None), result
    assert result["responses"] == [{"control": ["move_right"], "key": "player.position",
                                    "frames": frames, "limit": limit}]
    if frames is None:
        assert "did not change within 3 frames" in result["reason"]


@pytest.mark.parametrize(("key", "said"), [("clock", "changes with nothing pressed"),
                                           ("gone", "has no key 'gone'")])
def test_a_key_that_proves_no_control_measures_no_response(tmp_path, key, said):
    result = response(tmp_path, ["move_right", key])
    assert result["outcome"] == "stuck" and said in result["reason"]
    assert result["responses"] == []


@pytest.mark.parametrize("arg", ["move_right", ["move_right"], ["fly", "player.position"],
                                 ["move_right", ""], ["move_right", "clock", 0],
                                 ["move_right", "clock", 1.5], ["move_right", "clock", 61],
                                 ["move_right", "clock", True], [[], "clock"]])
def test_a_response_names_a_control_a_key_and_whole_frames(arg):
    assert any("response takes" in p
               for p in routes.problems({**ROUTE, "steps": [{"response": arg}]}))


def test_a_wall_makes_the_bot_stuck_with_the_failed_step(tmp_path):
    result = play(tmp_path, {**ROUTE, "steps": [{"go": "item:beyond-wall"}]})
    assert result["outcome"] == "stuck" and not result["passed"]
    assert result["failed_step"] == {"index": 1, "op": "go", "arg": "item:beyond-wall"}
    assert any(e["event"] == "stuck" for e in events(result))
    assert events(result)[-1]["result"] == "quit"


def test_explore_finishes_and_skips_unreachable_targets(tmp_path):
    route = {**ROUTE, "policy": "explore", "steps": []}
    result = play(tmp_path, route)
    assert result["outcome"] == "win", result


def test_explore_reports_unreachable_when_the_goal_needs_them(tmp_path):
    route = {**ROUTE, "policy": "explore", "steps": [], "goal": {"never": True},
             "timeout_s": 120}
    result = play(tmp_path, route)
    assert result["outcome"] == "stuck" and "item:beyond-wall" in result["unreachable"]


MENU_ROUTE = {
    "level": "qa.item.main_menu.settings", "start": "res://main.tscn", "goal_at": "end",
    "controls": {"down": "ui_down", "right": "ui_right", "accept": "ui_accept",
                 "back": "ui_cancel"},
    "goal": {"ui.screen": "main_menu", "settings.volume": 6}, "timeout_s": 10,
    "steps": [{"expect": {"ui.screen": "main_menu", "ui.focus": "play"}},
              {"press": "ui_down"}, {"expect": {"ui.focus": "settings"}},
              {"press": "ui_accept"}, {"expect": {"ui.screen": "settings", "ui.focus": "volume"}},
              {"press": "ui_right"}, {"expect": {"settings.volume": 6}},
              {"press": "ui_cancel"}, {"expect": {"ui.screen": "main_menu"}}],
}


def test_a_menu_route_needs_no_move_controls_and_no_player():
    assert routes.problems(MENU_ROUTE) == []
    walking = {**MENU_ROUTE, "steps": [{"go": "npc:x"}]}
    assert any("controls.move is missing" in p for p in routes.problems(walking))
    assert any("goal_at" in p for p in routes.problems({**MENU_ROUTE, "goal_at": "soon"}))


def test_a_menu_route_presses_every_button_and_catches_a_dead_one(tmp_path):
    result = play(tmp_path / "ok", MENU_ROUTE, game_class=FakeMenu)
    assert result["outcome"] == "win" and result["passed"], result
    assert not any(e["event"] == "calibrated" for e in events(result))
    broken = play(tmp_path / "broken", MENU_ROUTE, game_class=FakeMenu, broken=True)
    assert broken["outcome"] == "stuck" and not broken["passed"]
    assert broken["failed_step"] == {"index": 5, "op": "expect",
                                     "arg": {"ui.screen": "settings", "ui.focus": "volume"}}


def test_goal_at_end_never_wins_before_the_steps_ran(tmp_path):
    # The goal (main menu, volume 5) already holds at the start: with goal_at "any" the run
    # would win on the first tick without pressing anything.
    early = {**MENU_ROUTE, "goal": {"ui.screen": "main_menu"}}
    assert play(tmp_path / "any", {**early, "goal_at": "any"}, game_class=FakeMenu)[
        "seconds"] < 0.2
    result = play(tmp_path / "end", early, game_class=FakeMenu, broken=True)
    assert result["outcome"] == "stuck", "a broken button must fail even if the goal holds"


def test_cheats_never_pass(tmp_path):
    result = play(tmp_path, ROUTE, cheats=True)
    assert result["outcome"] == "win" and result["cheats"] and not result["passed"]


def test_death_loses_and_timeout_times_out(tmp_path):
    result = play(tmp_path / "a", ROUTE, pit=(80, 20))
    assert result["outcome"] == "lose" and result["deaths"] == 1
    result = play(tmp_path / "b", {**ROUTE, "timeout_s": 2})
    assert result["outcome"] == "timeout"


def test_a_wrong_token_is_refused():
    session = Session(accept_timeout=10, reply_timeout=10)
    FakeGame(session.address(), token="intruder").start()
    with pytest.raises(BridgeError, match="token"):
        session.accept()
    session.close()


def result_file(folder: Path, **fields) -> Path:
    folder.mkdir(parents=True)
    value = {"level": "level-01", "start": "res://l1.tscn", "policy": "scripted",
             "outcome": "win", "passed": True, "cheats": False, "log_errors": [],
             "seconds": 30, **fields}
    (folder / "result.json").write_text(json.dumps(value), encoding="utf-8")
    return folder


def test_check_needs_every_level_from_its_start(tmp_path, forjia):
    runs = tmp_path / "runs"
    result_file(runs / "a")
    result_file(runs / "b", level="level-02", start="res://boss_test.tscn")
    result_file(runs / "c", level="level-03", outcome="stuck", passed=False,
                reason="no closer to npc:keeper", failed_step={"index": 2, "op": "go"})
    result_file(runs / "d", level="level-04", policy="random")
    progression = tmp_path / "progression.json"
    progression.write_text(json.dumps({"levels": [
        {"id": "level-01", "start": "res://l1.tscn"}, {"id": "level-02", "start": "res://l2.tscn"},
        {"id": "level-03"}, {"id": "level-04"}, {"id": "level-05"}]}), encoding="utf-8")
    code, envelope = forjia("play", "check", runs, "--levels", progression)
    rows = {r["level"]: r for r in envelope["data"]["levels"]}
    assert code == 1 and rows["level-01"]["passed"]
    assert "level's start" in rows["level-02"]["reason"]
    assert "step 2 (go)" in rows["level-03"]["reason"]
    assert rows["level-04"]["reason"] == "no scripted or explore run"
    assert rows["level-05"]["reason"] == "never run"
    code, envelope = forjia("play", "check", runs, "--levels", progression, "--first", "1")
    assert code == 0 and envelope["warnings"] == []
    code, envelope = forjia("play", "check", runs, "--levels", progression, "--first", "1",
                            "--full-game")
    assert code == 1 and envelope["data"]["levels"][-1]["level"] == "game"


def test_check_refuses_cheats_and_engine_errors(tmp_path, forjia):
    result_file(tmp_path / "a", cheats=True, passed=False)
    result_file(tmp_path / "b", level="level-02", log_errors=["1x ERROR: boom"])
    code, envelope = forjia("play", "check", tmp_path)
    reasons = [r["reason"] for r in envelope["data"]["levels"]]
    assert code == 1 and "cheats" in reasons[0] and "boom" in reasons[1]


def test_bridge_install_never_overwrites(tmp_path, forjia):
    project = tmp_path / "unreal"
    (project / "Source" / "Lantern").mkdir(parents=True)
    (project / "Source" / "Lantern" / "Lantern.Build.cs").write_text("//", encoding="utf-8")
    code, envelope = forjia("play", "bridge", "--engine", "unreal", "--project", project,
                            "--dry-run")
    assert code == 0 and len(envelope["data"]["written"]) == 2
    assert not (project / "Source" / "Lantern" / "ForjiaBot").exists()
    forjia("play", "bridge", "--engine", "unreal", "--project", project)
    header = project / "Source" / "Lantern" / "ForjiaBot" / "ForjiaBotBridge.h"
    header.write_text("// mine", encoding="utf-8")
    code, envelope = forjia("play", "bridge", "--engine", "unreal", "--project", project)
    assert len(envelope["data"]["kept"]) == 2 and header.read_text() == "// mine"
    assert forjia("play", "bridge", "--engine", "unity", "--project", tmp_path / "u",)[0] == 2


def test_run_dry_run_hides_the_token_and_launches_nothing(tmp_path, forjia):
    route = tmp_path / "route.json"
    route.write_text(json.dumps({**ROUTE, "start": "Level01"}), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "unity", "--project", tmp_path,
                            "--build", tmp_path / "Game.x86_64", "--out", tmp_path / "o",
                            "--dry-run")
    assert code == 0 and "-forjiaBot" in envelope["data"]["command"]
    assert any(a.endswith(":<token>") for a in envelope["data"]["command"])
    assert not (tmp_path / "o").exists()


def test_run_dry_run_opens_no_socket(tmp_path, forjia, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a dry run opened a socket")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    route = tmp_path / "route.json"
    route.write_text(json.dumps({**ROUTE, "start": "Level01"}), encoding="utf-8")
    for engine in ("unity", "unreal"):
        code, envelope = forjia("play", "run", route, "--engine", engine, "--project", tmp_path,
                                "--build", tmp_path / "Game.x86_64", "--dry-run")
        assert code == 0, envelope


def test_unity_and_unreal_need_a_build(tmp_path, forjia):
    route = tmp_path / "route.json"
    route.write_text(json.dumps(ROUTE), encoding="utf-8")
    for engine in ("unity", "unreal"):
        code, _ = forjia("play", "run", route, "--engine", engine, "--project", tmp_path,
                         "--dry-run")
        assert code == 2


@pytest.mark.skipif(locate("godot") is None, reason="Godot not found (set FORJIA_GODOT)")
def test_godot_bot_finishes_the_fixture_level(tmp_path, forjia):
    project = tmp_path / "game"
    shutil.copytree(FIXTURE, project)
    code, envelope = forjia("play", "run", project / "route.json", "--engine", "godot",
                            "--project", project, "--out", tmp_path / "run")
    assert code == 0, envelope
    assert envelope["data"]["outcome"] == "win" and envelope["data"]["log_errors"] == []
    wall = project / "wall.json"
    route = json.loads((project / "route.json").read_text(encoding="utf-8"))
    wall.write_text(json.dumps({**route, "steps": [{"go": "item:beyond-wall"}]}),
                    encoding="utf-8")
    code, envelope = forjia("play", "run", wall, "--engine", "godot", "--project", project,
                            "--out", tmp_path / "wall")
    assert code == 1 and envelope["data"]["outcome"] == "stuck"
    code, envelope = forjia("play", "check", tmp_path / "run")
    assert code == 0, envelope
    answer = project / "answer.json"
    answer.write_text(json.dumps({**route, "goal": {"level.complete": False}, "goal_at": "end",
                                  "steps": [{"response": ["move_right", "player.position"]}]}),
                      encoding="utf-8")
    code, envelope = forjia("play", "run", answer, "--engine", "godot", "--project", project,
                            "--out", tmp_path / "answer")
    assert code == 0, envelope


def test_the_log_says_what_each_character_does(tmp_path):
    class Town(FakeGame):
        def state(self) -> dict:
            return {**super().state(), "npc.old.man.state": "sits", "npc.old.man.at": [1, 2],
                    "npc.old.man.to": None, "npc.old.man.secret": 7, "npc.state": "not a character"}
    said = [e for e in events(play(tmp_path, ROUTE, Town)) if e["event"] == "npc"]
    assert said and {e["id"] for e in said} == {"old.man"}
    assert said[0]["state"] == "sits" and said[0]["at"] == [1, 2]
    assert not {"to", "secret"} & set(said[0])


def test_only_the_newest_run_of_a_level_counts(tmp_path, forjia):
    # A pass from before the level broke used to keep the game "finishable".
    old = result_file(tmp_path / "z-old") / "result.json"
    new = result_file(tmp_path / "a-new", outcome="stuck", passed=False,
                      reason="no closer to exit:door") / "result.json"
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    code, envelope = forjia("play", "check", tmp_path)
    assert code == 1 and "no closer to exit:door" in envelope["data"]["levels"][0]["reason"]
    os.utime(new, (500, 500))
    assert forjia("play", "check", tmp_path)[0] == 0
