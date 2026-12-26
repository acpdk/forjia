"""Tests for skills/audio-sfx/scripts (sfx_batch.py, sfx_synth.py)."""

import json
import shutil
import struct
import subprocess
import sys
import wave
from itertools import pairwise
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/audio-sfx/scripts"


def run(script, *args):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                            capture_output=True, text=True, timeout=120)
    return result.returncode, json.loads(result.stdout)


def tone(path: Path, seconds: float = 0.5, rate: int = 44100) -> None:
    import math
    frames = bytearray()
    for i in range(int(seconds * rate)):
        value = int(8000 * math.sin(2 * math.pi * 440 * i / rate))
        frames += value.to_bytes(2, "little", signed=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(frames))


needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")


@needs_ffmpeg
def test_variations_are_seeded_and_written(tmp_path):
    source = tmp_path / "hit.wav"
    tone(source)
    code, first = run("sfx_batch.py", source, "--out", tmp_path / "out", "--variations", "3",
                      "--dry-run")
    _, second = run("sfx_batch.py", source, "--out", tmp_path / "out", "--variations", "3",
                    "--dry-run")
    assert code == 0
    assert first["data"]["files"] == second["data"]["files"]
    assert first["data"]["files"][0]["cents"] == 0.0
    code, result = run("sfx_batch.py", source, "--out", tmp_path / "out", "--variations", "3")
    assert code == 0, result
    names = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert names == ["hit_01.wav", "hit_02.wav", "hit_03.wav"]
    with wave.open(str(tmp_path / "out" / "hit_01.wav")) as clip:
        assert clip.getframerate() == 48000


def test_sfx_bad_input(tmp_path):
    assert run("sfx_batch.py", tmp_path / "none.wav", "--out", tmp_path)[0] == 2


def test_synth_presets_are_seeded_and_normalised(tmp_path):
    code, result = run("sfx_synth.py", "--list")
    assert code == 0 and "coin" in result["data"]["presets"]
    code, result = run("sfx_synth.py", "coin", "--out", tmp_path / "a", "--variations", "3",
                       "--seed", "7")
    assert code == 0 and len(result["data"]["files"]) == 3
    again = run("sfx_synth.py", "coin", "--out", tmp_path / "b", "--variations", "3",
                "--seed", "7")[1]
    first = [Path(f["file"]).read_bytes() for f in result["data"]["files"]]
    assert first == [Path(f["file"]).read_bytes() for f in again["data"]["files"]]
    assert len(set(first)) == 3, "variations must differ"
    with wave.open(result["data"]["files"][0]["file"]) as clip:
        frames = clip.readframes(clip.getnframes())
        assert clip.getframerate() == 44100 and clip.getnchannels() == 1
    peak = max(abs(v) for v in struct.unpack(f"<{len(frames) // 2}h", frames))
    assert 0.85 * 32767 < peak <= 0.9 * 32767  # -1 dBFS is 0.891


PLAIN = {"wave": "square", "start_hz": 440, "end_hz": 440, "sustain": 0.4, "decay": 0.05}


def build(tmp_path, spec, *args):
    path = tmp_path / "thing.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    return run("sfx_synth.py", "--spec", path, "--out", tmp_path / "out", *args)


def samples_of(file) -> list[int]:
    with wave.open(str(file)) as clip:
        frames = clip.readframes(clip.getnframes())
    return list(struct.unpack(f"<{len(frames) // 2}h", frames))


def rises(samples) -> int:
    """Upward zero crossings: the cycles of a wave with one per cycle."""
    return sum(a < 0 <= b for a, b in pairwise(samples))


def roughness(samples) -> float:
    """Share of the energy in the jumps between samples: high for bright sounds."""
    jumps = sum((b - a) ** 2 for a, b in pairwise(samples))
    return jumps / sum(v * v for v in samples)


@pytest.mark.parametrize("preset", ["coin", "powerup", "explosion", "hit"])
def test_the_printed_spec_of_a_preset_builds_the_same_file(tmp_path, preset):
    made = run("sfx_synth.py", preset, "--out", tmp_path, "--variations", "1")[1]
    made = made["data"]["files"][0]
    code, again = build(tmp_path, made["spec"])
    assert code == 0, again
    assert Path(made["file"]).read_bytes() == Path(again["data"]["files"][0]["file"]).read_bytes()


def test_a_pitch_step_and_repeats_change_the_pitch_when_they_say(tmp_path):
    spec = {**PLAIN, "step_semitones": 12, "step_at": 0.2}
    tone = samples_of(build(tmp_path, spec)[1]["data"]["files"][0]["file"])
    before, after = rises(tone[:8820]), rises(tone[8820:17640])
    assert abs(before - 88) <= 2 and abs(after - 176) <= 2
    tone = samples_of(build(tmp_path, {**spec, "step_at": 0.1, "repeat": 0.2})[1]
                      ["data"]["files"][0]["file"])
    low, high = rises(tone[8820:13230]), rises(tone[13230:17640])
    assert abs(low - 44) <= 2 and abs(high - 88) <= 2, "the second turn starts low again"


def test_filters_darken_and_thin_the_sound(tmp_path):
    def rough(**extra):
        return roughness(samples_of(build(tmp_path, {**PLAIN, **extra})[1]
                                    ["data"]["files"][0]["file"]))
    plain = rough()
    assert rough(lowpass_hz=600) < plain / 4
    assert rough(highpass_hz=3000) > plain * 4
    assert rough(flanger_ms=1.5) != plain


@pytest.mark.parametrize("cutoff", [30, 1000, 7000])
@pytest.mark.parametrize("resonance", [0, 0.95])
def test_the_low_pass_never_blows_up(tmp_path, cutoff, resonance):
    spec = {**PLAIN, "lowpass_hz": cutoff, "lowpass_end_hz": 7000, "resonance": resonance}
    tone = samples_of(build(tmp_path, spec)[1]["data"]["files"][0]["file"])
    # A filter that diverges leaves one peak at the end and silence before it.
    assert max(map(abs, tone[:8820])) > 32767 * 0.05


def test_mutations_are_seeded_relatives_and_the_first_is_the_sound_itself(tmp_path):
    first = build(tmp_path, PLAIN, "--mutate", "0.1", "--variations", "4")[1]["data"]["files"]
    again = build(tmp_path, PLAIN, "--mutate", "0.1", "--variations", "4")[1]["data"]["files"]
    assert first == again
    assert first[0]["spec"]["start_hz"] == 440
    pitches = [f["spec"]["start_hz"] for f in first[1:]]
    assert len(set(pitches)) == 3 and all(396 <= p <= 484 for p in pitches)
    assert all(f["spec"]["step_semitones"] == 0 for f in first), "what is off stays off"


@pytest.mark.parametrize("spec, says", [
    ({**PLAIN, "cutoff": 3}, "unknown field"), ({**PLAIN, "wave": "triangle"}, "wave must be"),
    ({**PLAIN, "duty": 2}, "duty must be"), ({**PLAIN, "sustain": "long"}, "needs a number"),
    ({"wave": "sine"}, "start_hz needs"), ([1], "one JSON object"),
    ({**PLAIN, "attack": 2, "sustain": 5, "decay": 5}, "longer than")])
def test_a_wrong_spec_is_refused_with_the_reason(tmp_path, spec, says):
    code, result = build(tmp_path, spec)
    assert code == 2 and says in result["summary"]
    assert not (tmp_path / "out").exists()


def test_equal_variations_of_a_spec_are_refused(tmp_path):
    assert build(tmp_path, PLAIN, "--variations", "3")[0] == 2
    assert build(tmp_path, PLAIN, "--mutate", "0.9")[0] == 2
    assert run("sfx_synth.py", "--spec", tmp_path / "none.json", "--out", tmp_path)[0] == 2


def test_synth_refuses_bad_input(tmp_path):
    assert run("sfx_synth.py", "kazoo", "--out", tmp_path)[0] == 2
    assert run("sfx_synth.py", "coin", "--out", tmp_path, "--variations", "0")[0] == 2
    assert run("sfx_synth.py", "coin", "--out", tmp_path / "dry", "--dry-run")[0] == 0
    assert not (tmp_path / "dry").exists()
