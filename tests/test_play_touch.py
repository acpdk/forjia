"""The bot on a phone: the screen of the game's profile and real touches on named targets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar

import pytest

from forjia.envelope import BadInput
from forjia.play import route as routes
from forjia.play.screen import screen_of
from test_play import ROUTE, FakeGame, _global_playwright, events, play

needs_browser = pytest.mark.skipif(_global_playwright() is None,
                                   reason="node and Playwright not installed")
PHONE = {"device": "mobile", "orientation": "portrait", "resolutions": ["1080x2400", "1536x2048"]}
PC = {"device": "pc", "resolutions": ["1920x1080", "1280x720"]}


def _game(folder: Path, *profiles: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "game.yaml").write_text(
        json.dumps({"game": {"platform": {"profiles": list(profiles)}}}), encoding="utf-8")
    return folder


@pytest.mark.parametrize("profiles, route, expected", [
    ([], {}, ("pc", [1280, 720], 1, False)),
    ([PC, PHONE], {}, ("pc", [1920, 1080], 1, False)),
    ([PC, PHONE], {"profile": "mobile"}, ("mobile", [360, 800], 3, True)),
    ([PHONE], {}, ("mobile", [360, 800], 3, True)),
    ([PHONE], {"resolution": "1536x2048"}, ("mobile", [768, 1024], 2, True)),
    ([PHONE], {"resolution": "2532x1170"}, ("mobile", [779, 360], 3.25, True)),
    # What the bars of the phone's browser leave: the phone's own scale, not a tablet's.
    ([PHONE], {"resolution": "1080x1580"}, ("mobile", [360, 527], 3, True)),
    ([{**PHONE, "resolutions": ["2400x1080"]}], {"resolution": "2400x900"},
     ("mobile", [800, 300], 3, True)),
    ([{**PHONE, "resolutions": [], "orientation": "landscape"}], {},
     ("mobile", [800, 360], 3, True)),
    ([PC], {"resolution": "2560x1080"}, ("pc", [2560, 1080], 1, False)),
])
def test_a_browser_game_opens_on_the_screen_of_its_profile(tmp_path, profiles, route, expected):
    root = _game(tmp_path, *profiles) if profiles else tmp_path
    screen = screen_of(route, root)
    assert (screen["profile"], screen["viewport"], screen["scale"], screen["touch"]) == expected


def test_a_profile_the_game_does_not_declare_is_refused(tmp_path):
    with pytest.raises(BadInput, match="declares only pc"):
        screen_of({"profile": "mobile"}, _game(tmp_path, PC))
    with pytest.raises(BadInput, match="is not valid"):
        screen_of({}, _game(tmp_path / "bad", {"device": "watch", "resolutions": []}))


TOUCH_ROUTE = {
    "level": "level-01", "start": "index.html", "goal": {"placed": True}, "goal_at": "end",
    "controls": {"play": "touch:play", "handle": "touch:handle", "slot": "touch:slot"},
    "timeout_s": 20,
    "steps": [{"expect": {"ui.screen": "title"}}, {"press": "touch:play"},
              {"expect": {"ui.screen": "gameplay", "placed": False}},
              {"sequence": [[["touch:handle"], 0.1], [["touch:slot"], 0.2]]},
              {"expect": {"placed": True}}]}


@pytest.mark.parametrize("change, expected", [
    ({"profile": "watch"}, "profile must be one of"),
    ({"resolution": "tall"}, "resolution must be WIDTHxHEIGHT"),
    ({"controls": {"tap": "touch:"}}, "must be touch:<target id>"),
    ({"controls": {"move": {"axis": "touch:stick"}}}, "axis cannot be a touch control"),
    ({"steps": [{"press": "touch:other"}]}, "not one of the route's controls"),
    ({"steps": [{"sequence": [[["touch:handle", "touch:slot"], 1]]}]}, "one finger"),
    ({"steps": [{"hold": [["touch:handle", "touch:slot"], 1]}]}, "one finger"),
    ({"controls": {"home": "phone:home"}}, "the phone has phone:back"),
])
def test_touch_route_problems(change, expected):
    assert routes.problems(TOUCH_ROUTE) == []
    assert any(expected in p for p in routes.problems({**TOUCH_ROUTE, **change}))


@pytest.mark.parametrize("change", [{"profile": "mobile"}, {"resolution": "1080x2400"},
                                    {"controls": {"tap": "touch:x"}}])
def test_only_a_browser_game_takes_a_screen_or_a_touch(tmp_path, forjia, change):
    route = tmp_path / "route.json"
    route.write_text(json.dumps({**ROUTE, "steps": [{"wait": {"a": 1}}], **change}),
                     encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "unity", "--project", tmp_path,
                            "--build", tmp_path / "Game", "--dry-run")
    assert code == 2 and "Only browser games take" in envelope["summary"]


class TouchOnly(FakeGame):
    """A touch game with no player to walk; the handle is on the screen, the slot is not."""

    seen: ClassVar[list[str]] = []

    def step(self, hold: dict) -> None:
        self.seen.append(next(iter(hold), ""))
        self.missed = "touch:slot" in hold
        self.complete = self.complete or self.seen.count("touch:handle") > 60
        self.frame += 1

    def extra(self) -> dict:
        return {"untouched": {"control": "touch:slot", "why": "it is not on the screen"}} \
            if self.missed else {}


@pytest.mark.parametrize("policy", [{"policy": "random"},
                                    {"policy": "single", "action": "touch:handle"}])
def test_random_and_single_play_a_game_that_is_only_touched(tmp_path, policy):
    TouchOnly.seen = []
    route = {**TOUCH_ROUTE, "goal": {"level.complete": True}, "goal_at": "any",
             "controls": {"handle": "touch:handle", "slot": "touch:slot"}, "steps": [], **policy}
    assert routes.problems(route) == []
    result = play(tmp_path, route, TouchOnly)
    assert result["outcome"] == "win", result
    assert "" in TouchOnly.seen, "the finger never lifted"
    assert result["untouched"] == (["touch:slot"] if policy["policy"] == "random" else [])


def test_a_scripted_touch_with_no_place_fails_at_its_step(tmp_path):
    route = {**TOUCH_ROUTE, "steps": [{"press": "touch:handle"}, {"press": "touch:slot"}]}
    result = play(tmp_path, route, TouchOnly)
    assert result["outcome"] == "stuck" and result["failed_step"]["index"] == 2
    assert "cannot press 'touch:slot': it is not on the screen" in result["reason"]
    assert any(e["event"] == "stuck" for e in events(result))


# A title with an HTML button over a canvas with a handle and a slot. The handle moves only when
# trusted pointer moves carry it, and counts them; LOOP is the game's step hook or its own loop.
TOUCH_GAME = """<!doctype html><meta name=viewport content="width=device-width">
<style>body {margin: 0} canvas {touch-action: none; display: block}
#play {position: fixed; left: 100px; top: 600px; width: 120px; height: 60px}</style>
<canvas id=c></canvas><button id=play data-forjia=play>Play</button><script>
const canvas = document.getElementById('c');
canvas.width = innerWidth; canvas.height = innerHeight;
const g = {screen: 'title', handle: [80, 200], slot: [280, 500], carried: false, moves: 0,
  frames: 0, movedFrames: new Set(), placed: false, kind: '', trusted: true};
const near = (a, x, y) => Math.hypot(a[0] - x, a[1] - y) < 24;
document.getElementById('play').addEventListener('click', (e) => {
  g.trusted &&= e.isTrusted; g.screen = 'gameplay'; e.target.style.display = 'none'; });
canvas.addEventListener('pointerdown', (e) => {
  g.kind = e.pointerType; g.trusted &&= e.isTrusted;
  g.carried = near(g.handle, e.clientX, e.clientY); });
canvas.addEventListener('pointermove', (e) => { if (g.carried) {
  g.handle = [e.clientX, e.clientY]; g.moves += 1; g.movedFrames.add(g.frames); } });
canvas.addEventListener('pointerup', (e) => {
  g.placed = g.carried && near(g.slot, e.clientX, e.clientY); g.carried = false; });
window.forjia_bot = {targets: () => ({}), events: () => [],
  touch: (id) => (g.screen === 'gameplay' ? g[id] ?? null : null),
  state: () => ({'ui.screen': g.screen, placed: g.placed && g.moves > 5 && g.movedFrames.size > 3,
    'touch.kind': g.kind, 'touch.trusted': g.trusted, 'screen.width': innerWidth,
    'screen.height': innerHeight, 'screen.scale': devicePixelRatio,
    'screen.coarse': matchMedia('(pointer: coarse)').matches})};
LOOP
</script>"""
LOOPS = {"lockstep": "forjia_bot.step = (n) => { g.frames += n; };",
         "clock": "(function loop() { g.frames += 1; requestAnimationFrame(loop); })();"}


def _run(tmp_path: Path, forjia, loop: str, profile: dict, **change) -> dict:
    return played(tmp_path, forjia, TOUCH_GAME.replace("LOOP", LOOPS[loop]), profile,
                  {**TOUCH_ROUTE, **change})


def played(tmp_path: Path, forjia, page: str, profile: dict, plan: dict) -> dict:
    """The result of the bot's run of `plan` on a page in a real browser."""
    project = _game(tmp_path / "web", profile)
    (project / "dist").mkdir()
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps(plan), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert (code == 0) is envelope["ok"]
    return json.loads((tmp_path / "run" / "result.json").read_text(encoding="utf-8"))


@needs_browser
@pytest.mark.parametrize("loop, extra", [("lockstep", {}), ("clock", {}),
                                         ("clock", {"sound": True})])
def test_the_web_bot_plays_a_phone_game_with_its_finger(tmp_path, forjia, loop, extra):
    result = _run(tmp_path, forjia, loop, PHONE, **extra, steps=[
        *TOUCH_ROUTE["steps"], {"capture": "placed"}], goal={
        "placed": True, "touch.kind": "touch", "touch.trusted": True, "screen.width": 360,
        "screen.height": 800, "screen.scale": 3, "screen.coarse": True})
    assert result["passed"], result
    assert result["screen"] == {"profile": "mobile", "resolution": "1080x2400",
                                "viewport": [360, 800], "scale": 3, "touch": True}
    picture = Path(result["captures"][0]).read_bytes()
    assert [int.from_bytes(picture[at:at + 4], "big") for at in (16, 20)] == [1080, 2400]


@needs_browser
def test_a_touch_control_is_the_mouse_on_a_pc(tmp_path, forjia):
    result = _run(tmp_path, forjia, "clock", PC, goal={
        "placed": True, "touch.kind": "mouse", "touch.trusted": True, "screen.width": 1920})
    assert result["passed"], result
    assert result["screen"]["profile"] == "pc"


@needs_browser
def test_a_target_that_is_not_on_the_screen_fails_with_its_reason(tmp_path, forjia):
    # The handle exists but the title covers the game: the hook answers null.
    result = _run(tmp_path, forjia, "clock", PHONE, steps=[{"press": "touch:handle"}])
    assert result["outcome"] == "stuck" and result["failed_step"]["index"] == 1
    assert 'no visible element has data-forjia="handle"' in result["reason"]


BACK_ROUTE = {"level": "qa.flow.back", "start": "index.html", "goal": {"ui.screen": "title"},
              "goal_at": "end", "controls": {"open": "touch:open", "back": "phone:back"},
              "timeout_s": 20,
              "steps": [{"expect": {"ui.screen": "title"}}, {"press": "touch:open"},
                        {"expect": {"ui.screen": "options"}}, {"press": "phone:back"},
                        {"expect": {"ui.screen": "title", "backs": 1}}]}
BACK_GAME = """<!doctype html><meta name=viewport content="width=device-width">
<button data-forjia=open>Open</button><dialog>A dialog</dialog><script>
const g = {screen: 'title', backs: 0};
const back = () => { g.screen = 'title'; g.backs += 1; };
const dialog = document.querySelector('dialog');
window.forjia_bot = {targets: () => ({}), events: () => [],
  state: () => ({'ui.screen': g.screen, backs: g.backs})};
document.querySelector('button').addEventListener('click', () => { g.screen = 'options'; OPEN });
ANSWER
</script>"""


@needs_browser
@pytest.mark.parametrize("opens, answer, passes", [
    ("history.pushState({}, '');", "addEventListener('popstate', back);", True),
    ("dialog.showModal();", "dialog.addEventListener('close', back);", True),
    ("", "forjia_bot.back = () => { back(); };", True),
    ("", "forjia_bot.back = () => false;", False),
    ("", "", False),
])
def test_the_phones_back_reaches_the_game_or_fails_the_step(tmp_path, forjia, opens, answer,
                                                            passes):
    result = played(tmp_path, forjia, BACK_GAME.replace("OPEN", opens).replace("ANSWER", answer),
                    PHONE, BACK_ROUTE)
    assert bool(result["passed"]) is passes, result
    if not passes:
        assert result["failed_step"]["index"] == 4 and "leave the game" in result["reason"]


def test_only_a_phone_has_a_back(tmp_path, forjia):
    route = tmp_path / "route.json"
    route.write_text(json.dumps(BACK_ROUTE), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--dry-run", "--project",
                            _game(tmp_path / "web", PC))
    assert code == 2 and "Only a mobile profile has phone:back" in envelope["summary"]


FAILING_GAME = """<!doctype html><button data-forjia=open>Open</button><script>
const g = {screen: 'title'};
window.forjia_bot = {targets: () => ({}), events: () => [], state: () => ({'ui.screen': g.screen})};
document.querySelector('button').addEventListener('click', async () => {
  if (!(await fetch('levels/missing-level.json')).ok) g.screen = 'load_error'; });
</script>"""
FAILING_ROUTE = {"level": "qa.flow.load-error", "start": "index.html", "goal_at": "end",
                 "goal": {"ui.screen": "load_error"}, "controls": {"open": "touch:open"},
                 "timeout_s": 20,
                 "steps": [{"expect": {"ui.screen": "title"}}, {"press": "touch:open"},
                           {"wait": {"ui.screen": "load_error"}}]}


@needs_browser
@pytest.mark.parametrize("expected, passes, said", [
    ([], False, "distinct errors"),
    (["levels/missing-level.json"], True, ""),
    (["levels/missing-level.json", "levels/other.json"], False, "never happened"),
])
def test_a_case_about_a_failure_passes_with_the_error_it_names_and_no_other(
        tmp_path, forjia, expected, passes, said):
    result = played(tmp_path, forjia, FAILING_GAME, PHONE,
                    {**FAILING_ROUTE, "expected_errors": expected})
    assert bool(result["passed"]) is passes and said in result["reason"], result
    if passes:
        assert result["log_errors"] == [] and result["expected_errors"] == expected


@pytest.mark.parametrize("change, said", [
    ({"level": "level-01"}, "only for a test case"),
    ({"expected_errors": ["Failed to load resource"]}, "fits any error"),
    *(({"expected_errors": [text]}, "fits any error") for text in (
        "ERROR: page: ", "TypeError", "ERROR: page: TypeError: ", "Uncaught (in promise) TypeError",
        "SCRIPT ERROR: ", "NullReferenceException", "rror: console: ", "http://127.0.0.1:8080/",
        "the server responded with a status of 500", "Cannot read properties of undefined",
        "ERROR: console: Failed to load resource: net::ERR_FAILED")),
    ({"expected_errors": ["short"]}, "8 to 200 characters"),
    ({"expected_errors": "levels/missing-level.json"}, "8 to 200 characters"),
])
def test_an_expected_error_never_hides_the_others(change, said):
    for text in ("ERROR: page: TypeError: save slot 2 is broken", "error_level.json",
                 "ERROR: Cannot open file 'res://levels/x.tscn'", "SaveError: version 9"):
        assert routes.problems({**FAILING_ROUTE, "expected_errors": [text]}) == [], text
    route = {**FAILING_ROUTE, "expected_errors": ["levels/missing-level.json"]}
    assert routes.problems(route) == []
    assert any(said in p for p in routes.problems({**route, **change}))
