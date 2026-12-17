import json
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[2] / "skills" / "adaptive-music" / "scripts"
          / "check_loop.py")
RATE = 8000


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"],
                            capture_output=True, text=True, check=False)
    return result.returncode, json.loads(result.stdout)


def sine_wav(path, frames, freq=25.0, amp=0.5, tail=0):
    samples = [amp * math.sin(2 * math.pi * freq * i / RATE) for i in range(frames)]
    samples += [0.3] * tail
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(struct.pack("<hh", int(s * 32767), int(s * 32767))
                                    for s in samples))
    return path


def test_whole_bars_clean_seam_passes(tmp_path):
    # 120 BPM, 4/4: one bar is 2 s = 16000 frames.
    code, out = run(sine_wav(tmp_path / "loop.wav", 16000), "--bpm", "120")
    assert code == 0, out
    assert out["data"]["bars"] == 1.0


def test_tail_is_excluded(tmp_path):
    path = sine_wav(tmp_path / "loop.wav", 32000, tail=4000)
    code, out = run(path, "--bpm", "120", "--tail-ms", "500")
    assert code == 0, out
    assert out["data"]["bars"] == 2.0


def test_partial_bar_and_click_fail(tmp_path):
    code, out = run(sine_wav(tmp_path / "bad.wav", 15000), "--bpm", "120")
    text = "\n".join(out["data"]["problems"])
    assert code == 1
    assert "bars at 120 BPM" in text
    assert "seam jump" in text


def test_bad_input_exits_2(tmp_path):
    assert run(tmp_path / "none.wav", "--bpm", "120")[0] == 2
    path = sine_wav(tmp_path / "loop.wav", 16000)
    assert run(path, "--bpm", "0")[0] == 2
