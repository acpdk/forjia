"""Tests for skills/audio-sfx/scripts (sfx_batch.py, audacity_pipe.py)."""

import json
import os
import shutil
import subprocess
import sys
import threading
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


def test_audacity_no_pipe(tmp_path):
    code, result = run("audacity_pipe.py", "--pipes", tmp_path / "a", tmp_path / "b", "--check")
    assert code == 3
    assert result["ok"] is False


@pytest.mark.skipif(sys.platform == "win32", reason="named FIFOs are POSIX")
def test_audacity_commands_through_fake_pipes(tmp_path):
    to_pipe, from_pipe = tmp_path / "to", tmp_path / "from"
    os.mkfifo(to_pipe)
    os.mkfifo(from_pipe)
    received = []

    def fake_audacity():
        with open(to_pipe, encoding="utf-8") as incoming, \
                open(from_pipe, "w", encoding="utf-8") as outgoing:
            for line in incoming:
                received.append(line.strip())
                status = "Failed" if "Bad" in line else "OK"
                outgoing.write(f"some output\nBatchCommand finished: {status}\n\n")
                outgoing.flush()

    worker = threading.Thread(target=fake_audacity, daemon=True)
    worker.start()
    code, result = run("audacity_pipe.py", "--pipes", to_pipe, from_pipe, "SelectAll:",
                       "Normalize: PeakLevel=-1", "Bad:", "Never:")
    worker.join(timeout=5)
    assert code == 1
    assert received == ["SelectAll:", "Normalize: PeakLevel=-1", "Bad:"]
    assert [r["ok"] for r in result["data"]["results"]] == [True, True, False]
