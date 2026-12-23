"""Tests for skills/voice-and-dialogue-audio/scripts/check_vo_lines.py."""

import csv
import io
import json
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/voice-and-dialogue-audio"
SCRIPT = SKILL / "scripts/check_vo_lines.py"
EXAMPLE = Path(__file__).resolve().parents[1] / "fixtures/craft/vo-lines.csv"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def run_json(*args):
    code, out = run(*args, "--json")
    return code, json.loads(out)


def rows():
    with EXAMPLE.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, data):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(data[0]))
    writer.writeheader()
    writer.writerows(data)
    path.write_text(buffer.getvalue(), encoding="utf-8")
    return path


def write_wav(path, seconds=4.0, rate=48000, channels=1, amplitude=0.3, width=2):
    full = (1 << (8 * width - 1)) - 1
    frames = bytearray()
    for n in range(int(seconds * rate)):
        value = round(amplitude * full * math.sin(2 * math.pi * 220 * n / rate))
        value = max(-full - 1, min(full, value))  # amplitude above 1 clips like a real take
        if width == 1:  # 8-bit WAV stores unsigned samples, silence at 128
            sample = bytes([value + 128])
        elif width == 2:
            sample = struct.pack("<h", value)
        else:
            sample = value.to_bytes(3, "little", signed=True)
        frames += sample * channels
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))


def voiced_ids(data):
    return [r["id"] for r in data if r["voice"] in {"actor", "tts"}]


def make_audio(tmp_path, data, rate=8000):
    """One WAV per voiced line at a low rate to keep tests fast; pass --rates to accept it."""
    folder = tmp_path / "en"
    folder.mkdir()
    for line_id in voiced_ids(data):
        write_wav(folder / f"{line_id}.wav", seconds=4.0, rate=rate)
    return folder


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes_and_flags_placeholder():
    code, result = run_json(EXAMPLE)
    assert code == 0, result
    assert result["data"]["voiced"] == 6
    assert result["data"]["placeholders"] == ["radio.ferry.001"]
    assert result["data"]["ai_disclosure"] == []


def test_example_with_audio_passes_and_writes_cues(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", seconds=4.0, width=3, rate=8000)
    cues = tmp_path / "cues.json"
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000",
                            "--write-cues", cues)
    assert code == 0, result
    written = json.loads(cues.read_text(encoding="utf-8"))["cues"]
    assert len(written) == 6
    assert written[0] == {"id": "keeper.intro.001", "speaker": "keeper", "start": 0.0,
                          "end": 4.0}


def test_dry_run_writes_nothing(tmp_path):
    folder = make_audio(tmp_path, rows())
    cues = tmp_path / "cues.json"
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000",
                            "--write-cues", cues, "--dry-run")
    assert code == 0
    assert result["data"]["cues_written"] is False
    assert not cues.exists()


def test_bom_is_accepted(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8-sig")
    assert run(path)[0] == 0
    path = tmp_path / "bom.json"
    path.write_text(json.dumps({"lines": rows()}), encoding="utf-8-sig")
    assert run(path)[0] == 0


def test_id_rules(tmp_path):
    data = rows()
    data[1]["id"] = data[0]["id"]
    data[2]["id"] = "Keeper Intro 3"
    data[3]["id"] = ""
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.001: duplicate id" in text
    assert "Keeper Intro 3: id does not match" in text
    assert "line 4: missing id" in text


def test_custom_id_pattern(tmp_path):
    code, result = run_json(EXAMPLE, "--id-pattern", r"[a-z]+\.[a-z]+\.\d{3}")
    assert code == 1
    assert "bark.keeper.alert.01: id does not match" in problems_of(result)


def test_missing_speaker_text_and_bad_voice(tmp_path):
    data = rows()
    data[0]["speaker"] = ""
    data[1]["text"] = ""
    data[2]["voice"] = "robot"
    data[3]["placeholder"] = "maybe"
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.001: missing speaker" in text
    assert "keeper.intro.002: missing text" in text
    assert "got 'robot'" in text
    assert "placeholder must be yes or no" in text


def test_file_name_must_follow_id(tmp_path):
    data = rows()
    data[0]["file"] = "take_07_final.wav"
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    assert code == 1
    assert "must be 'keeper.intro.001.wav'" in problems_of(result)


def test_tts_needs_licence_and_shipping_tts_is_disclosed(tmp_path):
    data = rows()
    data[-1]["voice_licence"] = ""
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    assert code == 1
    assert "no voice_licence" in problems_of(result)
    data = rows()
    data[-1]["placeholder"] = "no"
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    assert code == 0
    assert result["data"]["ai_disclosure"] == ["radio.ferry.001"]
    assert any("Steam content survey" in w for w in result["warnings"])


def test_clone_needs_consent(tmp_path):
    data = rows()
    data[-1]["cloned_from"] = "a real narrator"
    code, result = run_json(write_csv(tmp_path / "l.csv", data))
    assert code == 1
    assert "without a consent_ref" in problems_of(result)
    data[-1]["consent_ref"] = "contracts/narrator-voice-consent.pdf"
    assert run(write_csv(tmp_path / "l.csv", data))[0] == 0


def test_missing_and_orphan_wavs(tmp_path):
    folder = make_audio(tmp_path, rows())
    (folder / "keeper.intro.003.wav").unlink()
    write_wav(folder / "keeper.intro.002.wav", rate=8000)  # text-only line
    write_wav(folder / "old_take.wav", rate=8000)
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.003: missing keeper.intro.003.wav" in text
    assert "keeper.intro.002.wav: orphan WAV" in text
    assert "old_take.wav: orphan WAV" in text


def test_wav_format_rules(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", rate=8000, channels=2)
    write_wav(folder / "keeper.intro.003.wav", rate=22050)
    write_wav(folder / "bark.keeper.alert.01.wav", rate=8000, amplitude=0.0)
    write_wav(folder / "bark.keeper.alert.02.wav", rate=8000, amplitude=1.2)
    (folder / "bark.keeper.alert.03.wav").write_bytes(b"RIFF not really a wave file")
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.001.wav: 2 channels" in text
    assert "keeper.intro.003.wav: 22050 Hz" in text
    assert "bark.keeper.alert.01.wav: silent" in text
    assert "bark.keeper.alert.02.wav: clipped" in text
    assert "bark.keeper.alert.03.wav: unreadable" in text


def test_clipping_at_full_scale(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", rate=8000, amplitude=1.0)
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    assert code == 1
    assert "keeper.intro.001.wav: clipped" in problems_of(result)


def test_too_short_for_reading_speed(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", seconds=1.0, rate=8000)
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    assert code == 1
    assert "keeper.intro.001.wav: 1.00 s is too short" in problems_of(result)
    code, _ = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000", "--cps", "100")
    assert code == 0


def test_bad_input(tmp_path):
    assert run(tmp_path / "missing.csv")[0] == 2
    bad = tmp_path / "lines.txt"
    bad.write_text("id,speaker\n", encoding="utf-8")
    assert run(bad)[0] == 2
    no_voice = write_csv(tmp_path / "nv.csv", [{"id": "a", "speaker": "b", "text": "c"}])
    code, result = run_json(no_voice)
    assert code == 2
    assert "voice" in result["summary"]
    assert run(EXAMPLE, "--cps", "0")[0] == 2
    assert run(EXAMPLE, "--cps", "nan")[0] == 2
    assert run(EXAMPLE, "--rates", "fast")[0] == 2
    assert run(EXAMPLE, "--id-pattern", "([")[0] == 2
    assert run(EXAMPLE, "--audio-dir", tmp_path / "nowhere")[0] == 2
    assert run(EXAMPLE, "--write-cues", tmp_path / "c.json")[0] == 2


def test_refuses_to_overwrite_input(tmp_path):
    path = tmp_path / "lines.json"
    path.write_text(json.dumps(rows()), encoding="utf-8")
    folder = make_audio(tmp_path, rows())
    code, result = run_json(path, "--audio-dir", folder, "--rates", "8000",
                            "--write-cues", path)
    assert code == 2
    assert "overwrite" in result["summary"]
    assert json.loads(path.read_text(encoding="utf-8")) == rows()


def test_bad_json_shapes(tmp_path):
    path = tmp_path / "l.json"
    for text in ("[1, 2]", "{\"lines\": 3}", "[]", "{\"lines\": [",
                 json.dumps([{"id": 5, "speaker": "a", "text": "b", "voice": "none"}]),
                 json.dumps([{"id": "a", "speaker": ["x"], "text": "b", "voice": "none"}]),
                 "[" * 100000 + "]" * 100000,
                 "[{\"id\": " + "9" * 5000 + "}]"):
        path.write_text(text, encoding="utf-8")
        code, out = run(path, "--json")
        assert code == 2, text[:40]
        assert json.loads(out)["ok"] is False


def test_not_utf8(tmp_path):
    path = tmp_path / "l.csv"
    path.write_bytes(b"id,speaker,text,voice\n\xff\xfe,a,b,none\n")
    assert run(path)[0] == 2


def test_8_bit_unsigned_and_24_bit_are_read_correctly(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", rate=8000, width=1, amplitude=0.3)
    write_wav(folder / "keeper.intro.003.wav", rate=8000, width=1, amplitude=0.0)
    write_wav(folder / "bark.keeper.alert.01.wav", rate=8000, width=3, amplitude=1.0)
    write_wav(folder / "bark.keeper.alert.02.wav", rate=8000, width=3, amplitude=0.0)
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.001.wav" not in text  # unsigned 128 is silence, not a full-scale peak
    assert any("keeper.intro.001.wav: 8-bit" in w for w in result["warnings"])
    assert "keeper.intro.003.wav: silent" in text
    assert "bark.keeper.alert.01.wav: clipped" in text
    assert "bark.keeper.alert.02.wav: silent" in text


def test_zero_frame_wav_is_silent_and_too_short(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(folder / "keeper.intro.001.wav", seconds=0, rate=8000)
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000")
    text = problems_of(result)
    assert code == 1
    assert "keeper.intro.001.wav: silent" in text
    assert "keeper.intro.001.wav: 0.00 s is too short" in text


def test_write_cues_never_replaces_a_wav(tmp_path):
    folder = make_audio(tmp_path, rows())
    target = folder / "keeper.intro.001.wav"
    before = target.read_bytes()
    code, result = run_json(EXAMPLE, "--audio-dir", folder, "--rates", "8000",
                            "--write-cues", target)
    assert code == 2
    assert ".json" in result["summary"]
    assert target.read_bytes() == before


def test_ids_and_file_names_cannot_reach_outside_the_audio_dir(tmp_path):
    folder = make_audio(tmp_path, rows())
    write_wav(tmp_path / "secret.wav", rate=8000)
    data = rows()
    data[0]["id"] = "../secret"
    data[0]["file"] = "../secret.wav"
    data[2]["file"] = "../secret.wav"
    lines = write_csv(tmp_path / "l.csv", data)
    code, result = run_json(lines, "--audio-dir", folder, "--rates", "8000",
                            "--id-pattern", ".+")
    text = problems_of(result)
    assert code == 1
    assert "../secret: missing ../secret.wav" in text  # looked up in the folder listing only
    assert "keeper.intro.003: file '../secret.wav' must be 'keeper.intro.003.wav'" in text
    assert result["data"]["wavs_checked"] == 5
