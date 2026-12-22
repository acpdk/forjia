"""Tests for skills/music-production/scripts/midi_song.py."""

import array
import json
import struct
import subprocess
import sys
import wave
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/music-production/scripts/midi_song.py"


def run(*args, env=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, timeout=60, env=env)
    return result.returncode, json.loads(result.stdout)


def song(tmp_path: Path, **changes) -> Path:
    body = {"bpm": 120, "time_signature": [4, 4], "bars": 2,
            "tracks": [{"name": "lead", "program": 80, "channel": 0,
                        "notes": [[0, 1, "C4", 96], [1, 0.5, "E4"], [4, 2, 67]]},
                       {"name": "drums", "channel": 9, "notes": [[0, 0.25, 36]]}]}
    body.update(changes)
    path = tmp_path / "song.json"
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


def chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    found, pos = [], 0
    while pos < len(data):
        kind, length = data[pos:pos + 4], struct.unpack(">I", data[pos + 4:pos + 8])[0]
        found.append((kind, data[pos + 8:pos + 8 + length]))
        pos += 8 + length
    return found


def test_song_becomes_a_valid_midi_file(tmp_path):
    out = tmp_path / "song.mid"
    code, report = run(song(tmp_path), "--out", out)
    assert code == 0, report
    assert report["data"]["seconds"] == 4.0
    assert report["data"]["channels"] == [0, 9]
    parts = chunks(out.read_bytes())
    assert parts[0][0] == b"MThd"
    fmt, tracks, ticks = struct.unpack(">HHH", parts[0][1])
    assert (fmt, tracks, ticks) == (1, 3, 480)
    assert all(kind == b"MTrk" and body.endswith(b"\xff\x2f\x00") for kind, body in parts[1:])
    lead = parts[2][1]
    assert bytes([0xC0, 80]) in lead           # program change
    assert bytes([0x90, 60, 96]) in lead       # C4 note on at velocity 96
    assert parts[1][1].startswith(b"\x00\xff\x51\x03\x07\xa1\x20")  # 500000 us per beat


def test_notes_outside_the_loop_or_overlapping_are_refused(tmp_path):
    path = song(tmp_path, tracks=[{"name": "lead", "notes": [[0, 2, "C4"], [1, 1, "C4"],
                                                            [7, 2, "D4"], [0, 1, "E4", 200]]}])
    code, report = run(path, "--out", tmp_path / "x.mid")
    assert code == 1
    text = " ".join(report["data"]["problems"])
    assert "overlaps" in text and "ends after the 2-bar loop" in text and "velocity" in text
    assert not (tmp_path / "x.mid").exists()


def test_render_without_fluidsynth_says_what_is_missing(tmp_path):
    env = {"PATH": str(tmp_path), "SYSTEMROOT": ""}
    code, report = run(song(tmp_path), "--out", tmp_path / "s.mid", "--render",
                       tmp_path / "s.wav", "--soundfont", tmp_path / "none.sf2",
                       "--synth", "fluidsynth", env=env)
    assert code == 3
    assert "fluidsynth" in report["summary"] and "--synth builtin" in report["summary"]


def test_missing_fluidsynth_still_renders_music_that_loops(tmp_path):
    """No FluidSynth or SoundFont never means a game without music: the built-in synth renders."""
    env = {"PATH": str(tmp_path), "SYSTEMROOT": ""}
    code, report = run(song(tmp_path), "--out", tmp_path / "s.mid", "--render",
                       tmp_path / "s.wav", "--stems", tmp_path / "stems", env=env)
    assert code == 0, report
    assert report["data"]["synth"] == "builtin"
    assert "built-in synthesiser" in report["warnings"][0]
    with wave.open(str(tmp_path / "s.wav"), "rb") as audio:
        assert audio.getnframes() == 4 * 44100  # 2 bars at 120 BPM, exactly
        frames = array.array("h", audio.readframes(audio.getnframes()))
    assert 0.8 < max(abs(v) for v in frames) / 32767 < 0.9  # about -1 dBFS
    for stem in ("lead", "drums"):
        with wave.open(str(tmp_path / "stems" / f"{stem}.wav"), "rb") as audio:
            assert audio.getnframes() == 4 * 44100  # stems keep the loop length
    first = (tmp_path / "s.wav").read_bytes()
    run(song(tmp_path), "--out", tmp_path / "s.mid", "--render", tmp_path / "s.wav",
        "--synth", "builtin")
    assert (tmp_path / "s.wav").read_bytes() == first  # same song, same file


def test_every_built_in_instrument_is_in_tune():
    """The strongest period of a held A3 is 220 Hz within 1 % (17 cents), for every voice."""
    sys.path.insert(0, str(SCRIPT.parent))
    import synth_voices

    kit, lag = synth_voices.Kit(), synth_voices.RATE / 220
    for name in synth_voices.INSTRUMENTS:
        part = kit.note(name, 57, 9000, 6)[0][1500:7500]
        scores = {k: sum(a * b for a, b in zip(part, part[k:]))
                  for k in range(int(lag * 0.8), int(lag * 1.2))}
        assert abs(max(scores, key=scores.get) - lag) <= lag * 0.01 + 0.5, name


def test_chip_music_is_mono_and_a_studio_loop_carries_its_tail(tmp_path):
    ending = [{"name": "bell", "instrument": "bell", "notes": [[7.5, 0.5, "A4", 110]]}]
    for sound, channels in (("chip", 1), ("studio", 2)):
        path = song(tmp_path, tracks=ending)
        wav = tmp_path / f"{sound}.wav"
        code, report = run(path, "--out", tmp_path / "s.mid", "--render", wav, "--synth", "builtin",
                           "--sound", sound)
        assert code == 0 and report["data"]["sound"] == sound
        with wave.open(str(wav), "rb") as audio:
            assert audio.getnchannels() == channels and audio.getnframes() == 4 * 44100
            opening = array.array("h", audio.readframes(4410))
        # the last note rings into the start of the loop only where there is a tail
        assert (max(map(abs, opening)) > 300) is (sound == "studio")


def test_a_wrong_instrument_or_room_is_refused(tmp_path):
    bad = [{"name": "x", "instrument": "kazoo", "notes": [[0, 1, "C4"]]}]
    code, report = run(song(tmp_path, tracks=bad), "--out", tmp_path / "x.mid")
    assert code == 2 and "kazoo" in report["summary"]
    assert run(song(tmp_path, room="stadium"), "--out", tmp_path / "x.mid")[0] == 2
