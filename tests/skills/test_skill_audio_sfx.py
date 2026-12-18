"""Tests for skills/audio-sfx/scripts (sfx_batch.py, sfx_synth.py)."""

import json
import shutil
import struct
import subprocess
import sys
import wave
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


def test_synth_refuses_bad_input(tmp_path):
    assert run("sfx_synth.py", "kazoo", "--out", tmp_path)[0] == 2
    assert run("sfx_synth.py", "coin", "--out", tmp_path, "--variations", "0")[0] == 2
    assert run("sfx_synth.py", "coin", "--out", tmp_path / "dry", "--dry-run")[0] == 0
    assert not (tmp_path / "dry").exists()
