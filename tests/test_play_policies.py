"""Players that follow the advice of a game: greedy, wrong on purpose and planned failures."""

from __future__ import annotations

import json
import socket
from typing import ClassVar

import pytest

from forjia.play import route as routes
from play_games import ROUTE, FakeGame, events, play


class FakeStick(FakeGame):
    """The same level, moved by one stick."""

    def run(self) -> None:
        conn = socket.create_connection(self.address)
        reader = conn.makefile("r")
        send = lambda m: conn.sendall((json.dumps(m) + "\n").encode())  # noqa: E731
        send({"hello": self.token, "engine": "fake", "fps": 60, "actions": ["stick"]})
        for line in reader:
            command = json.loads(line)
            if command.get("quit"):
                break
            x, y = (command.get("axes") or {}).get("stick", [0, 0])
            self.x, self.y = self.x + x * command["frames"], self.y + y * command["frames"]
            self.frame += command["frames"]
            send({"tick": command["tick"], "t": self.frame / 60, "state": self.state(),
                  "targets": {}, "events": []})
        conn.close()


def test_random_play_moves_a_game_that_only_has_a_stick(tmp_path):
    route = {**ROUTE, "policy": "random", "steps": [], "timeout_s": 5,
             "controls": {"move": {"axis": "stick"}}}
    assert play(tmp_path, route, FakeStick)["outcome"] == "timeout"


class FakeAdvice(FakeGame):
    """Finished by five taps of `a`; `b` takes one back. Its hooks advise a player what to tap."""

    actions: ClassVar[list[str]] = ["a", "b"]
    advice: ClassVar[dict] = {}

    def step(self, hold: dict) -> None:
        fresh = set(hold) - self.pressed
        self.pressed = set(hold)
        self.lines += ("a" in fresh) - ("b" in fresh)
        self.complete = self.lines >= 5
        self.frame += 1

    def state(self) -> dict:
        return {"level.complete": self.complete, "bot.greedy": "a",
                "bot.fail": "b" if self.lines > -2 else "", **self.advice}


ADVISED = {"level": "l", "start": "s", "controls": {"yes": "a", "no": "b"}, "slips": 0,
           "goal": {"level.complete": True}, "timeout_s": 20}


def _taps(tmp_path) -> list[str]:
    rows = [json.loads(line) for line in next(tmp_path.rglob("events.jsonl")).read_text(
        encoding="utf-8").splitlines()]
    return [row["action"] for row in rows if row["event"] == "action"]


def test_a_greedy_player_presses_what_the_game_advises(tmp_path):
    assert play(tmp_path, {**ADVISED, "policy": "greedy"}, FakeAdvice)["outcome"] == "win"
    assert _taps(tmp_path) == ["a"] * 5


@pytest.mark.parametrize(("extra", "first"), [
    ({"policy": "rote", "opening": [[["b"], 0.1], [[], 0.1]]}, ["b"]),
    ({"policy": "fail-first"}, ["b", "b"])])
def test_an_opening_and_a_planned_failure_come_before_the_greedy_play(tmp_path, extra, first):
    assert play(tmp_path, {**ADVISED, **extra}, FakeAdvice)["outcome"] == "win"
    assert _taps(tmp_path) == first + ["a"] * (5 + len(first))


@pytest.mark.parametrize("advice", [{"bot.greedy": "jump"}, {"bot.greedy": 3},
                                    {"bot.greedy": None}, {"bot.greedy": [["a"]]}])
def test_advice_that_is_missing_or_unknown_is_an_error(tmp_path, advice):
    game = type("Bad", (FakeAdvice,), {"advice": advice})
    result = play(tmp_path, {**ADVISED, "policy": "greedy"}, game)
    assert result["outcome"] == "error" and "bot.greedy" in result["reason"]


class DeathPays(FakeAdvice):
    """Dying by the second `b` gives a refill worth the whole game."""

    def step(self, hold: dict) -> None:
        super().step(hold)
        self.dead = self.lines <= -2
        if self.dead:
            self.lines, self.paid = 4, True

    def state(self) -> dict:
        return {**super().state(), "player.dead": getattr(self, "dead", False),
                "bot.fail": "" if getattr(self, "paid", False) else "b"}


def test_a_planned_death_that_pays_is_played_to_the_end(tmp_path):
    result = play(tmp_path, {**ADVISED, "policy": "fail-first"}, DeathPays)
    assert result["outcome"] == "win", result
    assert _taps(tmp_path) == ["b", "b", "a"]


class FallPays(FakeAdvice):
    """The plan is over after one `b`. The death lands a second later, and then it pays."""

    jumped: int | None = None

    def step(self, hold: dict) -> None:
        super().step(hold)
        if self.jumped is None and self.lines < 0:
            self.jumped = self.frame
        self.complete = self.jumped is not None and self.frame > self.jumped + 90

    def state(self) -> dict:
        fell = 0 if self.jumped is None else self.frame - self.jumped
        return {**super().state(), "player.dead": 60 <= fell <= 90,
                "bot.fail": "b" if self.jumped is None else ""}


def test_a_planned_death_that_lands_later_is_still_the_plan(tmp_path):
    result = play(tmp_path, {**ADVISED, "policy": "fail-first"}, FallPays)
    assert result["deaths"] == 1 and result["outcome"] == "win", result


def test_a_plan_that_never_ends_is_not_measured_as_a_loss(tmp_path):
    game = type("Endless", (FakeAdvice,), {"advice": {"bot.fail": []}})
    result = play(tmp_path, {**ADVISED, "policy": "fail-first", "timeout_s": 2}, game)
    assert result["outcome"] == "error" and "never ended" in result["reason"]


def test_a_run_that_broke_says_so_in_its_log(tmp_path):
    game = type("NoPlan", (FakeAdvice,), {"advice": {"bot.fail": ""}})
    assert events(play(tmp_path, {**ADVISED, "policy": "fail-first"}, game))[-1]["error"] is True
    assert "error" not in events(play(tmp_path / "2", {**ADVISED, "policy": "greedy"},
                                      FakeAdvice))[-1]


def test_a_failure_nobody_planned_is_not_measured_as_one(tmp_path):
    game = type("NoPlan", (FakeAdvice,), {"advice": {"bot.fail": ""}})
    result = play(tmp_path, {**ADVISED, "policy": "fail-first"}, game)
    assert result["outcome"] == "error" and "plans no failure" in result["reason"]


@pytest.mark.parametrize(("controls", "slip"), [({"yes": "a", "no": "b"}, "b"),
                                                ({"yes": "a"}, None)])
def test_a_slip_is_never_the_advised_control(tmp_path, monkeypatch, controls, slip):
    monkeypatch.setattr("random.Random.random", lambda self: 0.0)  # every press is a slip
    route = {**ADVISED, "policy": "greedy", "controls": controls, "slips": 0.5, "timeout_s": 2}
    assert play(tmp_path, route, FakeAdvice)["outcome"] == "timeout"
    assert set(_taps(tmp_path)) == ({slip} if slip else set())


@pytest.mark.parametrize("extra", [{"policy": "rote"}, {"policy": "greedy", "slips": 2},
                                   {"policy": "rote", "opening": [[["c"], 0.1]]},
                                   {"policy": "greedy", "opening": [[["a"], 0.1]]}])
def test_a_route_of_an_advised_player_is_checked(extra):
    assert routes.problems({**ADVISED, "policy": "greedy"}) == []
    assert routes.problems({**ADVISED, **extra})
