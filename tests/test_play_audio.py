"""The bot hears what the game really plays: the bridge's measure of the audio output reaches
result.json and the log, a game cannot report that measure itself, and in a browser the probe
tells sustained music from short beeps."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from test_play import ROUTE, FakeGame, _global_playwright, events, play

BRIDGES = Path(__file__).resolve().parents[1] / "src/forjia/play/bridges"


class LateProbe(FakeGame):
    """Music all the time, measured every tenth tick, as a page that draws slowly does."""

    def extra(self) -> dict:
        self.ticks = getattr(self, "ticks", 0) + 1
        return {"audio": {"measured": True, "audible_s": self.ticks // 10 * 1.0,
                          "wall": self.ticks * 0.1}}

    def state(self) -> dict:
        return {**super().state(), "game.state": "level-01"}


def test_sound_measured_now_and_then_is_not_lost_between_ticks(tmp_path):
    state = play(tmp_path, ROUTE, LateProbe)["audio_out"]["states"]["level-01"]
    assert state["seen_s"] > 2 and state["audible_s"] >= state["seen_s"] - 1.0, state


class LoudGame(FakeGame):
    """Plays music the bridge measures, and tries to report a measure of its own."""

    def extra(self) -> dict:
        return {"audio": {"measured": True, "peak": 0.3, "max_peak": 0.5, "audible_s": 9.5,
                          "longest_s": 9.0, "sources": 1, "junk": "x"},
                "events": [{"event": "audio_out", "measured": True, "longest_s": 600},
                           {"event": "audio", "kind": "music", "file": "mus_title.ogg"}]}


def test_the_bridges_audio_measure_reaches_the_result_and_the_log(tmp_path):
    result = play(tmp_path, ROUTE, LoudGame)
    assert result["passed"], result
    assert result["audio_out"] == {"measured": True, "peak": 0.3, "max_peak": 0.5,
                                   "audible_s": 9.5, "longest_s": 9.0, "sources": 1,
                                   "states": {}}
    log = events(result)
    heard = [e for e in log if e["event"] == "audio_out"]
    assert len(heard) == 1 and heard[0]["source"] == "bridge" and heard[0]["longest_s"] == 9.0
    assert any(e["event"] == "audio" and e.get("kind") == "music" for e in log)


class ScreensGame(FakeGame):
    """Shows the title for 20 frames (silent), then plays with music; one tick is 0.1 s."""

    def extra(self) -> dict:
        playing = self.frame > 20
        self.wall = getattr(self, "wall", 0.0) + 0.1
        self.heard = getattr(self, "heard", 0.0) + (0.1 if playing else 0.0)
        return {"audio": {"measured": True, "audible_s": self.heard, "longest_s": self.heard,
                          "wall": self.wall}}

    def state(self) -> dict:
        return {**super().state(), "ui.screen": "title" if self.frame <= 20 else "gameplay",
                "game.state": "level-01"}


class CueGame(FakeGame):
    """Starts the level's music in the same tick as the level."""

    def extra(self) -> dict:
        return {"events": [{"event": "audio", "kind": "music", "file": "mus_level.ogg"}]
                if self.frame == 18 else []}

    def state(self) -> dict:
        return {**super().state(), "game.state": "intro" if self.frame < 18 else "level-01"}


def test_music_that_starts_with_a_state_is_logged_after_it(tmp_path):
    log = [e for e in events(play(tmp_path, ROUTE, CueGame)) if e["event"] in ("state", "audio")]
    assert [e.get("state") or e.get("file") for e in log] == ["intro", "level-01",
                                                              "mus_level.ogg"]


def test_the_measure_is_split_by_screen_and_game_state(tmp_path):
    result = play(tmp_path, ROUTE, ScreensGame)
    states = result["audio_out"]["states"]
    assert set(states) == {"title", "level-01"}, states
    assert states["title"]["audible_s"] == 0.0 and states["title"]["seen_s"] > 0
    assert states["level-01"]["audible_s"] == states["level-01"]["seen_s"] > 0


def test_a_bridge_without_a_measure_says_so(tmp_path):
    result = play(tmp_path, ROUTE)
    assert result["audio_out"] == {"measured": False}


AUDIO_GAME = """<!doctype html><script>
const g = {started: 0, done: false};
addEventListener('keydown', () => {
  if (g.started) return;
  g.started = performance.now();
  const c = new AudioContext();
  const o = c.createOscillator();
  const v = c.createGain();
  v.gain.value = 0.2;
  o.connect(v);
  v.connect(c.destination);
  o.start();
  if (MODE === 'beep') o.stop(c.currentTime + 0.1);
  // a page that draws slowly: its timers run late, the sound does not stop
  if (MODE === 'busy') setInterval(() => {
    for (const end = performance.now() + 690; performance.now() < end;);
  }, 700);
});
window.forjia_bot = {
  state: () => ({'level.complete': g.started > 0 && performance.now() - g.started > 2500}),
  targets: () => ({}), events: () => []};
</script>"""


@pytest.mark.skipif(_global_playwright() is None, reason="node and Playwright not installed")
@pytest.mark.parametrize(("mode", "at_least", "at_most"), [("music", 2.0, 60.0),
                                                           ("busy", 2.0, 60.0),
                                                           ("beep", 0.0, 0.5)])
def test_the_web_probe_tells_music_from_beeps(tmp_path, forjia, mode, at_least, at_most):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    page = AUDIO_GAME.replace("MODE", json.dumps(mode))
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"level.complete": True},
        "sound": True, "controls": {"start": "Enter"}, "timeout_s": 30,
        "steps": [{"press": "Enter"}, {"wait": {"level.complete": True}, "timeout_s": 10}]}),
        encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run")
    assert code == 0, envelope
    heard = envelope["data"]["audio_out"]
    assert heard["measured"] is True and heard["sources"] >= 1, heard
    assert at_least <= heard["longest_s"] <= at_most, heard
    assert at_least * 0.8 <= heard["audible_s"] <= at_most, heard
    assert heard["max_peak"] > 0.1 and heard["wall"] > 2.0, heard


def test_the_probe_is_injected_before_the_game_and_cannot_be_replaced():
    bridge = (BRIDGES / "web_bridge.mjs").read_text(encoding="utf-8")
    assert bridge.index("addInitScript(PROBE)") < bridge.index("page.goto(url)")
    assert "audio: window.__forjia_audio()" in bridge
    # The probe keeps real time: it must reach the page before the clock that replaces its timers.
    assert bridge.index("addInitScript(PROBE)") < bridge.index("page.clock.install()")
    probe = (BRIDGES / "web_audio_probe.js").read_text(encoding="utf-8")
    assert "writable: false" in probe and "configurable: false" in probe


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_node_parses_the_probe():
    result = subprocess.run(["node", "--check", str(BRIDGES / "web_audio_probe.js")],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr


def test_godot_and_unity_bridges_send_their_measure():
    godot = (BRIDGES.parents[1] / "engines/godot/gd/bot_bridge.gd").read_text(encoding="utf-8")
    assert "AudioServer.get_bus_peak_volume_left_db(0, 0)" in godot and '"audio": _audio' in godot
    unity = (BRIDGES / "unity/ForjiaBotBridge.cs").read_text(encoding="utf-8")
    assert "AudioListener.GetOutputData" in unity and "AudioJson()" in unity


@pytest.mark.skipif(_global_playwright() is None or shutil.which("ffmpeg") is None,
                    reason="node, Playwright or ffmpeg not installed")
def test_a_recorded_web_run_leaves_the_sound_the_player_heard(tmp_path, forjia):
    project = tmp_path / "web"
    (project / "dist").mkdir(parents=True)
    page = AUDIO_GAME.replace("MODE", '"music"')
    (project / "dist" / "index.html").write_text(page, encoding="utf-8")
    (project / "node_modules").mkdir()
    (project / "node_modules" / "playwright").symlink_to(_global_playwright())
    route = project / "route.json"
    route.write_text(json.dumps({
        "level": "level-01", "start": "index.html", "goal": {"level.complete": True},
        "sound": True, "controls": {"start": "Enter"}, "timeout_s": 30,
        "steps": [{"press": "Enter"}, {"wait": {"level.complete": True}, "timeout_s": 10}]}),
        encoding="utf-8")
    code, envelope = forjia("play", "run", route, "--engine", "web", "--project", project,
                            "--out", tmp_path / "run", "--record")
    assert code == 0, envelope
    sound, = envelope["data"]["sound_files"]
    code, envelope = forjia("audio", "report", sound)
    assert code == 0, envelope
    # a sine at 0.2 of full scale peaks at -14 dBFS
    assert -15.5 < envelope["data"]["files"][0]["true_peak_dbtp"] < -12.5, envelope
