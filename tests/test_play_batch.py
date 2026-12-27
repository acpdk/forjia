"""Test rounds stay short: a browser game is played faster than real time, several routes are
played in one go, and every failure comes back at once, grouped by its cause."""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from forjia.envelope import failed, ok
from forjia.play import batch
from forjia.play import route as routes
from forjia.play import run as runner
from test_play import _global_playwright

needs_browser = pytest.mark.skipif(_global_playwright() is None,
                                   reason="node and Playwright not installed")


def _route(folder: Path, name: str, **extra) -> Path:
    path = folder / f"{name}.json"
    path.write_text(json.dumps({
        "level": f"qa.{name}", "start": "index.html", "goal": {"done": True},
        "controls": {"accept": "Enter"}, "steps": [{"press": "Enter"}], **extra}),
        encoding="utf-8")
    return path


@pytest.fixture
def player(monkeypatch):
    """Stands in for the game: `errors` and `fails` say which cases break."""
    class Player:
        errors: dict = {}  # noqa: RUF012
        fails: set = set()  # noqa: RUF012
        played: list = []  # noqa: RUF012

    game = Player()
    game.errors, game.fails, game.played = {}, set(), []

    def play_route(route, engine, project, out, *_):
        case = route["level"].removeprefix("qa.")
        game.played.append((case, route["seed"]))
        good = case not in game.fails and case not in game.errors
        result = {"passed": good, "outcome": "win" if good else "stuck", "seconds": 1.0,
                  "log_errors": game.errors.get(case, [])}
        folder = Path(out)
        folder.mkdir(parents=True)
        (folder / "route.json").write_text(json.dumps(route), encoding="utf-8")
        (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
        return ok("good", result) if good else failed(f"{case} did not work", result)

    monkeypatch.setattr(batch, "play_route", play_route)
    return game


def test_every_failure_comes_back_at_once_grouped_by_its_cause(tmp_path, player):
    paths = [str(_route(tmp_path, name)) for name in ("a", "b", "c", "d", "e")]
    broken = "TypeError: ui.hideBanner is not a function"
    player.errors = {"a": [f"3x {broken}"], "c": [f"1x {broken}"], "d": [f"9x {broken}"]}
    player.fails = {"e"}
    done = batch.play_many(paths, "web", str(tmp_path), str(tmp_path / "runs"))
    assert not done.ok and done.data["played"] == 5 and done.data["failed"] == 4
    assert len(done.data["problems"]) == 2, done.data["problems"]
    assert broken in done.data["problems"][0] and "a, c, d" in done.data["problems"][0]
    assert "e did not work" in done.data["problems"][1]
    assert "--pending" in done.next


def test_the_first_drawing_godot_run_ends_before_the_others_start(tmp_path, player, monkeypatch):
    """Two new games starting together both create the shader cache folder, and one fails."""
    paths = [str(_route(tmp_path, name)) for name in ("a", "b", "c")]
    play, now, together = batch.play_route, [], {}

    def slow(route, *args):
        now.append(route["level"])
        time.sleep(0.1)
        together[route["level"]] = len(now)
        done = play(route, *args)
        now.remove(route["level"])
        return done

    monkeypatch.setattr(batch, "play_route", slow)
    done = batch.play_many(paths, "godot", str(tmp_path), str(tmp_path / "runs"), render=True,
                           jobs=3)
    assert done.ok and done.data["played"] == 3
    assert together["qa.a"] == 1 and max(together["qa.b"], together["qa.c"]) == 2


def test_pending_replays_only_what_has_not_passed_and_keeps_the_history(tmp_path, player):
    paths = [str(_route(tmp_path, name)) for name in ("a", "b", "c")]
    out = tmp_path / "runs"
    player.fails = {"b"}
    batch.play_many(paths, "web", str(tmp_path), str(out))
    player.fails, player.played = set(), []
    _route(tmp_path, "c", goal={"done": True, "score": 1})  # a changed route is not proven
    again = batch.play_many(paths, "web", str(tmp_path), str(out), pending=True)
    assert again.ok and sorted(case for case, _ in player.played) == ["b", "c"]
    assert again.data["kept"] == ["a"] and "1 already proven" in again.summary
    first = json.loads((out / "b" / "result.json").read_text(encoding="utf-8"))
    second = json.loads((out / "b-2" / "result.json").read_text(encoding="utf-8"))
    assert first["passed"] is False and second["passed"] is True
    player.played = []
    assert batch.play_many(paths, "web", str(tmp_path), str(out), pending=True).ok
    assert player.played == []


def test_pending_replays_a_player_whose_play_changed(tmp_path, player):
    first = {"policy": "rote", "steps": [], "opening": [[["Enter"], 0.1]]}
    for extra, plays in ((first, 1), (first, 0), ({**first, "slips": 0.3}, 1),
                         ({**first, "opening": [[["Enter"], 0.5]]}, 1),
                         ({"policy": "greedy", "steps": []}, 1)):
        player.played = []
        path = _route(tmp_path, "fun", **extra)
        batch.play_many([str(path)], "web", str(tmp_path), str(tmp_path / "runs"), pending=True)
        assert len(player.played) == plays, extra


def test_a_name_with_a_number_is_not_the_history_of_another_route(tmp_path, player):
    paths = [str(_route(tmp_path, name)) for name in ("level", "level-2")]
    out = tmp_path / "runs"
    for expected in ({"level", "level-2"}, {"level-3", "level-2-2"}):
        assert batch.play_many(paths, "web", str(tmp_path), str(out)).ok
        assert expected <= {folder.name for folder in out.iterdir()}
    player.played = []
    assert batch.play_many(paths, "web", str(tmp_path), str(out), pending=True).ok
    assert player.played == []


def test_seeds_play_a_random_route_many_times_and_losing_is_a_result(tmp_path, player):
    path = _route(tmp_path, "fun", policy="random", steps=[], seed=10,
                  controls={"move": ["KeyA", "KeyD"]})
    player.fails = {"fun"}
    done = batch.play_many([str(path)], "web", str(tmp_path), str(tmp_path / "runs"), seeds=4)
    assert done.ok, done.data
    assert sorted(seed for _, seed in player.played) == [10, 11, 12, 13]


@pytest.mark.parametrize("extra", [{"policy": "greedy"}, {"policy": "fail-first"},
                                   {"policy": "rote", "opening": [[["KeyA"], 0.1]]},
                                   {"policy": "single", "action": "KeyA"}])
def test_seeds_play_every_player_that_measures_fun(tmp_path, player, extra):
    path = _route(tmp_path, "fun", steps=[], controls={"move": ["KeyA", "KeyD"]}, **extra)
    batch.play_many([str(path)], "web", str(tmp_path), str(tmp_path / "runs"), seeds=3)
    assert sorted(seed for _, seed in player.played) == [1, 2, 3]


def test_a_broken_route_stops_the_batch_before_anything_is_played(tmp_path, player):
    good, bad = _route(tmp_path, "a"), _route(tmp_path, "b", steps=[{"teleport": [0, 0]}])
    with pytest.raises(batch.BadInput) as caught:
        batch.play_many([str(good), str(bad)], "web", str(tmp_path), str(tmp_path / "runs"))
    assert "teleport" in caught.value.data["problems"][0] and player.played == []


def test_only_the_title_to_ending_route_measures_sound_by_default(tmp_path):
    assert routes.load(_route(tmp_path, "x", level="game"))["sound"] is True
    assert routes.load(_route(tmp_path, "y"))["sound"] is False
    assert routes.load(_route(tmp_path, "z", sound=True))["sound"] is True
    assert any("sound must be" in p for p in routes.problems({"sound": "yes"}))


# A game with no step() that must run for a minute; it waits on frames, timers and dates.
SLOW_GAME = """<!doctype html><script>
let frames = 0, timer = false;
const born = Date.now();
setTimeout(() => { timer = true; }, 60000);
(function loop() { frames += 1; requestAnimationFrame(loop); })();
window.forjia_bot = {targets: () => ({}), events: () => [], state: () => ({
  'level.complete': timer && frames > 3000 && Date.now() - born >= 60000})};
</script>"""

# Its door opens when a CSS transition ends, which no clock can hurry.
CSS_GAME = """<!doctype html><style>#door {width: 10px; transition: width 1s}</style>
<div id=door></div><script>
let open = false;
const door = document.getElementById('door');
door.addEventListener('transitionend', () => { open = true; });
addEventListener('keydown', () => { door.style.width = '90px'; });
window.forjia_bot = {targets: () => ({}), events: () => [], state: () => ({
  'level.complete': open})};
</script>"""


def _web(tmp_path: Path, page: str, **extra) -> list:
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = _route(project, "slow", goal={"level.complete": True}, **extra)
    return ["play", "run", route, "--engine", "web", "--project", project,
            "--out", tmp_path / "run"]


@needs_browser
def test_a_minute_of_a_browser_game_is_played_in_seconds(tmp_path, forjia):
    command = _web(tmp_path, SLOW_GAME, timeout_s=90,
                   steps=[{"press": "Enter"}, {"wait": {"level.complete": True}}])
    started = time.monotonic()
    code, envelope = forjia(*command)
    took = time.monotonic() - started
    assert code == 0, envelope
    assert envelope["data"]["seconds"] >= 55 and took < 45, (envelope["data"]["seconds"], took)
    # The sound was not played at the speed of the game, so it does not count as heard.
    assert envelope["data"]["audio_out"] == {"measured": False}


@needs_browser
def test_a_game_that_waits_for_a_css_transition_is_played_again_in_real_time(tmp_path, forjia):
    command = _web(tmp_path, CSS_GAME, timeout_s=6,
                   steps=[{"press": "Enter"}, {"wait": {"level.complete": True}, "timeout_s": 3}])
    code, envelope = forjia(*command)
    assert code == 0, envelope
    assert envelope["data"]["clock"]["pace"] == "real"
    assert "CSS animation" in envelope["data"]["clock"]["why"]


@needs_browser
@pytest.mark.parametrize("change, pace", [({}, "real"), ({"sound": False}, "fast")])
def test_a_game_route_says_which_clock_it_ran_on(tmp_path, forjia, change, pace):
    command = _web(tmp_path, SLOW_GAME, level="game", timeout_s=2, **change,
                   steps=[{"press": "Enter"}, {"wait": {"level.complete": True}, "timeout_s": 1}])
    code, envelope = forjia(*command)
    assert code == 1 and envelope["data"]["clock"]["pace"] == pace, envelope
    assert ("level is 'game'" in envelope["summary"]) is (pace == "real")
    assert ('"sound": false' in envelope["summary"]) is (pace == "real")


def test_a_stuck_run_in_real_time_says_how_late_its_ticks_were():
    session = SimpleNamespace(hello={"lockstep": False, "pace": "real"}, wall_s=12.0)
    route = {"level": "game", "sound": True}
    stuck = {"outcome": "stuck", "clock": runner._clock(session, route, 2.0)}
    assert "each planned second took 6.0 s" in runner._real_time_hint(stuck)
    assert not runner._real_time_hint({**stuck, "outcome": "lose"})
    session.hello = {}  # Godot, Unity and Unreal always play exact frames
    exact = runner._clock(session, route, 2.0)
    assert exact["pace"] == "lockstep"
    assert not runner._real_time_hint({"outcome": "stuck", "clock": exact})
