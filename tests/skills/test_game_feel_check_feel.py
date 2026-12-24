"""Tests for skills/game-feel/scripts/check_feel.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/game-feel"
SCRIPT = SKILL / "scripts/check_feel.py"
FILLED = Path(__file__).resolve().parents[1] / "fixtures/craft/feel-spec.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def spec(tmp_path, **changes):
    data = json.loads(FILLED.read_text(encoding="utf-8"))
    data.update(changes)
    path = tmp_path / "feel.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_a_filled_spec_passes(tmp_path):
    code, out = run(spec(tmp_path), "--json")
    assert code == 0, out
    events = {e["event"]: e for e in json.loads(out)["data"]["events"]}
    assert events["hit"]["hitstop_steps"] == 3


def test_buffer_window_scales_with_tick_rate(tmp_path):
    code, out = run(spec(tmp_path, tick_hz=120, input_buffer_steps=12, coyote_steps=10), "--json")
    assert code == 0
    assert not json.loads(out)["warnings"]
    code, out = run(spec(tmp_path, tick_hz=60, input_buffer_steps=20), "--json")
    assert "input buffer is 20 steps" in "\n".join(json.loads(out)["warnings"])


def test_problems(tmp_path):
    events = [
        {"event": "jab", "tier": "medium", "hitstop_ms": 120, "trauma": 0.4,
         "channels": ["flash", "shake"]},
        {"event": "crit", "tier": "large", "hitstop_ms": 200, "trauma": 1.4,
         "channels": ["sfx"]},
    ]
    path = spec(tmp_path, events=events, input_buffer_steps=0, effects_time="wall",
                options={"shake_slider": False})
    code, out = run(path, "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    for text in ("input buffer is off", "effects_time", "screen-shake slider",
                 "reduce-flashing", "exceeds 150 ms", "outside 0..1", "two or more",
                 "no sound or rumble"):
        assert text in problems


def test_an_option_is_asked_for_only_when_an_event_needs_it(tmp_path):
    calm = [{"event": "confirm", "tier": "medium", "channels": ["sfx", "scale"]}]
    code, out = run(spec(tmp_path, events=calm, options={}), "--json")
    assert code == 0 and not json.loads(out)["warnings"], out
    for change, option in (({"trauma": 0.3}, "shake_slider"),
                           ({"channels": ["sfx", "flash"]}, "reduce_flash")):
        needs = [{**calm[0], **change}]
        for claim in ({}, {option: False}, {option: "planned"}):
            code, out = run(spec(tmp_path, events=needs, options=claim), "--json")
            assert code == 1 and option in json.loads(out)["data"]["problems"][0], out
        assert run(spec(tmp_path, events=needs, options={option: True}))[0] == 0


def test_bad_input(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json")
    assert run(path)[0] == 2
