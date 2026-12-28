"""The bot in a real browser, with Node and Playwright."""

from __future__ import annotations

import json

import pytest

from forjia.envelope import BadInput
from forjia.play.run import web_command
from play_games import ROUTE, global_playwright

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


@pytest.mark.skipif(global_playwright() is None, reason="node and Playwright not installed")
def test_web_bot_finishes_a_browser_level(tmp_path, forjia):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(WEB_GAME, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(global_playwright())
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


@pytest.mark.skipif(global_playwright() is None, reason="node and Playwright not installed")
@pytest.mark.parametrize(("lag", "passes"), [(0, True), (5, False)])
def test_the_web_bot_finds_a_game_that_answers_late(tmp_path, forjia, lag, passes):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(LOOP_GAME.replace("LAG", str(lag)),
                                                 encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"ok": True}, "goal_at": "end",
        "controls": {"right": "ArrowRight"},
        "steps": [{"response": ["ArrowRight", "x"]}]}), encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert (code == 0) is passes, envelope


@pytest.mark.skipif(global_playwright() is None, reason="node and Playwright not installed")
def test_a_page_that_breaks_before_its_hooks_says_what_broke(tmp_path, forjia):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    (project / "dist" / "index.html").write_text(
        "<!doctype html><script type=module>import './gone.js'; window.forjia_bot = {};</script>",
        encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(global_playwright())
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


@pytest.mark.skipif(global_playwright() is None, reason="node and Playwright not installed")
@pytest.mark.parametrize(("draw", "passes"), [("between", True), ("last", False)])
def test_the_web_bot_sees_a_player_that_trembles(tmp_path, forjia, draw, passes):
    # Every lockstep run of a real game looked steady while its player saw the hero shake.
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    page = FIXED_STEP_GAME.replace("DRAW", json.dumps(draw))
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(global_playwright())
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


@pytest.mark.skipif(global_playwright() is None, reason="node and Playwright not installed")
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
    (project / "node_modules" / "playwright").symlink_to(global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"level.complete": True},
        "controls": {"move": ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"]},
        "steps": [{"go": "exit:door"}]}), encoding="utf-8")
    code, _ = forjia("play", "run", route, "--engine", "web", "--project", project,
                     "--out", tmp_path / "run")
    assert code != 0 and used.exists()


def test_a_web_route_without_a_build_says_how_to_make_one(tmp_path, monkeypatch):
    monkeypatch.setattr("forjia.play.run.require_bun", lambda purpose, then: "bun")
    route = {**ROUTE, "start": "index.html?level=1", "fps": 60}
    with pytest.raises(BadInput) as refused:
        web_command(tmp_path, route, "address", False, None, None)
    assert "forjia engine build" in refused.value.summary
