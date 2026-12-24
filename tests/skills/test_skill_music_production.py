"""Tests for skills/music-production/scripts/loop_check.py."""

import json
import math
import subprocess
import sys
import wave
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/music-production/scripts/loop_check.py"
RATE = 8000


def write(path: Path, samples: list[float]) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(b"".join(int(s * 32767).to_bytes(2, "little", signed=True)
                                 for s in samples))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout else None


def test_seamless_loop_of_right_length_passes(tmp_path):
    # 2 bars of 4/4 at 120 BPM = 4 s; 100 Hz divides 4 s exactly, so the seam is continuous.
    samples = [0.5 * math.sin(2 * math.pi * 100 * i / RATE) for i in range(4 * RATE)]
    path = tmp_path / "loop.wav"
    write(path, samples)
    code, report = run(path, "--bpm", "120", "--bars", "2")
    assert code == 0, report
    assert report["expected_samples"] == 4 * RATE


def test_click_tail_and_wrong_length_fail(tmp_path):
    samples = [0.5 * math.sin(2 * math.pi * 101.3 * i / RATE) for i in range(int(3.9 * RATE))]
    samples[-1] = 0.6
    samples += [0.0] * (RATE // 5)
    path = tmp_path / "bad.wav"
    write(path, samples)
    code, report = run(path, "--bpm", "120", "--bars", "2")
    text = "\n".join(report["problems"])
    assert code == 1
    assert "silence at the end" in text
    assert "off 2 bars at 120 BPM" in text


def test_seam_jump_detected(tmp_path):
    path = tmp_path / "jump.wav"
    write(path, [0.0] * 100 + [0.8])
    code, report = run(path)
    assert code == 1
    assert "seam jump" in report["problems"][0]


def test_missing_file(tmp_path):
    assert run(tmp_path / "none.wav")[0] == 2


def test_a_padded_file_is_judged_between_the_loop_points_of_the_engine(tmp_path):
    tone = [0.4 * math.sin(2 * math.pi * 100 * i / RATE) for i in range(2 * RATE)]
    write(tmp_path / "a.wav", [0.0] * 800 + tone + [0.0] * 800)
    asked = (tmp_path / "a.wav", "--bpm", "120", "--bars", "1")
    assert run(*asked)[0] == 1
    done = run(*asked, "--loop-start", "0.1", "--loop-end", "2.1")
    assert done[0] == 0, done
    assert run(*asked, "--loop-start", "2", "--loop-end", "9")[0] == 2
