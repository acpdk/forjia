"""The playthrough bot: routes, the brain against a simulated game speaking the bridge
protocol, the completion check, bridge installs, and real Godot and browser runs when those
tools are installed."""

from __future__ import annotations

import itertools
import json
import math
import os
import shutil
import socket
import subprocess
import threading
from pathlib import Path
from typing import ClassVar

import pytest

from forjia.env.tools import locate
from forjia.envelope import BadInput
from forjia.play import route as routes
from forjia.play.brain import Bot
from forjia.play.run import web_command
from forjia.play.session import BridgeError, Session
from forjia.review.visual import RUBRIC

FIXTURE = Path(__file__).parent / "fixtures" / "godot_bot"
ROUTE = {
    "level": "level-01", "start": "res://level.tscn",
    "controls": {"move": ["move_left", "move_right", "move_up", "move_down"],
                 "interact": "interact"},
    "goal": {"level.complete": True}, "timeout_s": 60, "stuck_s": 3, "reach": 12,
    "steps": [{"go": "npc:keeper"}, {"talk": "npc:keeper"}, {"capture": "talked"},
              {"expect": {"quest.keeper": "done"}}, {"go": "exit:door"}],
}


class FakeGame(threading.Thread):
    """A top-down level speaking the bridge protocol: keeper, door, a wall at x = 300."""

    def __init__(self, address: str, rotate: float = 0.0, cheats: bool = False,
                 pit: tuple[float, float] | None = None, token: str | None = None):
        super().__init__(daemon=True)
        host, port, real_token = address.split(":")
        self.address = (host, int(port))
        self.token = token or real_token
        self.rotate = math.radians(rotate)
        self.cheats = cheats
        self.pit = pit
        self.x = self.y = 0.0
        self.lines = 0
        self.talked = self.complete = self.dead = False
        self.frame = 0
        self.pressed: set[str] = set()

    def step(self, hold: dict) -> None:
        if "interact" in hold and "interact" not in self.pressed:
            if self.lines:
                self.lines -= 1
                self.talked = self.lines == 0
            elif math.dist((self.x, self.y), (160, 40)) < 24:
                self.lines = 2
        self.pressed = set(hold)
        if not self.lines and not self.dead:
            dx = hold.get("move_right", 0) - hold.get("move_left", 0)
            dy = hold.get("move_down", 0) - hold.get("move_up", 0)
            c, s = math.cos(self.rotate), math.sin(self.rotate)
            nx = self.x + (dx * c - dy * s) * 2
            ny = self.y + (dx * s + dy * c) * 2
            if nx < 300:
                self.x, self.y = nx, ny
        if self.pit and math.dist((self.x, self.y), self.pit) < 10:
            self.dead = True
        if self.talked and math.dist((self.x, self.y), (160, 160)) < 24:
            self.complete = True
        self.frame += 1

    def run(self) -> None:
        conn = socket.create_connection(self.address)
        reader = conn.makefile("r")
        send = lambda m: conn.sendall((json.dumps(m) + "\n").encode())  # noqa: E731
        send({"hello": self.token, "engine": "fake", "fps": 60, "capture": True,
              "actions": self.actions})
        for line in reader:
            command = json.loads(line)
            if command.get("quit"):
                break
            for _ in range(command["frames"]):
                self.step(command["hold"])
            captured = None
            if command.get("capture"):
                Path(command["capture"]).write_bytes(b"\x89PNG fake")
                captured = command["capture"]
            send({"tick": command["tick"], "t": self.frame / 60, "state": self.state(),
                  "targets": {"npc:keeper": [160, 40], "exit:door": [160, 160],
                              "item:beyond-wall": [400, 0]},
                  "events": [], "captured": captured, **self.extra()})
        conn.close()

    def extra(self) -> dict:
        """More reply fields, for subclasses (the bridge's audio measure, game events)."""
        return {}

    actions: ClassVar[list[str]] = ["move_left", "move_right", "move_up", "move_down",
                                    "interact"]

    def state(self) -> dict:
        return {"player.position": [self.x, self.y], "dialogue.open": self.lines > 0,
                "quest.keeper": "done" if self.talked else "todo",
                "level.complete": self.complete, "player.dead": self.dead,
                "debug.cheats": self.cheats}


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


def play(tmp_path: Path, route: dict, game_class=None, **game) -> dict:
    session = Session(accept_timeout=10, reply_timeout=10)
    (game_class or FakeGame)(session.address(), **game).start()
    try:
        session.accept()
        return Bot(session, {**routes.DEFAULTS, **route}, tmp_path / "run").run()
    finally:
        session.close()


def events(result: dict) -> list[dict]:
    return [json.loads(line) for line in Path(result["events"]).read_text().splitlines()]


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
    import socket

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


def _global_playwright() -> Path | None:
    npm = shutil.which("npm")  # npm.cmd on Windows, which subprocess cannot find by name
    if not npm or not shutil.which("node"):
        return None
    root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True,
                          check=False).stdout.strip()
    found = Path(root) / "playwright"
    return found if root and found.is_dir() else None


WEB_GAME = """<!doctype html><canvas id=c width=320 height=200></canvas><script>
const g = {x: 0, y: 0, keys: new Set(), done: false};
addEventListener('keydown', (e) => g.keys.add(e.key));
addEventListener('keyup', (e) => g.keys.delete(e.key));
function update(dt) {
  g.x += ((g.keys.has('ArrowRight') ? 1 : 0) - (g.keys.has('ArrowLeft') ? 1 : 0)) * 120 * dt;
  g.y += ((g.keys.has('ArrowDown') ? 1 : 0) - (g.keys.has('ArrowUp') ? 1 : 0)) * 120 * dt;
  if (Math.hypot(g.x - 100, g.y - 50) < 12) g.done = true;
}
window.forjia_bot = {state: () => ({'player.position': [g.x, g.y], 'level.complete': g.done}),
  targets: () => ({'exit:door': [100, 50]}), events: () => [],
  step: (n) => { for (let i = 0; i < n; i++) update(1 / 60); }};
</script>"""


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
def test_web_bot_finishes_a_browser_level(tmp_path, forjia):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(WEB_GAME, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"level.complete": True},
        "controls": {"move": ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]},
        "timeout_s": 60, "reach": 8, "steps": [{"go": "exit:door"}]}), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert code == 0, envelope


# A game with its own loop. LAG is how many frames it keeps an input before it uses it.
LOOP_GAME = """<!doctype html><script>
let x = 0, right = false;
const late = Array(LAG).fill(false);
addEventListener('keydown', () => { right = true; });
addEventListener('keyup', () => { right = false; });
requestAnimationFrame(function loop() {
  late.push(right);
  if (late.shift()) x += 1;
  requestAnimationFrame(loop);
});
window.forjia_bot = {state: () => ({x, ok: true}), targets: () => ({}), events: () => []};
</script>"""


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
@pytest.mark.parametrize(("lag", "passes"), [(0, True), (5, False)])
def test_the_web_bot_finds_a_game_that_answers_late(tmp_path, forjia, lag, passes):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(LOOP_GAME.replace("LAG", str(lag)),
                                                 encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"ok": True}, "goal_at": "end",
        "controls": {"right": "ArrowRight"},
        "steps": [{"response": ["ArrowRight", "x"]}]}), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert (code == 0) is passes, envelope


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
def test_a_page_that_breaks_before_its_hooks_says_what_broke(tmp_path, forjia):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(
        "<!doctype html><script type=module>import './gone.js'; window.forjia_bot = {};</script>",
        encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"done": True},
        "controls": {"right": "ArrowRight"}, "timeout_s": 5, "steps": [{"wait": {"done": True}}]}),
        encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    said = json.dumps(envelope)
    assert code == 1 and "the game did not start" in said and "gone.js" in said, envelope


# A game with a fixed step of 1/120 s. DRAW says what the player sees: the last step as it is, or
# the place between the last two.
FIXED_STEP_GAME = """<!doctype html><script>
const g = {x: 0, was: 0, owed: 0, keys: new Set()};
addEventListener('keydown', (e) => g.keys.add(e.key));
addEventListener('keyup', (e) => g.keys.delete(e.key));
function frame(dt) {
  for (g.owed += dt; g.owed >= 1 / 120; g.owed -= 1 / 120) {
    g.was = g.x;
    if (g.keys.has('ArrowRight')) g.x += 7 / 120;
  }
  return [DRAW === 'between' ? g.was + (g.x - g.was) * g.owed * 120 : g.x, 0];
}
window.forjia_bot = {state: () => ({'player.position': [g.x, 0], 'moved': g.x > 5}),
  targets: () => ({}), events: () => [], frame,
  step: (n) => { for (let i = 0; i < n; i++) frame(1 / 60); }};
</script>"""


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
@pytest.mark.parametrize(("draw", "passes"), [("between", True), ("last", False)])
def test_the_web_bot_sees_a_player_that_trembles(tmp_path, forjia, draw, passes):
    # Every lockstep run of a real game looked steady while its player saw the hero shake.
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    page = FIXED_STEP_GAME.replace("DRAW", json.dumps(draw))
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"moved": True}, "goal_at": "end",
        "controls": {"right": "ArrowRight"},
        "steps": [{"smooth": ["ArrowRight", 1.0]}]}), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert (code == 0) is passes, envelope
    if not passes:
        assert "trembles while moving" in envelope["data"]["reason"]


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
def test_the_web_bot_uses_the_browser_of_forjia_chromium(tmp_path, forjia, monkeypatch):
    # `engine run` obeyed the variable and `play run` did not, so a machine with its own Chrome
    # could run a game and not play it.
    used = tmp_path / "used"
    browser = tmp_path / "chrome.sh"
    browser.write_text(f"#!/bin/sh\ntouch '{used}'\nexit 1\n", encoding="utf-8")
    browser.chmod(0o755)
    monkeypatch.setenv("FORJIA_CHROMIUM", str(browser))
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(WEB_GAME, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"level.complete": True},
        "controls": {"move": ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]},
        "steps": [{"go": "exit:door"}]}), encoding="utf-8")
    code, _ = forjia("play", "run", route, "--engine", "web", "--project", project,
                     "--out", tmp_path / "run")
    assert code != 0 and used.exists()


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


def test_a_web_route_without_a_build_says_how_to_make_one(tmp_path, monkeypatch):
    monkeypatch.setattr("forjia.play.run.require_bun", lambda purpose, then: "bun")
    route = {**ROUTE, "start": "index.html?level=1", "fps": 60}
    with pytest.raises(BadInput) as refused:
        web_command(tmp_path, route, "address", False, None, None)
    assert "forjia engine build" in refused.value.summary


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
