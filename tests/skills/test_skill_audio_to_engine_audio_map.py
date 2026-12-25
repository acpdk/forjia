"""Tests for skills/audio-to-engine/scripts/check_audio_map.py: music and sound everywhere."""

import json
import math
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

import pytest

SCRIPT = (Path(__file__).resolve().parents[2]
          / "skills/audio-to-engine/scripts/check_audio_map.py")
BIBLE = "## Music\n\n- Instruments: harmonium, nylon guitar, fog horn\n- Key and mode: D dorian\n"


def run(*args, env=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"], env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=60)
    return result.returncode, json.loads(result.stdout)


def write(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def audio_map(**changes) -> dict:
    data = {"states": [
        {"state": "title", "kind": "title", "music": "audio/music/mus_title.wav",
         "instruments": ["harmonium"]},
        {"state": "level-01", "kind": "play", "music": "audio/music/mus_harbour.wav",
         "instruments": ["nylon guitar", "fog horn"]},
        {"state": "ending", "kind": "ending", "silence": "the lamp goes out"}],
        "events": [{"event": "jump", "sound": "audio/sfx/sfx_jump.wav"}]}
    data.update(changes)
    return data


def tone(path: Path, seconds: float, amplitude: float = 0.5) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rate = 8000
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"".join(struct.pack("<h", int(amplitude * 32767 * math.sin(i / 5)))
                                 for i in range(int(seconds * rate))))


def test_complete_map_passes_and_holes_are_named(tmp_path):
    bible = write(tmp_path / "bible.md", BIBLE)
    levels = write(tmp_path / "progression.json", {"levels": [{"id": "level-01"}]})
    code, out = run("plan", write(tmp_path / "map.json", audio_map()), "--bible", bible,
                    "--levels", levels)
    assert code == 0, out
    broken = audio_map(states=[
        {"state": "title", "kind": "title", "silence": "calm"},
        {"state": "level-01", "kind": "play", "music": "a.ogg", "instruments": ["epic choir"]},
        {"state": "pause", "kind": "menu", "silence": "quiet"},
        {"state": "map", "kind": "menu", "silence": "quiet"}], events=[])
    levels = write(tmp_path / "progression.json", {"levels": [{"id": "level-01"},
                                                              {"id": "level-02"}]})
    code, out = run("plan", write(tmp_path / "bad.json", broken), "--bible", bible,
                    "--levels", levels)
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "a title state always has music" in found
    assert "epic choir not in the style bible" in found
    assert "no ending state" in found
    assert "3 of 4 states are silent" in found
    assert "level level-02 has no state" in found
    assert "no events" in found


def test_files_must_exist_be_audible_and_long_enough(tmp_path):
    path = write(tmp_path / "map.json", audio_map())
    tone(tmp_path / "audio/music/mus_title.wav", 10)
    tone(tmp_path / "audio/sfx/sfx_jump.wav", 0.2)
    code, out = run("files", path, "--root", tmp_path)
    assert code == 1
    assert any("mus_harbour.wav): file missing" in p for p in out["data"]["problems"])
    tone(tmp_path / "audio/music/mus_harbour.wav", 2)
    tone(tmp_path / "audio/sfx/sfx_jump.wav", 0.2, amplitude=0.0)
    code, out = run("files", path, "--root", tmp_path)
    found = "\n".join(out["data"]["problems"])
    assert "too short for a music cue" in found and "is silent" in found
    tone(tmp_path / "audio/music/mus_harbour.wav", 9)
    assert run("files", path, "--root", tmp_path, "--only", "music")[0] == 0
    write(tmp_path / "audio/sfx/sfx_jump.wav", "not audio")
    code, out = run("files", path, "--root", tmp_path, "--only", "sfx")
    assert "not a WAV, OGG" in out["data"]["problems"][0]


def log(path: Path, events: list[dict]) -> Path:
    return write(path, "\n".join(json.dumps({"run": "r1", **e}) for e in events) + "\n")


def full_run():
    return [{"t": 0, "event": "state", "state": "title"},
            {"t": 0.5, "event": "audio", "kind": "music", "file": "res://audio/mus_title.ogg"},
            {"t": 5, "event": "state", "state": "level-01"},
            {"t": 5.5, "event": "audio", "kind": "music", "file": "mus_harbour.ogg"},
            {"t": 7, "event": "audio", "kind": "sfx", "file": "sfx_jump.ogg", "trigger": "jump"},
            {"t": 30, "event": "audio", "kind": "music", "playing": False},
            {"t": 30, "event": "state", "state": "ending"},
            {"t": 40, "event": "run_end", "result": "win"}]


def test_bot_logs_prove_music_and_sound_are_heard(tmp_path):
    path = write(tmp_path / "map.json", audio_map())
    code, out = run("play", path, log(tmp_path / "runs/full.jsonl", full_run()))
    assert code == 0, out


def test_silent_states_gaps_wrong_cues_and_unheard_sounds_fail(tmp_path):
    path = write(tmp_path / "map.json", audio_map())
    late = [{"t": 0, "event": "state", "state": "title"},
            {"t": 4.5, "event": "audio", "kind": "music", "file": "mus_title.ogg"},
            {"t": 8, "event": "audio", "kind": "music", "playing": False},
            {"t": 20, "event": "state", "state": "level-01"},
            {"t": 21, "event": "audio", "kind": "music", "file": "mus_title.ogg"},
            {"t": 30, "event": "run_end", "result": "lose"}]
    code, out = run("play", path, log(tmp_path / "runs/r.jsonl", late))
    found = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "state title had no music for 4.5 s" in found
    assert "state level-01 played mus_title.ogg" in found
    assert "music stopped in state title for 12.0 s" in found
    assert "state level-01 had no music for 10.0 s" in found
    assert "state ending was never visited" in found
    assert "event jump: its sound" in found
    assert run("play", path, tmp_path / "nothing")[0] == 2


def test_a_pause_that_keeps_the_music_of_any_level(tmp_path):
    states = [*audio_map()["states"], {"state": "pause", "kind": "menu", "music": "keep"}]
    data = write(tmp_path / "map.json", audio_map(states=states))
    assert run("plan", data)[0] == 0
    files = run("files", data, "--root", tmp_path)[1]["data"]["problems"]
    assert not [p for p in files if "keep" in p or "pause" in p], files
    paused = [{"run": "r1", "t": 20, "event": "state", "state": "pause"},
              {"run": "r1", "t": 40, "event": "state", "state": "level-01"}]
    log_file = log(tmp_path / "ok.jsonl", sorted([*full_run(), *paused], key=lambda e: e["t"]))
    code, out = run("play", data, log_file)
    assert code == 0, out
    stops = {"run": "r1", "t": 21, "event": "audio", "kind": "music", "file": "mus_harbour.ogg",
             "playing": False}
    log_file = log(tmp_path / "bad.jsonl",
                   sorted([*full_run(), *paused, stops], key=lambda e: e["t"]))
    code, out = run("play", data, log_file)
    assert code == 1 and "music stopped in state pause" in "\n".join(out["data"]["problems"])
    states[-1] = {"state": "level-02", "kind": "play", "music": "keep"}
    code, out = run("plan", write(tmp_path / "map.json", audio_map(states=states)))
    assert code == 1 and "names its own music" in "\n".join(out["data"]["problems"])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_compressed_files_are_measured_too_and_named_when_nothing_can(tmp_path):
    states = [{"state": "title", "kind": "title", "music": f"{name}.ogg"}
              for name in ("good", "short", "silent")]
    path = write(tmp_path / "map.json", audio_map(states=states, events=[]))
    for name, seconds, amplitude in (("good", 9, 0.5), ("short", 2, 0.5), ("silent", 9, 0.0)):
        tone(tmp_path / f"{name}.wav", seconds, amplitude)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / f"{name}.wav"),
                        str(tmp_path / f"{name}.ogg")], check=True)
    code, out = run("files", path, "--root", tmp_path)
    found = out["data"]["problems"]
    assert code == 1 and len(found) == 2 and out["warnings"] == []
    assert "(short.ogg): 2.0 s is too short" in found[0] and "(silent.ogg): the" in found[1]
    code, out = run("files", path, "--root", tmp_path,
                    env={**os.environ, "PATH": str(tmp_path / "none")})
    assert code == 0 and "3 file(s)" in out["warnings"][0] and "ffmpeg" in out["warnings"][0]


def test_the_takes_of_one_event_are_declared_checked_and_heard(tmp_path):
    event = {"event": "step", "sound": "a.wav", "variations": ["b.wav"]}
    path = write(tmp_path / "map.json", audio_map(events=[event]))
    assert run("plan", path, "--root", tmp_path)[0] == 0
    tone(tmp_path / "a.wav", 0.2)
    found = run("files", path, "--root", tmp_path, "--only", "sfx")[1]["data"]["problems"]
    assert found == ["sfx for step (b.wav): file missing or empty"]
    heard = [{**e, "file": "b.ogg"} if e.get("kind") == "sfx" else e for e in full_run()]
    assert run("play", path, log(tmp_path / "b.jsonl", heard))[0] == 0
    code, out = run("play", path, log(tmp_path / "none.jsonl", full_run()))
    assert code == 1 and "no variation of it" in out["data"]["problems"][0]
    for wrong, said in (("b.wav", "must list"), ([], "must list"), (["a.wav"], "listed twice")):
        path = write(tmp_path / "bad.json", audio_map(events=[{**event, "variations": wrong}]))
        code, out = run("plan", path, "--root", tmp_path)
        assert code == 1 and said in out["data"]["problems"][0]


def test_every_state_the_completion_contract_names_is_in_the_map(tmp_path):
    path = write(tmp_path / "map.json", audio_map())
    contract = {"starts_at": "title", "lose": {"screen": "game_over"},
                "endings": [{"id": "x", "after": "results"}]}
    write(tmp_path / "docs/completion.json", contract)
    code, out = run("plan", path, "--root", tmp_path)
    found = out["data"]["problems"]
    assert code == 1 and len(found) == 2
    assert "state game_over" in found[0] and "lose.screen" in found[0]
    assert "state results" in found[1] and "endings[0].after" in found[1]
    after = {"state": "after", "kind": "menu", "music": "keep", "screens": ["game_over", "results"]}
    path = write(tmp_path / "map.json", audio_map(states=[*audio_map()["states"], after]))
    assert run("plan", path, "--root", tmp_path)[0] == 0


def test_a_sound_file_under_a_key_nothing_reads_is_a_problem(tmp_path):
    data = audio_map()
    data["events"][0]["takes"] = ["audio/sfx/sfx_jump_02.wav"]
    data["states"][0]["layer"] = "audio/music/mus_title_b.ogg"
    data["events"][0]["note"] = "short"
    path = write(tmp_path / "docs/audio-map.json", data)
    for mode in ("plan", "files"):
        code, out = run(mode, path)
        text = " ".join(out["data"]["problems"])
        assert code == 1, out
        assert "event jump: 'takes' names sound files" in text and "'variations'" in text
        assert "state title: 'layer'" in text and "'note'" not in text


def test_a_run_on_the_fast_clock_does_not_time_the_music(tmp_path):
    """Music plays in real time, so in a run played faster it starts and stops late."""
    map_file = write(tmp_path / "map.json", audio_map())
    late = [{**e, "t": e["t"] + 60} if e.get("kind") == "music" else e for e in full_run()]
    late.append({"run": "r1", "t": 90, "event": "run_end"})
    fast = log(tmp_path / "fast/events.jsonl", late)
    assert run("play", map_file, fast)[0] == 1  # nothing says it was fast
    write(tmp_path / "fast/result.json", {"clock": {"pace": "fast"}})
    code, out = run("play", map_file, fast)
    assert code == 1 and '"sound": true' in " ".join(out["data"]["problems"]), out
    assert not any("had no music" in p for p in out["data"]["problems"])
    real = log(tmp_path / "real/events.jsonl", full_run())
    write(tmp_path / "real/result.json", {"clock": {"pace": "real"}})
    assert run("play", map_file, fast, real)[0] == 0
